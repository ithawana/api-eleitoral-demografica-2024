from fastapi import APIRouter, HTTPException, Query

from app.database import get_db


router = APIRouter(
    prefix="/analises",
    tags=["Análises demográficas"]
)


@router.get("/municipios")
def estatisticas_municipios(
    populacao_min: int = Query(default=0, ge=0)
):
    db = get_db()

    pipeline = [
        {
            "$match": {
                "populacao_estimada_2024": {
                    "$gte": populacao_min
                }
            }
        },
        {
            "$group": {
                "_id": None,
                "total_municipios": {"$sum": 1},
                "populacao_total_2022": {
                    "$sum": "$populacao_2022"
                },
                "populacao_total_estimada_2024": {
                    "$sum": "$populacao_estimada_2024"
                },
                "media_densidade_demografica": {
                    "$avg": "$densidade_demografica_2022"
                }
            }
        },
        {
            "$project": {
                "_id": 0,
                "total_municipios": 1,
                "populacao_total_2022": 1,
                "populacao_total_estimada_2024": 1,
                "media_densidade_demografica": {
                    "$round": ["$media_densidade_demografica", 2]
                },
                "crescimento_populacional": {
                    "$subtract": [
                        "$populacao_total_estimada_2024",
                        "$populacao_total_2022"
                    ]
                }
            }
        }
    ]

    resultado = list(db["municipios"].aggregate(pipeline))

    if not resultado:
        raise HTTPException(
            status_code=404,
            detail="Nenhum município encontrado"
        )

    return resultado[0]

@router.get("/crescimento-populacional")
def crescimento_populacional(
    limite: int = Query(default=5, ge=1, le=100)
):
    db = get_db()

    pipeline = [
        {
            "$match": {
                "populacao_2022": {"$gt": 0}
            }
        },
        {
            "$project": {
                "_id": 0,
                "codigo_ibge": 1,
                "nome": 1,
                "populacao_2022": 1,
                "populacao_estimada_2024": 1,
                "crescimento_absoluto": {
                    "$subtract": [
                        "$populacao_estimada_2024",
                        "$populacao_2022"
                    ]
                },
                "crescimento_percentual": {
                    "$round": [
                        {
                            "$multiply": [
                                {
                                    "$divide": [
                                        {
                                            "$subtract": [
                                                "$populacao_estimada_2024",
                                                "$populacao_2022"
                                            ]
                                        },
                                        "$populacao_2022"
                                    ]
                                },
                                100
                            ]
                        },
                        2
                    ]
                }
            }
        },
        {
            "$sort": {
                "crescimento_percentual": -1,
                "codigo_ibge": 1
            }
        },
        {
            "$limit": limite
        }
    ]

    return list(db["municipios"].aggregate(pipeline))

@router.get("/perfil-eleitorado")
def perfil_eleitorado(
    ano: int = 2024,
    codigo_ibge: str | None = Query(
        default=None, pattern=r"^\d{7}$"
    )
):
    db = get_db()

    filtros = {"ano": ano}

    if codigo_ibge:
        filtros["codigo_ibge"] = codigo_ibge

    pipeline = [
        {
            "$match": filtros
        },
        {
            "$group": {
                "_id": None,
                "total_municipios": {"$sum": 1},
                "total_eleitores": {
                    "$sum": "$total_eleitores"
                },
                "eleitores_feminino": {
                    "$sum": "$eleitores_feminino"
                },
                "eleitores_masculino": {
                    "$sum": "$eleitores_masculino"
                },
                "eleitores_16_17": {
                    "$sum": "$eleitores_16_17"
                },
                "eleitores_18_24": {
                    "$sum": "$eleitores_18_24"
                },
                "eleitores_60_mais": {
                    "$sum": "$eleitores_60_mais"
                },
                "media_eleitores_por_municipio": {
                    "$avg": "$total_eleitores"
                }
            }
        },
        {
            "$project": {
                "_id": 0,
                "total_municipios": 1,
                "total_eleitores": 1,
                "eleitores_feminino": 1,
                "eleitores_masculino": 1,
                "eleitores_16_17": 1,
                "eleitores_18_24": 1,
                "eleitores_60_mais": 1,
                "media_eleitores_por_municipio": {
                    "$round": [
                        "$media_eleitores_por_municipio", 2
                    ]
                }
            }
        }
    ]

    resultado = list(db["eleitorado"].aggregate(pipeline))

    if not resultado:
        raise HTTPException(
            status_code=404,
            detail="Nenhum registro de eleitorado encontrado"
        )

    return resultado[0]

@router.get("/eleitorado-por-populacao")
def eleitorado_por_populacao(
    codigo_ibge: str | None = Query(
        default=None, pattern=r"^\d{7}$"
    )
):
    db = get_db()

    filtros = {"ano": 2024}

    if codigo_ibge:
        filtros["codigo_ibge"] = codigo_ibge

    pipeline = [
        {
            "$match": filtros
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
            "$unwind": "$municipio"
        },
        {
            "$match": {
                "municipio.populacao_estimada_2024": {"$gt": 0}
            }
        },
        {
            "$project": {
                "_id": 0,
                "codigo_ibge": 1,
                "municipio": "$municipio.nome",
                "populacao_estimada_2024": (
                    "$municipio.populacao_estimada_2024"
                ),
                "total_eleitores": 1,
                "percentual_eleitorado": {
                    "$round": [
                        {
                            "$multiply": [
                                {
                                    "$divide": [
                                        "$total_eleitores",
                                        "$municipio.populacao_estimada_2024"
                                    ]
                                },
                                100
                            ]
                        },
                        2
                    ]
                }
            }
        },
        {
            "$sort": {
                "percentual_eleitorado": -1,
                "codigo_ibge": 1
            }
        }
    ]

    return list(db["eleitorado"].aggregate(pipeline))