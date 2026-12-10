from fastapi import APIRouter, HTTPException, status
from pymongo.errors import PyMongoError, DuplicateKeyError

from app.busca_municipio import buscar_codigo_municipio
from app.database import get_db
from app.schemas import (ParticipacaoEleitoralCreate, ParticipacaoEleitoralRead)

from datetime import date
from typing import Literal

from fastapi import Query
from pymongo import ASCENDING, DESCENDING

router = APIRouter(prefix="/participacao-eleitoral", tags=["Participação Eleitoral"])

@router.post("/", response_model=ParticipacaoEleitoralRead, status_code=status.HTTP_201_CREATED)
def cadastrar_participacao(dados: ParticipacaoEleitoralCreate):
    db = get_db()

    documento = dados.model_dump(mode="json")

    documento["_id"] = (
        f"{documento['codigo_ibge']}_"
        f"{documento['ano']}_"
        f"{documento['turno']}"
    )

    try:
        db["participacao_eleitoral"].insert_one(documento)

        return documento

    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="Essa participação eleitoral já está cadastrada."
        )

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Erro ao acessar o MongoDB."
        )

@router.get("/", response_model=list[ParticipacaoEleitoralRead])
def listar_participacoes(
    municipio: str | None = None,
    ano: int | None = None,
    turno: int | None = Query(default=None, ge=1, le=2),
    comparecimento_min: int | None = Query(default=None, ge=0),
    abstencao_min: int | None = Query(default=None, ge=0),
    data_inicio: date | None = None,
    data_fim: date | None = None,
    ordenar_por: Literal["ano", "turno", "comparecimento", "abstencao", "eleitores_aptos"] = "ano",
    direcao: Literal["asc", "desc"] = "asc",
    pagina: int = Query(default=1, ge=1),
    limite: int = Query(default=10, ge=1, le=100)
):
    db = get_db()

    filtro = {}

    codigo_ibge = buscar_codigo_municipio(db, municipio)

    if codigo_ibge:
        filtro["codigo_ibge"] = codigo_ibge

    if ano is not None:
        filtro["ano"] = ano

    if turno is not None:
        filtro["turno"] = turno

    if comparecimento_min is not None:
        filtro["comparecimento"] = {"$gte": comparecimento_min}

    if abstencao_min is not None:
        filtro["abstencao"] = {"$gte": abstencao_min}

    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(
            status_code=400,
            detail="A data inicial não pode ser posterior à data final."
        )

    if data_inicio or data_fim:
        intervalo = {}

        if data_inicio:
            intervalo["$gte"] = data_inicio.isoformat()

        if data_fim:
            intervalo["$lte"] = data_fim.isoformat()

        filtro["data_eleicao"] = intervalo

    ordem = ASCENDING if direcao == "asc" else DESCENDING

    deslocamento = (pagina - 1) * limite

    try:
        documentos = list(db["participacao_eleitoral"].find(filtro).sort(ordenar_por, ordem).skip(deslocamento).limit(limite))

        return documentos

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Erro ao consultar as participações eleitorais."
        )

@router.put("/{participacao_id}",response_model=ParticipacaoEleitoralRead)
def atualizar_participacao(participacao_id: str, dados: ParticipacaoEleitoralCreate):
    db = get_db()

    documento = dados.model_dump(mode="json")

    novo_id = (f"{documento['codigo_ibge']}_" f"{documento['ano']}_" f"{documento['turno']}")

    if novo_id != participacao_id:
        raise HTTPException(
            status_code=400,
            detail="Não é permitido alterar município, ano ou turno do registro."
        )

    try:
        resultado = db["participacao_eleitoral"].update_one({"_id": participacao_id}, {"$set": documento})

        if resultado.matched_count == 0:
            raise HTTPException(
                status_code=404,
                detail="Participação eleitoral não encontrada."
            )

        documento_atualizado = db["participacao_eleitoral"].find_one({"_id": participacao_id})

        return documento_atualizado

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Erro ao atualizar a participação eleitoral."
        )

