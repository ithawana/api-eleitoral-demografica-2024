from app.database import get_db

from scripts.ibge_transformacao import transformar_municipios

from scripts.tse_transformacao import (
    transformar_candidatos,
    transformar_eleitorado,
    transformar_resultados_eleitorais,
    transformar_participacao_eleitoral
)


def importar_colecao(nome_colecao, documentos):
    db = get_db()
    colecao = db[nome_colecao]

    ids_existentes = {
        documento["_id"]
        for documento in colecao.find({}, {"_id": 1})
    }

    novos_documentos = [
        documento
        for documento in documentos
        if documento["_id"] not in ids_existentes
    ]

    if novos_documentos:
        resultado = colecao.insert_many(novos_documentos)

        print(
            f"{nome_colecao}: "
            f"{len(resultado.inserted_ids)} documentos inseridos."
        )
    else:
        print(f"{nome_colecao}: nenhum documento novo.")


def importar_dados():
    importar_colecao(
        "municipios", transformar_municipios()
    )

    importar_colecao(
        "candidatos", transformar_candidatos()
    )

    importar_colecao(
        "eleitorado", transformar_eleitorado()
    )

    importar_colecao(
        "resultados_eleitorais", transformar_resultados_eleitorais()
    )

    importar_colecao(
        "participacao_eleitoral", transformar_participacao_eleitoral()
    )

    print("Importação concluida com sucesso!")


if __name__ == "__main__":
    importar_dados()