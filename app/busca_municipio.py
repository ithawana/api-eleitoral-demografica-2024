import logging

from fastapi import HTTPException
from pymongo.collation import Collation
from pymongo.errors import PyMongoError


logger = logging.getLogger(__name__)

# Compara textos em português ignorando maiúsculas e acentos ("quixada" = "Quixadá").
SEM_ACENTO = Collation(locale="pt", strength=1)


def codigo_do_municipio(db, municipio):
    municipio = municipio.strip()

    # Aceita o código IBGE (só números) ou o nome da cidade.
    if municipio.isdigit():
        if len(municipio) != 7:
            raise HTTPException(
                status_code=400,
                detail="O código IBGE deve conter exatamente 7 números"
            )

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
        logger.exception("Erro ao consultar o município")

        raise HTTPException(
            status_code=503,
            detail="Erro ao consultar o município"
        )

    return codigo_ibge
