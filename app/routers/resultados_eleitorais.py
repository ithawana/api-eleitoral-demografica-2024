import logging
import re
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pymongo.collation import Collation
from pymongo.errors import PyMongoError

from app.database import get_db
from app.schemas import ResultadoEleitoralRead


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/resultados-eleitorais",
    tags=["Resultados Eleitorais"]
)

# Compara textos em português ignorando maiúsculas e acentos ("quixada" = "Quixadá").
SEM_ACENTO = Collation(locale="pt", strength=1)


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


def validar_id_resultado(id_resultado):
    # Formato: sq_candidato_codigo_ibge_ano_turno_zona
    partes = id_resultado.split("_")

    if len(partes) != 5 or not all(parte.isdigit() for parte in partes):
        raise HTTPException(
            status_code=400,
            detail=(
                "O id do resultado deve seguir o formato "
                "sq_candidato_codigo_ibge_ano_turno_zona, apenas com números"
            )
        )


def erro_banco(mensagem):
    logger.exception(mensagem)

    return HTTPException(
        status_code=503,
        detail=mensagem
    )


def texto_exato(valor):
    return {"$regex": f"^{re.escape(valor.strip())}$", "$options": "i"}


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


def filtro_analise(db, municipio, cargo, turno):
    filtro = {}

    codigo_ibge = buscar_codigo_municipio(db, municipio)

    if codigo_ibge:
        filtro["codigo_ibge"] = codigo_ibge

    if cargo:
        filtro["cargo"] = texto_exato(cargo)

    if turno is not None:
        filtro["turno"] = turno

    return filtro


@router.get("", response_model=list[ResultadoEleitoralRead])
def listar_resultados(
    sq_candidato: str | None = None,
    municipio: str | None = None,
    cargo: str | None = None,
    turno: int | None = Query(default=None, ge=1, le=2),
    zona_eleitoral: int | None = Query(default=None, gt=0),
    votos_min: int | None = Query(default=None, ge=0),
    votos_max: int | None = Query(default=None, ge=0),
    ordenar_por: Literal[
        "votos_nominais",
        "votos_nominais_validos",
        "zona_eleitoral",
        "turno",
        "data_eleicao"
    ] = Query(default=None),
    ordem: Literal["asc", "desc"] = Query(default=None),
    pagina: int | None = Query(default=None, ge=1),
    limite: int | None = Query(default=None, ge=1, le=100)
):
    db = get_db()
    filtro = {}

    if ordenar_por is None:
        ordenar_por = "votos_nominais"

    if ordem is None:
        ordem = "desc"

    if pagina is None:
        pagina = 1

    if limite is None:
        limite = 10

    if sq_candidato:
        validar_sq_candidato(sq_candidato)
        filtro["sq_candidato"] = sq_candidato

    codigo_ibge = buscar_codigo_municipio(db, municipio)

    if codigo_ibge:
        filtro["codigo_ibge"] = codigo_ibge

    if cargo:
        filtro["cargo"] = texto_exato(cargo)

    if turno is not None:
        filtro["turno"] = turno

    if zona_eleitoral is not None:
        filtro["zona_eleitoral"] = zona_eleitoral

    if votos_min is not None and votos_max is not None and votos_min > votos_max:
        raise HTTPException(
            status_code=400,
            detail="O mínimo de votos não pode ser maior que o máximo"
        )

    if votos_min is not None:
        filtro["votos_nominais"] = {"$gte": votos_min}

    if votos_max is not None:
        filtro.setdefault("votos_nominais", {})
        filtro["votos_nominais"]["$lte"] = votos_max

    if ordem == "asc":
        direcao = 1
    else:
        direcao = -1

    try:
        resultados = list(
            db["resultados_eleitorais"].find(filtro)
            .sort([(ordenar_por, direcao), ("_id", 1)])
            .skip((pagina - 1) * limite)
            .limit(limite)
        )

        return incluir_municipio(db, resultados)

    except PyMongoError:
        raise erro_banco("Erro ao consultar os resultados eleitorais")


