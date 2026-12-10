import re
from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from app.busca_municipio import buscar_codigo_municipio
from app.database import get_db
from app.schemas import MunicipioRead


router = APIRouter(
    prefix="/municipios",
    tags=["Municípios"]
)


@router.get("", response_model=list[MunicipioRead])
def listar_municipios(
    nome: str | None = None,
    populacao_min: int | None = Query(default=None, ge=0),
    populacao_max: int | None = Query(default=None, ge=0),
    ordenar_por: Literal[
        "nome",
        "populacao_2022",
        "populacao_estimada_2024",
        "densidade_demografica_2022"
    ] = "nome",
    ordem: Literal["asc", "desc"] = "asc",
    pagina: int = Query(default=1, ge=1),
    limite: int = Query(default=10, ge=1, le=100)
):
    db = get_db()
    filtros = {}

    if nome:
        filtros["nome"] = {
            "$regex": re.escape(nome.strip()),
            "$options": "i"
        }

    if populacao_min is not None and populacao_max is not None:
        if populacao_min > populacao_max:
            raise HTTPException(
                status_code=400,
                detail="A população mínima não pode ser maior que a máxima"
            )

    if populacao_min is not None:
        filtros["populacao_estimada_2024"] = {
            "$gte": populacao_min
        }

    if populacao_max is not None:
        filtros.setdefault("populacao_estimada_2024", {})
        filtros["populacao_estimada_2024"]["$lte"] = populacao_max

    direcao = 1 if ordem == "asc" else -1

    return list(
        db["municipios"].find(filtros)
        .sort([(ordenar_por, direcao), ("_id", 1)])
        .skip((pagina - 1) * limite)
        .limit(limite)
    )


@router.get("/{municipio}", response_model=MunicipioRead)
def buscar_municipio(municipio: str):
    db = get_db()
    codigo_ibge = buscar_codigo_municipio(db, municipio)

    municipio = db["municipios"].find_one({
        "_id": codigo_ibge
    })

    if municipio is None:
        raise HTTPException(
            status_code=404,
            detail="Município não encontrado"
        )

    return municipio