from typing import Literal

from fastapi import APIRouter, HTTPException, Path, Query

from app.database import get_db
from app.schemas import EleitoradoRead


router = APIRouter(
    prefix="/eleitorado",
    tags=["Eleitorado"]
)


@router.get("", response_model=list[EleitoradoRead])
def listar_eleitorado(
    codigo_ibge: str | None = Query(
        default=None, pattern=r"^\d{7}$"
    ),
    ano: int | None = None,
    total_min: int | None = Query(default=None, ge=0),
    total_max: int | None = Query(default=None, ge=0),
    eleitores_60_mais_min: int | None = Query(default=None, ge=0),
    ordenar_por: Literal[
        "total_eleitores",
        "eleitores_feminino",
        "eleitores_masculino",
        "eleitores_16_17",
        "eleitores_18_24",
        "eleitores_60_mais"
    ] = "total_eleitores",
    ordem: Literal["asc", "desc"] = "asc",
    pagina: int = Query(default=1, ge=1),
    limite: int = Query(default=10, ge=1, le=100)
):
    db = get_db()
    filtros = {}

    if codigo_ibge:
        filtros["codigo_ibge"] = codigo_ibge

    if ano is not None:
        filtros["ano"] = ano

    if total_min is not None and total_max is not None:
        if total_min > total_max:
            raise HTTPException(
                status_code=400,
                detail="O total mínimo não pode ser maior que o máximo"
            )

    if total_min is not None:
        filtros["total_eleitores"] = {
            "$gte": total_min
        }

    if total_max is not None:
        filtros.setdefault("total_eleitores", {})
        filtros["total_eleitores"]["$lte"] = total_max

    if eleitores_60_mais_min is not None:
        filtros["eleitores_60_mais"] = {
            "$gte": eleitores_60_mais_min
        }

    direcao = 1 if ordem == "asc" else -1

    return list(
        db["eleitorado"].find(filtros)
        .sort([(ordenar_por, direcao), ("_id", 1)])
        .skip((pagina - 1) * limite)
        .limit(limite)
    )


@router.get("/{id_eleitorado}", response_model=EleitoradoRead)
def buscar_eleitorado(
    id_eleitorado: str = Path(pattern=r"^\d{7}_\d{4}$")
):
    db = get_db()

    eleitorado = db["eleitorado"].find_one({
        "_id": id_eleitorado
    })

    if eleitorado is None:
        raise HTTPException(
            status_code=404,
            detail="Eleitorado não encontrado"
        )

    return eleitorado