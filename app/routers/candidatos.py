import logging
import re
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status
from pymongo.collation import Collation
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.database import get_db
from app.schemas import (
    CandidatoCreate,
    CandidatoRead,
    CandidatoUpdate
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/candidatos",
    tags=["Candidatos"]
)

CAMPOS_MAIUSCULOS = (
    "nome",
    "nome_urna",
    "cargo",
    "partido",
    "genero",
    "escolaridade",
    "raca",
    "situacao"
)

PADRAO_ELEITO = "^ELEITO"

# Compara textos ignorando maiúsculas e acentos ("quixada" = "Quixadá").
SEM_ACENTO = Collation(locale="pt", strength=1)


def erro_banco(mensagem):
    logger.exception(mensagem)

    return HTTPException(
        status_code=503,
        detail=mensagem
    )


def validar_sq_candidato(sq_candidato):
    if not sq_candidato.isdigit():
        raise HTTPException(
            status_code=400,
            detail="O sq_candidato deve conter apenas números"
        )


def validar_codigo_ibge(codigo_ibge):
    if not codigo_ibge.isdigit() or len(codigo_ibge) != 7:
        raise HTTPException(
            status_code=400,
            detail="O código IBGE deve conter exatamente 7 números"
        )


def padronizar_textos(documento):
    for campo in CAMPOS_MAIUSCULOS:
        if campo in documento:
            documento[campo] = documento[campo].strip().upper()

    return documento


def preparar_candidato(db, dados: CandidatoCreate):
    documento = padronizar_textos(dados.model_dump(mode="json"))
    municipio = documento.pop("municipio")

    codigo_ibge = codigo_do_municipio(db, municipio)

    if codigo_ibge is None:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Município não cadastrado: {municipio.strip()}. "
                f"Use um destes: {municipios_disponiveis(db)}"
            )
        )

    documento["_id"] = documento["sq_candidato"]
    documento["codigo_ibge"] = codigo_ibge

    return documento


def preparar_alteracoes(dados: CandidatoUpdate):
    alteracoes = padronizar_textos(
        dados.model_dump(mode="json", exclude_unset=True, exclude_none=True)
    )

    if not alteracoes:
        raise HTTPException(
            status_code=400,
            detail="Informe ao menos um campo para atualizar"
        )

    return alteracoes


def codigo_do_municipio(db, municipio):
    municipio = municipio.strip()

    # Aceita o código IBGE (só números) ou o nome da cidade.
    if municipio.isdigit():
        validar_codigo_ibge(municipio)
        encontrado = db["municipios"].find_one({"_id": municipio}, {"_id": 1})
    else:
        encontrado = db["municipios"].find_one(
            {"nome": municipio},
            {"_id": 1},
            collation=SEM_ACENTO
        )

    if encontrado is None:
        return None

    return encontrado["_id"]


def municipios_disponiveis(db):
    municipios = db["municipios"].find({}, {"nome": 1}).sort("nome", 1)

    return ", ".join(
        f"{municipio['nome']} ({municipio['_id']})" for municipio in municipios
    )


def buscar_codigo_municipio(db, municipio):
    if not municipio:
        return None

    try:
        codigo_ibge = codigo_do_municipio(db, municipio)

        if codigo_ibge is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"Município não encontrado: {municipio.strip()}. "
                    f"Use um destes: {municipios_disponiveis(db)}"
                )
            )

    except PyMongoError:
        raise erro_banco("Erro ao consultar o município")

    return codigo_ibge


def incluir_municipio(db, documentos):
    codigos = list({documento["codigo_ibge"] for documento in documentos})

    nomes = {
        municipio["_id"]: municipio["nome"]
        for municipio in db["municipios"].find(
            {"_id": {"$in": codigos}},
            {"nome": 1}
        )
    }

    for documento in documentos:
        documento["municipio"] = nomes.get(documento["codigo_ibge"])

    return documentos


