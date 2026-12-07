import csv
from pathlib import Path

PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"

CODIGOS_MUNICIPIOS = {
    "2301851": "13382",
    "2302800": "13552",
    "2305233": "13188",
    "2306405": "14290",
    "2311306": "15270"
}


def ler_tabela(nome_arquivo):
    dados = {}

    with open(
        PASTA_DADOS / nome_arquivo,
        encoding="utf-8-sig",
        newline=""
    ) as arquivo:
        leitor = csv.reader(arquivo, delimiter=";")

        for linha in leitor:
            if linha and linha[0].startswith("Fonte:"):
                break

            if len(linha) == 3 and linha[0].isdigit():
                dados[linha[0]] = {
                    "nome": linha[1],
                    "valor": linha[2]
                }

    return dados


def transformar_municipios():
    populacao = ler_tabela("populacao_2022.csv")
    estimativa = ler_tabela("populacao_estimada_2024.csv")
    densidade = ler_tabela("densidade_demografica_2022.csv")

    municipios = []

    for codigo_ibge, codigo_tse in CODIGOS_MUNICIPIOS.items():

        municipio = {
            "_id": codigo_ibge,
            "codigo_ibge": codigo_ibge,
            "codigo_tse": codigo_tse,
            "nome": populacao[codigo_ibge]["nome"].replace(" (CE)", ""),
            "uf": "CE",
            "regiao": "Nordeste",
            "populacao_2022": int(populacao[codigo_ibge]["valor"]),
            "populacao_estimada_2024": int(estimativa[codigo_ibge]["valor"]),
            "densidade_demografica_2022": float(
                densidade[codigo_ibge]["valor"].replace(",", ".")
            )
        }

        municipios.append(municipio)

    return municipios


if __name__ == "__main__":
    municipios = transformar_municipios()

    for municipio in municipios:
        print(municipio)

    print(f"Total de municípios: {len(municipios)}")