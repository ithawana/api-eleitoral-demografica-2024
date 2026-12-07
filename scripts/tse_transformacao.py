import csv
from datetime import datetime

from scripts.ibge_transformacao import PASTA_DADOS, CODIGOS_MUNICIPIOS


CODIGOS_TSE = {
    codigo_tse: codigo_ibge
    for codigo_ibge, codigo_tse in CODIGOS_MUNICIPIOS.items()
}


def data_iso(valor):
    return datetime.strptime(valor, "%d/%m/%Y").date().isoformat()


def transformar_candidatos():
    candidatos = []

    with open(
        PASTA_DADOS / "consulta_cand_2024_CE.csv",
        encoding="latin-1",
        newline=""
    ) as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=";")

        for linha in leitor:
            codigo_tse = linha["SG_UE"]

            if codigo_tse not in CODIGOS_TSE:
                continue

            candidato = {
                "_id": linha["SQ_CANDIDATO"],
                "sq_candidato": linha["SQ_CANDIDATO"],
                "codigo_ibge": CODIGOS_TSE[codigo_tse],
                "nome": linha["NM_CANDIDATO"],
                "nome_urna": linha["NM_URNA_CANDIDATO"],
                "numero": linha["NR_CANDIDATO"],
                "cargo": linha["DS_CARGO"],
                "partido": linha["SG_PARTIDO"],
                "genero": linha["DS_GENERO"],
                "escolaridade": linha["DS_GRAU_INSTRUCAO"],
                "raca": linha["DS_COR_RACA"],
                "situacao": linha["DS_SIT_TOT_TURNO"],
                "data_eleicao": data_iso(linha["DT_ELEICAO"])
            }

            candidatos.append(candidato)

    return candidatos

def transformar_eleitorado():
    eleitorado = {}

    with open(
        PASTA_DADOS / "perfil_eleitorado_2024_CE.csv",
        encoding="latin-1",
        newline=""
    ) as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=";")

        for linha in leitor:
            codigo_tse = linha["CD_MUNICIPIO"]

            if codigo_tse not in CODIGOS_TSE:
                continue

            codigo_ibge = CODIGOS_TSE[codigo_tse]
            ano = int(linha["AA_ELEICAO"])

            if codigo_ibge not in eleitorado:
                eleitorado[codigo_ibge] = {
                    "_id": f"{codigo_ibge}_{ano}",
                    "codigo_ibge": codigo_ibge,
                    "ano": ano,
                    "total_eleitores": 0,
                    "eleitores_feminino": 0,
                    "eleitores_masculino": 0,
                    "eleitores_16_17": 0,
                    "eleitores_18_24": 0,
                    "eleitores_60_mais": 0
                }

            quantidade = int(linha["QT_ELEITORES"])
            genero = linha["DS_GENERO"].strip().upper()
            faixa_etaria = linha["DS_FAIXA_ETARIA"].strip()

            documento = eleitorado[codigo_ibge]

            documento["total_eleitores"] += quantidade

            if genero == "FEMININO":
                documento["eleitores_feminino"] += quantidade

            elif genero == "MASCULINO":
                documento["eleitores_masculino"] += quantidade

            idade_inicial = faixa_etaria.split(" ")[0]

            if idade_inicial.isdigit():
                idade = int(idade_inicial)

                if 16 <= idade <= 17:
                    documento["eleitores_16_17"] += quantidade

                elif 18 <= idade <= 24:
                    documento["eleitores_18_24"] += quantidade

                elif idade >= 60:
                    documento["eleitores_60_mais"] += quantidade

    return list(eleitorado.values())

def transformar_resultados_eleitorais():
    resultados = {}

    with open(
        PASTA_DADOS / "votacao_candidato_munzona_2024_CE.csv",
        encoding="latin-1",
        newline=""
    ) as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=";")

        for linha in leitor:
            codigo_tse = linha["CD_MUNICIPIO"]

            if codigo_tse not in CODIGOS_TSE:
                continue

            codigo_ibge = CODIGOS_TSE[codigo_tse]
            sq_candidato = linha["SQ_CANDIDATO"]
            ano = int(linha["ANO_ELEICAO"])
            turno = int(linha["NR_TURNO"])
            zona = int(linha["NR_ZONA"])

            identificador = (
                f"{sq_candidato}_{codigo_ibge}_{ano}_{turno}_{zona}"
            )

            if identificador not in resultados:
                resultados[identificador] = {
                    "_id": identificador,
                    "sq_candidato": sq_candidato,
                    "codigo_ibge": codigo_ibge,
                    "ano": ano,
                    "turno": turno,
                    "zona_eleitoral": zona,
                    "cargo": linha["DS_CARGO"],
                    "votos_nominais": 0,
                    "votos_nominais_validos": 0,
                    "data_eleicao": data_iso(linha["DT_ELEICAO"])
                }

            resultados[identificador]["votos_nominais"] += int(
                linha["QT_VOTOS_NOMINAIS"]
            )

            resultados[identificador]["votos_nominais_validos"] += int(
                linha["QT_VOTOS_NOMINAIS_VALIDOS"]
            )

    return list(resultados.values())

def transformar_participacao_eleitoral():
    participacao = {}

    datas_eleicao = {
        (r["codigo_ibge"], r["ano"], r["turno"]): r["data_eleicao"]
        for r in transformar_resultados_eleitorais()
    }

    with open(
        PASTA_DADOS / "perfil_comparecimento_abstencao_2024_CE.csv",
        encoding="latin-1",
        newline=""
    ) as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=";")

        for linha in leitor:
            codigo_tse = linha["CD_MUNICIPIO"]

            if codigo_tse not in CODIGOS_TSE:
                continue

            codigo_ibge = CODIGOS_TSE[codigo_tse]
            ano = int(linha["ANO_ELEICAO"])
            turno = int(linha["NR_TURNO"])

            identificador = f"{codigo_ibge}_{ano}_{turno}"

            if identificador not in participacao:
                participacao[identificador] = {
                    "_id": identificador,
                    "codigo_ibge": codigo_ibge,
                    "codigo_tse": codigo_tse,
                    "ano": ano,
                    "turno": turno,
                    "data_eleicao": datas_eleicao[
                        (codigo_ibge, ano, turno)
                    ],
                    "eleitores_aptos": 0,
                    "comparecimento": 0,
                    "abstencao": 0
                }

            documento = participacao[identificador]

            documento["eleitores_aptos"] += int(
                linha["QT_APTOS"]
            )

            documento["comparecimento"] += int(
                linha["QT_COMPARECIMENTO"]
            )

            documento["abstencao"] += int(
                linha["QT_ABSTENCAO"]
            )

    return list(participacao.values())


if __name__ == "__main__":
    candidatos = transformar_candidatos()
    eleitorado = transformar_eleitorado()
    resultados = transformar_resultados_eleitorais()
    participacao = transformar_participacao_eleitoral()

    print(f"Total de candidatos: {len(candidatos)}")
    print(f"Total de documentos de eleitorado: {len(eleitorado)}")
    print(f"Total de resultados eleitorais: {len(resultados)}")
    print(f"Total de documentos de participacao: {len(participacao)}")

    ids_candidatos = {c["_id"] for c in candidatos}

    print(
        f"Resultados sem candidato correspondente: "
        f"{sum(1 for r in resultados if r['sq_candidato'] not in ids_candidatos)}"
    )

    for documento in participacao:
        if documento["eleitores_aptos"] != (
            documento["comparecimento"] + documento["abstencao"]
        ):
            print("Atencao: inconsistencia na participacao eleitoral.")