@router.delete("/{participacao_id}",status_code=status.HTTP_204_NO_CONTENT)
def excluir_participacao(participacao_id: str):
    db = get_db()

    try:
        resultado = db["participacao_eleitoral"].delete_one({"_id": participacao_id})

        if resultado.deleted_count == 0:
            raise HTTPException(
                status_code=404,
                detail="Participação eleitoral não encontrada."
            )

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Erro ao excluir a participação eleitoral."
        )

@router.get("/analises/participacao")
def analisar_participacao(
    ano: int | None = None,
    turno: int | None = Query(default=None, ge=1, le=2),
    municipio: str | None = None
):
    db = get_db()

    # Filtros iniciais
    filtro = {}

    if ano is not None:
        filtro["ano"] = ano

    if turno is not None:
        filtro["turno"] = turno

    codigo_ibge = buscar_codigo_municipio(db, municipio)

    if codigo_ibge:
        filtro["codigo_ibge"] = codigo_ibge

    # Pipeline de agregação
    pipeline = [
        {
            "$match": filtro
        },
        {
            "$lookup": {
                "from": "municipios",
                "localField": "codigo_ibge",
                "foreignField": "codigo_ibge",
                "as": "dados_municipio"
            }
        },
        {
            "$unwind": "$dados_municipio"
        },
        {
            "$project": {
                "_id": 0,
                "codigo_ibge": 1,
                "nome_municipio": "$dados_municipio.nome",
                "ano": 1,
                "turno": 1,
                "populacao_2022": "$dados_municipio.populacao_2022",
                "populacao_estimada_2024": "$dados_municipio.populacao_estimada_2024",
                "eleitores_aptos": 1,
                "comparecimento": 1,
                "abstencao": 1,

                "taxa_comparecimento": {
                    "$cond": [
                        {"$gt": ["$eleitores_aptos", 0]},
                        {
                            "$round": [
                                {
                                    "$multiply": [
                                        {
                                            "$divide": [
                                                "$comparecimento",
                                                "$eleitores_aptos"
                                            ]
                                        },
                                        100
                                    ]
                                },
                                2
                            ]
                        },
                        0
                    ]
                },

                "taxa_abstencao": {
                    "$cond": [
                        {"$gt": ["$eleitores_aptos", 0]},
                        {
                            "$round": [
                                {
                                    "$multiply": [
                                        {
                                            "$divide": [
                                                "$abstencao",
                                                "$eleitores_aptos"
                                            ]
                                        },
                                        100
                                    ]
                                },
                                2
                            ]
                        },
                        0
                    ]
                },

                "percentual_eleitores_sobre_populacao": {
                    "$cond": [
                        {
                            "$gt": [
                                "$dados_municipio.populacao_estimada_2024",
                                0
                            ]
                        },
                        {
                            "$round": [
                                {
                                    "$multiply": [
                                        {
                                            "$divide": [
                                                "$eleitores_aptos",
                                                "$dados_municipio.populacao_estimada_2024"
                                            ]
                                        },
                                        100
                                    ]
                                },
                                2
                            ]
                        },
                        0
                    ]
                }
            }
        },
        {
            "$sort": {
                "nome_municipio": 1
            }
        }
    ]

    try:
        resultado = list(db["participacao_eleitoral"].aggregate(pipeline))

        return resultado

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Erro ao realizar a análise da participação eleitoral."
        )