@router.get("", response_model=list[CandidatoRead])
def listar_candidatos(
    municipio: str | None = None,
    cargo: str | None = None,
    partido: str | None = None,
    eleito: bool | None = None,
    nome: str | None = None,
    ordenar_por: Literal[
        "nome",
        "nome_urna",
        "numero",
        "cargo",
        "partido",
        "data_eleicao"
    ] = Query(default=None),
    ordem: Literal["asc", "desc"] = Query(default=None),
    pagina: int | None = Query(default=None, ge=1),
    limite: int | None = Query(default=None, ge=1, le=100)
):
    db = get_db()
    filtro = {}

    if ordenar_por is None:
        ordenar_por = "nome"

    if ordem is None:
        ordem = "asc"

    if pagina is None:
        pagina = 1

    if limite is None:
        limite = 10

    codigo_ibge = buscar_codigo_municipio(db, municipio)

    if codigo_ibge:
        filtro["codigo_ibge"] = codigo_ibge

    if cargo:
        filtro["cargo"] = cargo.strip().upper()

    if partido:
        filtro["partido"] = partido.strip().upper()

    if eleito is True:
        filtro["situacao"] = {"$regex": PADRAO_ELEITO}

    if eleito is False:
        filtro["situacao"] = {"$not": re.compile(PADRAO_ELEITO)}

    if nome:
        busca = {"$regex": re.escape(nome.strip()), "$options": "i"}

        filtro["$or"] = [
            {"nome": busca},
            {"nome_urna": busca}
        ]

    direcao = 1 if ordem == "asc" else -1

    try:
        candidatos = list(
            db["candidatos"].find(filtro)
            .sort([(ordenar_por, direcao), ("_id", 1)])
            .skip((pagina - 1) * limite)
            .limit(limite)
        )

        return incluir_municipio(db, candidatos)

    except PyMongoError:
        raise erro_banco("Erro ao consultar os candidatos")


@router.get("/analises/perfil")
def perfil_candidaturas(
    agrupar_por: Literal[
        "genero",
        "raca",
        "escolaridade",
        "partido",
        "cargo"
    ] = Query(default=None),
    municipio: str | None = None,
    cargo: str | None = None
):
    db = get_db()

    if agrupar_por is None:
        agrupar_por = "genero"

    # Vices não recebem situação própria no TSE (#NULO), por isso ficam de fora.
    filtro = {"situacao": {"$ne": "#NULO"}}

    codigo_ibge = buscar_codigo_municipio(db, municipio)

    if codigo_ibge:
        filtro["codigo_ibge"] = codigo_ibge

    if cargo:
        filtro["cargo"] = cargo.strip().upper()

    pipeline = [
        {"$match": filtro},
        {
            "$group": {
                "_id": f"${agrupar_por}",
                "total_candidatos": {"$sum": 1},
                "total_eleitos": {
                    "$sum": {
                        "$cond": [
                            {
                                "$regexMatch": {
                                    "input": "$situacao",
                                    "regex": PADRAO_ELEITO
                                }
                            },
                            1,
                            0
                        ]
                    }
                }
            }
        },
        {
            "$project": {
                "_id": 0,
                agrupar_por: "$_id",
                "total_candidatos": 1,
                "total_eleitos": 1,
                "percentual_eleitos": {
                    "$round": [
                        {
                            "$multiply": [
                                {"$divide": ["$total_eleitos", "$total_candidatos"]},
                                100
                            ]
                        },
                        2
                    ]
                }
            }
        },
        {"$sort": {"total_candidatos": -1, agrupar_por: 1}}
    ]

    try:
        return list(db["candidatos"].aggregate(pipeline))

    except PyMongoError:
        raise erro_banco("Erro ao gerar o perfil das candidaturas")


@router.post(
    "",
    response_model=CandidatoRead,
    status_code=status.HTTP_201_CREATED
)
def cadastrar_candidato(dados: CandidatoCreate):
    db = get_db()

    try:
        documento = preparar_candidato(db, dados)
        db["candidatos"].insert_one(documento)
        incluir_municipio(db, [documento])

    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="Candidato já cadastrado"
        )

    except PyMongoError:
        raise erro_banco("Erro ao cadastrar o candidato")

    logger.info("Candidato %s cadastrado", documento["_id"])

    return documento


