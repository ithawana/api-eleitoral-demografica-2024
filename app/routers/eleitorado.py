from fastapi import APIRouter, HTTPException, Path

from app.database import get_db
from app.schemas import EleitoradoRead


router = APIRouter(
    prefix="/eleitorado",
    tags=["Eleitorado"]
)


@router.get("", response_model=list[EleitoradoRead])
def listar_eleitorado():
    db = get_db()

    return list(db["eleitorado"].find())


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