@router.get("/analises/resumo")
def resumo_estatistico(
    ano: int | None = None,
    turno: int | None = Query(default=None, ge=1, le=2)
):
    db = get_db()

    # Filtros iniciais
    filtro = {}

    if ano is not None:
        filtro["ano"] = ano

    if turno is not None:
        filtro["turno"] = turno

    # Pipeline de agregação
    pipeline = [
        {
            "$match": filtro
        },
        {
            "$addFields": {
                "taxa_comparecimento_municipal": {
                    "$cond": [
                        {"$gt": ["$eleitores_aptos", 0]},
                        {
                            "$multiply": [
                                {
                                    "$divide": [
                                        "$comparecimento",
                                        "$eleitores_aptos"
                                    ]
                                },
                                100
                            ]
                        },
                        0
                    ]
                }
            }
        },
        {
            "$group": {
                "_id": {
                    "ano": "$ano",
                    "turno": "$turno"
                },
                "total_municipios": {"$sum": 1},
                "total_eleitores_aptos": {
                    "$sum": "$eleitores_aptos"
                },
                "total_comparecimento": {
                    "$sum": "$comparecimento"
                },
                "total_abstencao": {
                    "$sum": "$abstencao"
                },
                "media_eleitores_aptos": {
                    "$avg": "$eleitores_aptos"
                },
                "media_taxa_comparecimento": {
                    "$avg": "$taxa_comparecimento_municipal"
                }
            }
        },
        {
            "$project": {
                "_id": 0,
                "ano": "$_id.ano",
                "turno": "$_id.turno",
                "total_municipios": 1,
                "total_eleitores_aptos": 1,
                "total_comparecimento": 1,
                "total_abstencao": 1,
                "media_eleitores_aptos": {
                    "$round": ["$media_eleitores_aptos", 2]
                },
                "media_taxa_comparecimento": {
                    "$round": ["$media_taxa_comparecimento", 2]
                },
                "taxa_geral_comparecimento": {
                    "$cond": [
                        {"$gt": ["$total_eleitores_aptos", 0]},
                        {
                            "$round": [
                                {
                                    "$multiply": [
                                        {
                                            "$divide": [
                                                "$total_comparecimento",
                                                "$total_eleitores_aptos"
                                            ]
                                        },
                                        100
                                    ]
                                },
                                2
                            ]
                        },
                        0
                    ]
                },
                "taxa_geral_abstencao": {
                    "$cond": [
                        {"$gt": ["$total_eleitores_aptos", 0]},
                        {
                            "$round": [
                                {
                                    "$multiply": [
                                        {
                                            "$divide": [
                                                "$total_abstencao",
                                                "$total_eleitores_aptos"
                                            ]
                                        },
                                        100
                                    ]
                                },
                                2
                            ]
                        },
                        0
                    ]
                }
            }
        },
        {
            "$sort": {
                "ano": 1,
                "turno": 1
            }
        }
    ]

    try:
        resultado = list(
            db["participacao_eleitoral"].aggregate(pipeline)
        )

        return resultado

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Erro ao gerar o resumo estatístico."
        )

@router.get("/analises/comparativo")
def comparar_municipios(
    ano: int | None = None,
    turno: int | None = Query(default=None, ge=1, le=2),
    indicador: Literal[
        "taxa_comparecimento",
        "taxa_abstencao",
        "percentual_eleitores_sobre_populacao"
    ] = "taxa_comparecimento",
    direcao: Literal["asc", "desc"] = "desc",
    limite: int = Query(default=5, ge=1, le=5)
):
    db = get_db()

    # Filtros
    filtro = {}

    if ano is not None:
        filtro["ano"] = ano

    if turno is not None:
        filtro["turno"] = turno

    # Direção da ordenação
    ordem = 1 if direcao == "asc" else -1

    pipeline = [
        {
            "$match": filtro
        },
        {
            "$lookup": {
                "from": "municipios",
                "localField": "codigo_ibge",
                "foreignField": "codigo_ibge",
                "as": "dados_municipio"
            }
        },
        {
            "$unwind": "$dados_municipio"
        },
        {
            "$project": {
                "_id": 0,
                "codigo_ibge": 1,
                "nome_municipio": "$dados_municipio.nome",
                "ano": 1,
                "turno": 1,
                "eleitores_aptos": 1,
                "comparecimento": 1,
                "abstencao": 1,
                "populacao_estimada_2024": (
                    "$dados_municipio.populacao_estimada_2024"
                ),

                "taxa_comparecimento": {
                    "$cond": [
                        {"$gt": ["$eleitores_aptos", 0]},
                        {
                            "$multiply": [
                                {
                                    "$divide": [
                                        "$comparecimento",
                                        "$eleitores_aptos"
                                    ]
                                },
                                100
                            ]
                        },
                        0
                    ]
                },

                "taxa_abstencao": {
                    "$cond": [
                        {"$gt": ["$eleitores_aptos", 0]},
                        {
                            "$multiply": [
                                {
                                    "$divide": [
                                        "$abstencao",
                                        "$eleitores_aptos"
                                    ]
                                },
                                100
                            ]
                        },
                        0
                    ]
                },

                "percentual_eleitores_sobre_populacao": {
                    "$cond": [
                        {
                            "$gt": [
                                "$dados_municipio.populacao_estimada_2024",
                                0
                            ]
                        },
                        {
                            "$multiply": [
                                {
                                    "$divide": [
                                        "$eleitores_aptos",
                                        "$dados_municipio.populacao_estimada_2024"
                                    ]
                                },
                                100
                            ]
                        },
                        0
                    ]
                }
            }
        },
        {
            "$sort": {
                indicador: ordem,
                "codigo_ibge": 1
            }
        },
        {
            "$limit": limite
        }
    ]

    try:
        resultado = list(
            db["participacao_eleitoral"].aggregate(pipeline)
        )

        return resultado

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Erro ao comparar os municípios."
        )