@router.get("/{sq_candidato}", response_model=CandidatoRead)
def buscar_candidato(sq_candidato: str):
    validar_sq_candidato(sq_candidato)
    db = get_db()

    try:
        candidato = db["candidatos"].find_one({"_id": sq_candidato})

        if candidato is None:
            raise HTTPException(
                status_code=404,
                detail="Candidato não encontrado"
            )

        incluir_municipio(db, [candidato])

    except PyMongoError:
        raise erro_banco("Erro ao consultar o candidato")

    return candidato


@router.get("/{sq_candidato}/resultados")
def resultados_do_candidato(sq_candidato: str):
    validar_sq_candidato(sq_candidato)
    db = get_db()

    pipeline = [
        {"$match": {"_id": sq_candidato}},
        {
            "$lookup": {
                "from": "resultados_eleitorais",
                "localField": "_id",
                "foreignField": "sq_candidato",
                "as": "resultados"
            }
        },
        {
            "$lookup": {
                "from": "municipios",
                "localField": "codigo_ibge",
                "foreignField": "_id",
                "as": "municipio"
            }
        },
        {
            "$unwind": {
                "path": "$municipio",
                "preserveNullAndEmptyArrays": True
            }
        },
        {
            "$project": {
                "_id": 0,
                "sq_candidato": 1,
                "nome_urna": 1,
                "numero": 1,
                "partido": 1,
                "cargo": 1,
                "situacao": 1,
                "codigo_ibge": 1,
                "municipio": "$municipio.nome",
                "total_votos": {"$sum": "$resultados.votos_nominais"},
                "total_zonas": {"$size": "$resultados"},
                "votos_por_zona": {
                    "$map": {
                        "input": "$resultados",
                        "as": "resultado",
                        "in": {
                            "turno": "$$resultado.turno",
                            "zona_eleitoral": "$$resultado.zona_eleitoral",
                            "votos_nominais": "$$resultado.votos_nominais"
                        }
                    }
                }
            }
        }
    ]

    try:
        resultado = next(db["candidatos"].aggregate(pipeline), None)

    except PyMongoError:
        raise erro_banco("Erro ao consultar os resultados do candidato")

    if resultado is None:
        raise HTTPException(
            status_code=404,
            detail="Candidato não encontrado"
        )

    return resultado


@router.patch("/{sq_candidato}", response_model=CandidatoRead)
def atualizar_candidato(sq_candidato: str, dados: CandidatoUpdate):
    validar_sq_candidato(sq_candidato)
    db = get_db()
    alteracoes = preparar_alteracoes(dados)

    try:
        resultado = db["candidatos"].update_one(
            {"_id": sq_candidato},
            {"$set": alteracoes}
        )

        if resultado.matched_count == 0:
            raise HTTPException(
                status_code=404,
                detail="Candidato não encontrado"
            )

        candidato = db["candidatos"].find_one({"_id": sq_candidato})
        incluir_municipio(db, [candidato])

    except PyMongoError:
        raise erro_banco("Erro ao atualizar o candidato")

    logger.info("Candidato %s atualizado", sq_candidato)

    return candidato


@router.delete(
    "/{sq_candidato}",
    status_code=status.HTTP_204_NO_CONTENT
)
def excluir_candidato(sq_candidato: str):
    validar_sq_candidato(sq_candidato)
    db = get_db()

    try:
        resultado = db["candidatos"].delete_one({"_id": sq_candidato})

        if resultado.deleted_count == 0:
            raise HTTPException(
                status_code=404,
                detail="Candidato não encontrado"
            )

        # Os resultados ficariam sem candidato correspondente.
        removidos = db["resultados_eleitorais"].delete_many({
            "sq_candidato": sq_candidato
        })

    except PyMongoError:
        raise erro_banco("Erro ao excluir o candidato")

    logger.info(
        "Candidato %s excluído junto com %d resultados",
        sq_candidato,
        removidos.deleted_count
    )
