from pymongo import ASCENDING

from app.database import get_db


def criar_indices():
    db = get_db()

    db["municipios"].create_index(
        [("populacao_estimada_2024", ASCENDING)],
        name="idx_populacao_estimada"
    )

    db["eleitorado"].create_index(
        [
            ("ano", ASCENDING),
            ("codigo_ibge", ASCENDING)
        ],
        name="idx_eleitorado_ano_municipio"
    )

    db["candidatos"].create_index(
        [("codigo_ibge", ASCENDING)],
        name="idx_candidatos_municipio"
    )

    db["resultados_eleitorais"].create_index(
        [("sq_candidato", ASCENDING)],
        name="idx_resultados_candidato"
    )

    print("Indices criados com sucesso!")


if __name__ == "__main__":
    criar_indices()