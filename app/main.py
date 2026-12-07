from fastapi import FastAPI, HTTPException
from pymongo.errors import PyMongoError
from app.database import get_client

app = FastAPI(
    title="API Eleitoral e Demográfica 2024",
    description="Integração de dados abertos do TSE e do IBGE.",
    version="1.0.0"
)


@app.get("/", tags=["Sistema"])
def inicio():
    return {
        "mensagem": "API Eleitoral e Demográfica 2024",
        "documentacao": "/docs"
    }


@app.get("/health", tags=["Sistema"])
def health():
    try:
        get_client().admin.command("ping")
    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="MongoDB indisponível"
        )

    return {"status": "ok", "mongodb": "conectado"}