from fastapi import APIRouter, HTTPException, status
from pymongo.errors import PyMongoError, DuplicateKeyError

from app.database import get_db
from app.schemas import (ParticipacaoEleitoralCreate, ParticipacaoEleitoralRead)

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
def listar_participacoes():
    db = get_db()

    try:
        documentos = list(db["participacao_eleitoral"].find())

        return documentos

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Erro ao consultar as participações eleitorais."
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
