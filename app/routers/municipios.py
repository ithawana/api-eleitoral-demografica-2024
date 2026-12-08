from fastapi import APIRouter, HTTPException, Path

from app.database import get_db
from app.schemas import MunicipioRead


router = APIRouter(
    prefix="/municipios",
    tags=["Municípios"]
)


@router.get("", response_model=list[MunicipioRead])
def listar_municipios():
    db = get_db()

    return list(db["municipios"].find())


@router.get("/{codigo_ibge}", response_model=MunicipioRead)
def buscar_municipio(
    codigo_ibge: str = Path(pattern=r"^\d{7}$")
):
    db = get_db()

    municipio = db["municipios"].find_one({
        "_id": codigo_ibge
    })

    if municipio is None:
        raise HTTPException(
            status_code=404,
            detail="Município não encontrado"
        )

    return municipio