@router.get("/analises/ranking")
def ranking_votacao(
    municipio: str | None = None,
    cargo: str | None = None,
    turno: int | None = Query(default=None, ge=1, le=2),
    limite: int | None = Query(default=None, ge=1, le=100)
):
    db = get_db()

    if limite is None:
        limite = 10

    pipeline = [
        {"$match": filtro_analise(db, municipio, cargo, turno)},
        {
            "$group": {
                "_id": "$sq_candidato",
                "total_votos": {"$sum": "$votos_nominais"},
                "zonas": {"$sum": 1}
            }
        },
        {"$sort": {"total_votos": -1, "_id": 1}},
        {"$limit": limite},
        {
            "$lookup": {
                "from": "candidatos",
                "localField": "_id",
                "foreignField": "_id",
                "as": "candidato"
            }
        },
        {"$unwind": "$candidato"},
        {
            "$lookup": {
                "from": "municipios",
                "localField": "candidato.codigo_ibge",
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
                "sq_candidato": "$_id",
                "nome_urna": "$candidato.nome_urna",
                "partido": "$candidato.partido",
                "cargo": "$candidato.cargo",
                "situacao": "$candidato.situacao",
                "municipio": "$municipio.nome",
                "total_votos": 1,
                "zonas": 1
            }
        }
    ]

    try:
        ranking = list(db["resultados_eleitorais"].aggregate(pipeline))

    except PyMongoError:
        raise erro_banco("Erro ao gerar o ranking de votação")

    for posicao, item in enumerate(ranking, start=1):
        item["posicao"] = posicao

    return ranking


@router.get("/analises/partidos")
def votos_por_partido(
    municipio: str | None = None,
    cargo: str | None = None,
    turno: int | None = Query(default=None, ge=1, le=2)
):
    db = get_db()

    pipeline = [
        {"$match": filtro_analise(db, municipio, cargo, turno)},
        {
            "$lookup": {
                "from": "candidatos",
                "localField": "sq_candidato",
                "foreignField": "_id",
                "as": "candidato"
            }
        },
        {"$unwind": "$candidato"},
        {
            "$group": {
                "_id": "$candidato.partido",
                "total_votos": {"$sum": "$votos_nominais"},
                "candidatos": {"$addToSet": "$sq_candidato"}
            }
        },
        {
            "$project": {
                "_id": 0,
                "partido": "$_id",
                "total_votos": 1,
                "total_candidatos": {"$size": "$candidatos"},
                "media_votos_por_candidato": {
                    "$round": [
                        {"$divide": ["$total_votos", {"$size": "$candidatos"}]},
                        2
                    ]
                }
            }
        },
        {"$sort": {"total_votos": -1, "partido": 1}}
    ]

    try:
        return list(db["resultados_eleitorais"].aggregate(pipeline))
    # .aggregate() - sequência de etapas (filtrar, juntar coleções, agrupar, calcular e ordenar) para gerar resultados novos, como totais e médias

    except PyMongoError:
        raise erro_banco("Erro ao calcular os votos por partido")


@router.get("/analises/municipios")
def votos_por_municipio(
    cargo: str | None = None,
    turno: int | None = Query(default=None, ge=1, le=2)
):
    db = get_db()

    pipeline = [
        {"$match": filtro_analise(db, None, cargo, turno)},
        {
            "$group": {
                "_id": {
                    "codigo_ibge": "$codigo_ibge",
                    "cargo": "$cargo"
                },
                "total_votos": {"$sum": "$votos_nominais"},
                "media_votos_por_registro": {"$avg": "$votos_nominais"},
                "maior_votacao_em_zona": {"$max": "$votos_nominais"},
                "candidatos": {"$addToSet": "$sq_candidato"},
                "zonas": {"$addToSet": "$zona_eleitoral"}
            }
        },
        {
            "$lookup": {
                "from": "municipios",
                "localField": "_id.codigo_ibge",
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
                "codigo_ibge": "$_id.codigo_ibge",
                "municipio": "$municipio.nome",
                "cargo": "$_id.cargo",
                "total_votos": 1,
                "media_votos_por_registro": {
                    "$round": ["$media_votos_por_registro", 2]
                },
                "maior_votacao_em_zona": 1,
                "total_candidatos": {"$size": "$candidatos"},
                "total_zonas": {"$size": "$zonas"}
            }
        },
        {"$sort": {"municipio": 1, "cargo": 1}}
    ]

    try:
        return list(db["resultados_eleitorais"].aggregate(pipeline))

    except PyMongoError:
        raise erro_banco("Erro ao calcular os votos por município")


@router.get("/{id_resultado}", response_model=ResultadoEleitoralRead)
def buscar_resultado(id_resultado: str):
    validar_id_resultado(id_resultado)
    db = get_db()

    try:
        resultado = db["resultados_eleitorais"].find_one({"_id": id_resultado})

        if resultado is None:
            raise HTTPException(
                status_code=404,
                detail="Resultado eleitoral não encontrado"
            )

        incluir_municipio(db, [resultado])

    except PyMongoError:
        raise erro_banco("Erro ao consultar o resultado eleitoral")

    return resultado
