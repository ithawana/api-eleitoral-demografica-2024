from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, JSONResponse
from pymongo.errors import PyMongoError
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.database import get_client
from app.routers import (analises_demograficas, candidatos, eleitorado, municipios, participacao, resultados_eleitorais)

app = FastAPI(
    title="API Eleitoral e Demográfica 2024",
    description="Integração de dados abertos do TSE e do IBGE.",
    version="1.0.0",
    docs_url=None
)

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

app.include_router(municipios.router)
app.include_router(eleitorado.router)
app.include_router(analises_demograficas.router)
app.include_router(candidatos.router)
app.include_router(participacao.router)
app.include_router(resultados_eleitorais.router)

# Mensagens de validação do Pydantic traduzidas para português.
MENSAGENS_VALIDACAO = {
    "missing": "campo obrigatório",
    "string_type": "deve ser um texto",
    "string_too_short": "não pode ficar vazio",
    "int_type": "deve ser um número inteiro",
    "int_parsing": "deve ser um número inteiro",
    "bool_parsing": "deve ser true ou false",
    "date_type": "deve ser uma data no formato AAAA-MM-DD",
    "date_parsing": "deve ser uma data no formato AAAA-MM-DD",
    "date_from_datetime_parsing": "deve ser uma data no formato AAAA-MM-DD",
    "greater_than": "deve ser maior que {gt}",
    "greater_than_equal": "deve ser maior ou igual a {ge}",
    "less_than": "deve ser menor que {lt}",
    "less_than_equal": "deve ser menor ou igual a {le}",
    "extra_forbidden": "campo não permitido",
    "model_attributes_type": "deve ser um objeto JSON",
    "list_type": "deve ser uma lista"
}

MENSAGENS_FORMATO = {
    "codigo_ibge": "deve conter exatamente 7 números",
    "codigo_tse": "deve conter exatamente 5 números"
}

MENSAGENS_HTTP = {
    "Not Found": "Rota não encontrada",
    "Method Not Allowed": "Método não permitido para esta rota"
}


def traduzir_erro(erro):
    if erro["type"] == "json_invalid":
        return "o JSON enviado é inválido"

    campo = ".".join(str(parte) for parte in erro["loc"][1:])

    if not campo and erro["type"] == "missing":
        return "o corpo da requisição é obrigatório"

    if erro["type"] == "string_pattern_mismatch":
        mensagem = MENSAGENS_FORMATO.get(campo, "deve conter apenas números")
    elif erro["type"] == "literal_error":
        opcoes = erro["ctx"]["expected"].replace("'", "").replace(" or ", ", ")
        mensagem = f"escolha uma destas opções: {opcoes}"
    else:
        mensagem = MENSAGENS_VALIDACAO.get(erro["type"], "valor inválido")
        mensagem = mensagem.format(**erro.get("ctx", {}))

    if not campo:
        return mensagem

    return f"{campo}: {mensagem}"


@app.exception_handler(RequestValidationError)
def erro_validacao(request, erro):
    mensagens = [traduzir_erro(item) for item in erro.errors()]

    return JSONResponse(
        status_code=422,
        content={"detail": "; ".join(mensagens)}
    )


@app.exception_handler(StarletteHTTPException)
def erro_http(request, erro):
    return JSONResponse(
        status_code=erro.status_code,
        content={"detail": MENSAGENS_HTTP.get(erro.detail, erro.detail)},
        headers=erro.headers
    )


@app.get("/docs", include_in_schema=False)
def documentacao():
    pagina = get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - Swagger UI"
    )

    # Esconde o texto "Available values" e mantém só a caixa de seleção.
    estilo = "<style>.parameter__enum { display: none; }</style>"
    html = pagina.body.decode().replace("</head>", f"{estilo}</head>")

    return HTMLResponse(html)