@router.get("/analises/relatorio")
def gerar_relatorio(
    ano: int = 2024,
    turno: int = Query(default=1, ge=1, le=2)
):
    db = get_db()

    pipeline = [
        {
            "$match": {
                "ano": ano,
                "turno": turno
            }
        },
        {
            "$lookup": {
                "from": "municipios",
                "localField": "codigo_ibge",
                "foreignField": "codigo_ibge",
                "as": "dados_municipio"
            }
        },
        {
            "$unwind": "$dados_municipio"
        },
        {
            "$project": {
                "_id": 0,
                "codigo_ibge": 1,
                "nome_municipio": "$dados_municipio.nome",
                "ano": 1,
                "turno": 1,

                "populacao_2022": "$dados_municipio.populacao_2022",
                "populacao_estimada_2024": "$dados_municipio.populacao_estimada_2024",
                "densidade_demografica": "$dados_municipio.densidade_demografica_2022",

                "eleitores_aptos": 1,
                "comparecimento": 1,
                "abstencao": 1,

                "taxa_comparecimento": {
                    "$cond": [
                        {"$gt": ["$eleitores_aptos", 0]},
                        {
                            "$round": [
                                {
                                    "$multiply": [
                                        {
                                            "$divide": [
                                                "$comparecimento",
                                                "$eleitores_aptos"
                                            ]
                                        },
                                        100
                                    ]
                                },
                                2
                            ]
                        },
                        0
                    ]
                },

                "taxa_abstencao": {
                    "$cond": [
                        {"$gt": ["$eleitores_aptos", 0]},
                        {
                            "$round": [
                                {
                                    "$multiply": [
                                        {
                                            "$divide": [
                                                "$abstencao",
                                                "$eleitores_aptos"
                                            ]
                                        },
                                        100
                                    ]
                                },
                                2
                            ]
                        },
                        0
                    ]
                },

                "percentual_eleitores_sobre_populacao": {
                    "$cond": [
                        {
                            "$gt": [
                                "$dados_municipio.populacao_estimada_2024",
                                0
                            ]
                        },
                        {
                            "$round": [
                                {
                                    "$multiply": [
                                        {
                                            "$divide": [
                                                "$eleitores_aptos",
                                                "$dados_municipio.populacao_estimada_2024"
                                            ]
                                        },
                                        100
                                    ]
                                },
                                2
                            ]
                        },
                        0
                    ]
                }
            }
        },
        {
            "$sort": {
                "nome_municipio": 1
            }
        }
    ]

    try:
        resultado = list(
            db["participacao_eleitoral"].aggregate(pipeline)
        )

        return {
            "titulo": "Relatório Eleitoral e Demográfico",
            "ano": ano,
            "turno": turno,
            "total_municipios": len(resultado),
            "dados": resultado
        }

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Erro ao gerar o relatório eleitoral."
        )
    
@router.get("/{participacao_id}",response_model=ParticipacaoEleitoralRead)
def consultar_participacao(participacao_id: str):
    db = get_db()

    try:
        documento = db["participacao_eleitoral"].find_one({"_id": participacao_id})

        if documento is None:
            raise HTTPException(
                status_code=404,
                detail="Participação eleitoral não encontrada."
            )

        return documento

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Erro ao consultar a participação eleitoral."
        )