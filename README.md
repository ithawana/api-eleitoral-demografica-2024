# API Eleitoral e Demográfica — Eleições 2024

API RESTful para armazenamento, consulta e análise de dados eleitorais e demográficos de municípios do Ceará. O projeto cruza dados abertos do **TSE** (eleições municipais de 2024) com indicadores do **IBGE** e foi desenvolvido com **FastAPI**, **MongoDB** e **PyMongo** para o Projeto 3 da disciplina de Persistência.

Link da apresentação do projeto: https://drive.google.com/file/d/19z4-fbeW-b5h8xZcZ81eWKMlKQrEBDyl/view?usp=sharing

## Sumário

- [Escopo](#escopo)
- [Fontes dos dados](#fontes-dos-dados)
- [Tecnologias utilizadas](#tecnologias-utilizadas)
- [Organização da aplicação](#organização-da-aplicação)
- [Modelagem documental](#modelagem-documental)
- [Instalação](#instalação)
- [Configuração](#configuração)
- [Importação dos dados](#importação-dos-dados)
- [Execução](#execução)
- [Endpoints](#endpoints)
- [Exemplos de consultas e resultados](#exemplos-de-consultas-e-resultados)
- [Validações e tratamento de erros](#validações-e-tratamento-de-erros)
- [Requisitos atendidos](#requisitos-atendidos)
- [Divisão do trabalho](#divisão-do-trabalho)

## Escopo

O projeto contempla cinco municípios do Ceará, considerando os dados das eleições municipais de 2024 e os indicadores demográficos de cada ano de referência.

| Município | Código IBGE | Código TSE |
|---|---|---|
| Banabuiú | 2301851 | 13382 |
| Canindé | 2302800 | 13552 |
| Horizonte | 2305233 | 13188 |
| Itapipoca | 2306405 | 14290 |
| Quixadá | 2311306 | 15270 |

## Fontes dos dados

| Fonte | Arquivo utilizado | Informações de interesse |
|---|---|---|
| IBGE — Censo 2022 | `populacao_2022.csv` | População dos municípios em 2022 |
| IBGE — Estimativas de população | `populacao_estimada_2024.csv` | População estimada em 2024 |
| IBGE — Censo 2022 | `densidade_demografica_2022.csv` | Habitantes por km² em 2022 |
| TSE — Candidatos 2024 | `consulta_cand_2024_CE.csv` | Informações das candidaturas |
| TSE — Eleitorado 2024 | `perfil_eleitorado_2024_CE.csv` | Características do eleitorado |
| TSE — Resultados 2024 | `votacao_candidato_munzona_2024_CE.csv` | Votação dos candidatos por município e zona |
| TSE — Comparecimento e abstenção 2024 | `perfil_comparecimento_abstencao_2024_CE.csv` | Eleitores que compareceram ou se abstiveram |

Links de origem:

- IBGE — API de serviço de dados: https://servicodados.ibge.gov.br/api/docs
- TSE — Portal de Dados Abertos: https://dadosabertos.tse.jus.br/

## Tecnologias utilizadas

- **Python** — linguagem da aplicação e dos scripts de dados
- **FastAPI** — criação da API e documentação automática no Swagger
- **Uvicorn** — servidor da aplicação
- **MongoDB** — banco de dados orientado a documentos
- **PyMongo** — conexão e operações com o MongoDB
- **Pydantic** — validação dos dados de entrada e de resposta
- **python-dotenv** — leitura das variáveis de ambiente
- **MongoDB Compass** — visualização das coleções

## Organização da aplicação

```
api-eleitoral-demografica-2024/
├── app/
│   ├── main.py                      # inicialização da API, routers, tratamento de erros e /docs
│   ├── config.py                    # leitura das variáveis de ambiente
│   ├── busca_municipio.py           # busca do município pelo nome ou pelo código IBGE
│   ├── database.py                  # conexão com o MongoDB
│   ├── schemas.py                   # modelos Pydantic de entrada e resposta
│   └── routers/
│       ├── municipios.py            # consultas de municípios
│       ├── eleitorado.py            # consultas de eleitorado
│       ├── analises_demograficas.py # análises demográficas (IBGE x TSE)
│       ├── candidatos.py            # CRUD, filtros e análises de candidatos
│       ├── resultados_eleitorais.py # consultas, rankings e agregações de votação
│       └── participacao.py          # CRUD, análises e relatório de participação
├── scripts/
│   ├── ibge_transformacao.py        # limpeza e transformação dos dados do IBGE
│   ├── tse_transformacao.py         # limpeza e transformação dos dados do TSE
│   ├── importar_dados.py            # importação dos documentos para o MongoDB
│   └── criar_indices.py             # criação dos índices
├── dados/                           # arquivos CSV (não versionados)
├── .env.example
├── requirements.txt
└── README.md
```

## Modelagem documental

### Coleções

| Coleção | Fonte | Finalidade | Documentos |
|---|---|---|---|
| `municipios` | IBGE | Informações municipais e demográficas | 5 |
| `candidatos` | TSE | Informações das candidaturas | 619 |
| `eleitorado` | TSE | Perfil consolidado do eleitorado | 5 |
| `resultados_eleitorais` | TSE | Votação dos candidatos por zona e turno | 570 |
| `participacao_eleitoral` | TSE | Comparecimento e abstenção | 5 |
| **Total** | | | **1.204** |

### Atributos

#### `municipios`

Coleção central da integração entre o IBGE e o TSE.

| Atributo | Tipo | Descrição |
|---|---|---|
| `_id` | str | Código IBGE do município |
| `codigo_ibge` | str | Código municipal do IBGE |
| `codigo_tse` | str | Código municipal do TSE |
| `nome` | str | Nome do município |
| `uf` | str | Unidade federativa |
| `regiao` | str | Região geográfica |
| `populacao_2022` | int | População registrada no Censo de 2022 |
| `populacao_estimada_2024` | int | População estimada em 2024 |
| `densidade_demografica_2022` | float | Habitantes por km² no Censo de 2022 |

```json
{
  "_id": "2311306",
  "codigo_ibge": "2311306",
  "codigo_tse": "15270",
  "nome": "Quixadá",
  "uf": "CE",
  "regiao": "Nordeste",
  "populacao_2022": 84168,
  "populacao_estimada_2024": 88483,
  "densidade_demografica_2022": 41.66
}
```

#### `candidatos`

| Atributo | Tipo | Descrição | Coluna original |
|---|---|---|---|
| `_id` | str | Igual ao `sq_candidato` | — |
| `sq_candidato` | str | Identificador da candidatura no TSE | `SQ_CANDIDATO` |
| `codigo_ibge` | str | Referência ao município | obtido pela correspondência municipal |
| `nome` | str | Nome civil | `NM_CANDIDATO` |
| `nome_urna` | str | Nome de urna | `NM_URNA_CANDIDATO` |
| `numero` | str | Número do candidato | `NR_CANDIDATO` |
| `cargo` | str | Cargo disputado | `DS_CARGO` |
| `partido` | str | Sigla do partido | `SG_PARTIDO` |
| `genero` | str | Gênero | `DS_GENERO` |
| `escolaridade` | str | Grau de instrução | `DS_GRAU_INSTRUCAO` |
| `raca` | str | Cor/raça | `DS_COR_RACA` |
| `situacao` | str | Situação ao fim do turno | `DS_SIT_TOT_TURNO` |
| `data_eleicao` | str | Data da eleição (AAAA-MM-DD) | `DT_ELEICAO` |

```json
{
  "_id": "60002165849",
  "sq_candidato": "60002165849",
  "codigo_ibge": "2311306",
  "nome": "LUIZ DIOGENES PINHEIRO NETO",
  "nome_urna": "LUIZ NETO",
  "numero": "55555",
  "cargo": "VEREADOR",
  "partido": "PSD",
  "genero": "MASCULINO",
  "escolaridade": "SUPERIOR COMPLETO",
  "raca": "PARDA",
  "situacao": "ELEITO POR QP",
  "data_eleicao": "2024-10-06"
}
```

#### `eleitorado`

Um documento por município, consolidando o perfil do eleitorado sem armazenar dados individuais de eleitores.

| Atributo | Tipo | Descrição |
|---|---|---|
| `_id` | str | `codigo_ibge` + ano, por exemplo `2311306_2024` |
| `codigo_ibge` | str | Referência ao município |
| `ano` | int | Ano de referência |
| `total_eleitores` | int | Quantidade total de eleitores |
| `eleitores_feminino` | int | Eleitores do gênero feminino |
| `eleitores_masculino` | int | Eleitores do gênero masculino |
| `eleitores_16_17` | int | Eleitores de 16 a 17 anos |
| `eleitores_18_24` | int | Eleitores de 18 a 24 anos |
| `eleitores_60_mais` | int | Eleitores com 60 anos ou mais |

#### `resultados_eleitorais`

| Atributo | Tipo | Descrição |
|---|---|---|
| `_id` | str | `sq_candidato_codigo_ibge_ano_turno_zona`, por exemplo `60002165849_2311306_2024_1_6` |
| `sq_candidato` | str | Referência à candidatura |
| `codigo_ibge` | str | Referência ao município |
| `ano` | int | Ano da eleição |
| `turno` | int | Turno eleitoral |
| `zona_eleitoral` | int | Número da zona eleitoral |
| `cargo` | str | Cargo disputado |
| `votos_nominais` | int | Quantidade de votos nominais |
| `votos_nominais_validos` | int | Quantidade de votos nominais válidos |
| `data_eleicao` | str | Data da eleição (AAAA-MM-DD) |

#### `participacao_eleitoral`

| Atributo | Tipo | Descrição |
|---|---|---|
| `_id` | str | `codigo_ibge` + ano + turno, por exemplo `2311306_2024_1` |
| `codigo_ibge` | str | Referência ao município |
| `codigo_tse` | str | Código eleitoral do município |
| `ano` | int | Ano da eleição |
| `turno` | int | Turno eleitoral |
| `data_eleicao` | str | Data da eleição (AAAA-MM-DD) |
| `eleitores_aptos` | int | Quantidade de eleitores aptos |
| `comparecimento` | int | Eleitores que compareceram |
| `abstencao` | int | Eleitores que não compareceram |

As taxas percentuais de comparecimento e abstenção são calculadas nas consultas, sem precisar armazená-las no banco.

### Padronização dos atributos

- Nomes de atributos em português, em `snake_case`.
- Identificadores e códigos armazenados como texto.
- Quantidades armazenadas como inteiros e valores decimais como `float`.
- Datas no formato `AAAA-MM-DD`.
- Código IBGE como referência comum entre as coleções.

### Relacionamentos

```
municipios ──1:1── eleitorado
     │
     ├──1:N── candidatos ──1:N── resultados_eleitorais
     │                                   │
     ├──1:N──────────────────────────────┘
     │
     └──1:N── participacao_eleitoral
```

| Coleção principal | Coleção relacionada | Cardinalidade | Atributo de referência |
|---|---|---|---|
| `municipios` | `eleitorado` | 1:1 | `codigo_ibge` |
| `municipios` | `candidatos` | 1:N | `codigo_ibge` |
| `municipios` | `resultados_eleitorais` | 1:N | `codigo_ibge` |
| `municipios` | `participacao_eleitoral` | 1:N | `codigo_ibge` |
| `candidatos` | `resultados_eleitorais` | 1:N | `sq_candidato` |

- **R01 — Municípios e Eleitorado (1:1):** cada município possui um único documento com o eleitorado consolidado de 2024.
- **R02 — Municípios e Candidatos (1:N):** um município possui várias candidaturas, e cada candidatura pertence a um município.
- **R03 — Municípios e Resultados Eleitorais (1:N):** um município possui vários registros de votação, considerando candidatos, zonas e turnos.
- **R04 — Municípios e Participação Eleitoral (1:N):** um município possui um registro de participação por turno.
- **R05 — Candidatos e Resultados Eleitorais (1:N):** um candidato possui um registro de votação por zona e turno. Nem toda candidatura possui votação própria (por exemplo, candidatos a vice-prefeito).

O `codigo_tse` é usado durante a transformação para relacionar os códigos municipais do TSE aos do IBGE. Depois disso, o `codigo_ibge` passa a ser a referência comum, permitindo combinar as coleções com `$lookup`.

### Justificativa da modelagem

- Foram usadas **referências entre documentos** em vez de documentos incorporados, para evitar a duplicação das informações e permitir que cada coleção seja consultada e alterada de forma independente. O nome do município, por exemplo, fica guardado apenas em `municipios` e é obtido nas consultas pelo `codigo_ibge`.
- Os resultados ficam em uma coleção própria porque um candidato pode ter vários registros de votação (por zona e turno), e as agregações de votos são feitas diretamente sobre eles.
- O eleitorado e a participação são **consolidados por município**, o que evita armazenar dados individuais de eleitores.
- Foram representados dois tipos de relacionamento, 1:1 e 1:N. Relacionamentos N:N não foram necessários, porque os dados selecionados são representados adequadamente pelas cinco coleções.

### Índices

Criados pelo script `scripts/criar_indices.py`:

| Coleção | Índice | Campos | Consulta otimizada |
|---|---|---|---|
| `municipios` | `idx_populacao_estimada` | `populacao_estimada_2024` | Filtros e ordenação por população |
| `eleitorado` | `idx_eleitorado_ano_municipio` | `ano`, `codigo_ibge` | Busca do eleitorado por ano e município |
| `candidatos` | `idx_candidatos_municipio` | `codigo_ibge` | Filtro de candidatos por município |
| `resultados_eleitorais` | `idx_resultados_candidato` | `sq_candidato` | `$lookup` entre candidatos e resultados |

## Instalação

### Pré-requisitos

- Python
- Git
- Visual Studio Code
- MongoDB Community Server
- MongoDB Compass

### MongoDB

1. Baixe o MongoDB Community Server em https://www.mongodb.com/try/download/community, com as opções **Version:** 8.0, **Platform:** Windows e **Package:** MSI.
2. Execute o instalador, escolha a instalação **Complete** e mantenha marcadas as opções **Install MongoD as a Service** e **Run service as Network Service user**.
3. Marque **Install MongoDB Compass**. Caso ele não seja instalado, baixe em https://www.mongodb.com/try/download/compass.
4. No Compass, clique em **Add New Connection**, use a URI `mongodb://127.0.0.1:27017` e clique em **Connect**.

Não é necessário criar o banco nem as coleções: o script de importação faz isso.

### Projeto

Clone o repositório e abra a pasta:

```powershell
git clone https://github.com/ithawana/api-eleitoral-demografica-2024.git
cd api-eleitoral-demografica-2024
```

Crie e ative o ambiente virtual:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Instale as dependências:

```powershell
python -m pip install -r requirements.txt
```

## Configuração

Crie o arquivo `.env` a partir do `.env.example`:

```powershell
Copy-Item .env.example .env
```

Conteúdo esperado:

```
MONGODB_URI=mongodb://127.0.0.1:27017
MONGODB_DB=eleicoes_2024
```

O arquivo `.env` não deve ser enviado ao GitHub.

## Importação dos dados

### 1. Arquivos CSV

Os arquivos CSV não ficam no repositório. Baixe-os em https://drive.google.com/drive/folders/13DPsOW_fxIIKOg4wr1pzWamV5a1Ib1du?usp=sharing e coloque os sete arquivos na pasta `dados/`, mantendo os nomes:

```
dados/
├── consulta_cand_2024_CE.csv
├── densidade_demografica_2022.csv
├── perfil_comparecimento_abstencao_2024_CE.csv
├── perfil_eleitorado_2024_CE.csv
├── populacao_2022.csv
├── populacao_estimada_2024.csv
└── votacao_candidato_munzona_2024_CE.csv
```

### 2. Transformação

Os scripts de transformação selecionam apenas os cinco municípios do escopo e os atributos relevantes, padronizam tipos, textos e datas, tratam valores ausentes e duplicados e relacionam os códigos do IBGE e do TSE. Para conferir:

```powershell
python -m scripts.ibge_transformacao
python -m scripts.tse_transformacao
```

Resultado esperado da transformação do TSE:

```
Total de candidatos: 619
Total de documentos de eleitorado: 5
Total de resultados eleitorais: 570
Total de documentos de participacao: 5
Resultados sem candidato correspondente: 0
```

### 3. Importação para o MongoDB

```powershell
python -m scripts.importar_dados
```

Na primeira execução:

```
municipios: 5 documentos inseridos.
candidatos: 619 documentos inseridos.
eleitorado: 5 documentos inseridos.
resultados_eleitorais: 570 documentos inseridos.
participacao_eleitoral: 5 documentos inseridos.
Importacao concluida com sucesso!
```

A importação usa `insert_many()` e insere apenas documentos novos: se for executada de novo, os documentos existentes não são duplicados.

### 4. Índices

```powershell
python -m scripts.criar_indices
```

## Execução

```powershell
python -m uvicorn app.main:app --reload
```

- API: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs
- Conexão com o banco: http://127.0.0.1:8000/health

## Endpoints

Todos os endpoints podem ser testados pelo Swagger. Em todas as rotas que filtram por município, o parâmetro `municipio` aceita tanto o nome da cidade (sem diferenciar maiúsculas e acentos, como `quixada`) quanto o código IBGE (`2311306`).

### Sistema

| Método | Rota | Descrição |
|---|---|---|
| GET | `/health` | Verifica a conexão com o MongoDB |

### Municípios e eleitorado

| Método | Rota | Descrição |
|---|---|---|
| GET | `/municipios` | Lista municípios com filtros por nome e população, ordenação e paginação |
| GET | `/municipios/{municipio}` | Consulta um município pelo nome ou pelo código IBGE |
| GET | `/eleitorado` | Lista o eleitorado com filtros, ordenação e paginação |
| GET | `/eleitorado/{id_eleitorado}` | Consulta o eleitorado de um município |

### Análises demográficas

| Método | Rota | Descrição |
|---|---|---|
| GET | `/analises/municipios` | Estatísticas gerais dos municípios |
| GET | `/analises/crescimento-populacional` | Crescimento populacional entre 2022 e 2024 |
| GET | `/analises/perfil-eleitorado` | Perfil do eleitorado por gênero e faixa etária |
| GET | `/analises/eleitorado-por-populacao` | Proporção de eleitores em relação à população |

### Candidatos

| Método | Rota | Descrição |
|---|---|---|
| GET | `/candidatos` | Lista candidatos com filtros (município, cargo, partido, eleito, nome), ordenação e paginação |
| POST | `/candidatos` | Cadastra um candidato |
| GET | `/candidatos/{sq_candidato}` | Consulta um candidato |
| PATCH | `/candidatos/{sq_candidato}` | Atualiza campos de um candidato |
| DELETE | `/candidatos/{sq_candidato}` | Exclui um candidato e os seus resultados |
| GET | `/candidatos/{sq_candidato}/resultados` | Candidato com a sua votação por zona (`$lookup`) |
| GET | `/candidatos/analises/perfil` | Total de candidatos e percentual de eleitos por gênero, raça, escolaridade, partido ou cargo |

### Resultados eleitorais

| Método | Rota | Descrição |
|---|---|---|
| GET | `/resultados-eleitorais` | Lista resultados com filtros (candidato, município, cargo, turno, zona, faixa de votos), ordenação e paginação |
| GET | `/resultados-eleitorais/{id_resultado}` | Consulta um resultado |
| GET | `/resultados-eleitorais/analises/ranking` | Ranking dos candidatos mais votados |
| GET | `/resultados-eleitorais/analises/partidos` | Total e média de votos por partido |
| GET | `/resultados-eleitorais/analises/municipios` | Totais, médias e maior votação por município e cargo |

### Participação eleitoral

| Método | Rota | Descrição |
|---|---|---|
| POST | `/participacao-eleitoral/` | Cadastra um registro de participação |
| GET | `/participacao-eleitoral/` | Lista participações com filtros, intervalo de datas, ordenação e paginação |
| GET | `/participacao-eleitoral/{participacao_id}` | Consulta uma participação |
| PUT | `/participacao-eleitoral/{participacao_id}` | Atualiza uma participação |
| DELETE | `/participacao-eleitoral/{participacao_id}` | Exclui uma participação |
| GET | `/participacao-eleitoral/analises/participacao` | Taxas de comparecimento e abstenção com dados do IBGE |
| GET | `/participacao-eleitoral/analises/resumo` | Resumo estatístico da participação |
| GET | `/participacao-eleitoral/analises/comparativo` | Comparativo entre os municípios por indicador |
| GET | `/participacao-eleitoral/analises/relatorio` | Relatório eleitoral e demográfico |

## Exemplos de consultas e resultados

Os resultados abaixo foram obtidos com os dados importados.

### Prefeitos de Quixadá

`GET /candidatos?municipio=quixada&cargo=prefeito`

```json
[
  {
    "sq_candidato": "60002063330",
    "municipio": "Quixadá",
    "nome_urna": "RICARDO SILVEIRA",
    "numero": "55",
    "cargo": "PREFEITO",
    "partido": "PSD",
    "situacao": "ELEITO",
    "codigo_ibge": "2311306"
  },
  {
    "sq_candidato": "60002113929",
    "municipio": "Quixadá",
    "nome_urna": "PROFESSOR VICTOR MARQUES",
    "numero": "13",
    "cargo": "PREFEITO",
    "partido": "PT",
    "situacao": "NÃO ELEITO",
    "codigo_ibge": "2311306"
  }
]
```

### Busca por nome com filtro de eleitos (`$regex` e `$or`)

`GET /candidatos?nome=luiz&eleito=true`

```json
[
  {
    "sq_candidato": "60002165849",
    "municipio": "Quixadá",
    "nome": "LUIZ DIOGENES PINHEIRO NETO",
    "nome_urna": "LUIZ NETO",
    "partido": "PSD",
    "cargo": "VEREADOR",
    "situacao": "ELEITO POR QP"
  }
]
```

### Percentual de eleitos por gênero (`$group`)

`GET /candidatos/analises/perfil?agrupar_por=genero`

```json
[
  { "genero": "MASCULINO", "total_candidatos": 388, "total_eleitos": 68, "percentual_eleitos": 17.53 },
  { "genero": "FEMININO", "total_candidatos": 202, "total_eleitos": 19, "percentual_eleitos": 9.41 }
]
```

### Votação de um candidato (`$lookup` entre candidatos e resultados)

`GET /candidatos/60002165849/resultados`

```json
{
  "sq_candidato": "60002165849",
  "nome_urna": "LUIZ NETO",
  "partido": "PSD",
  "cargo": "VEREADOR",
  "situacao": "ELEITO POR QP",
  "municipio": "Quixadá",
  "total_votos": 2218,
  "total_zonas": 1,
  "votos_por_zona": [
    { "turno": 1, "zona_eleitoral": 6, "votos_nominais": 2218 }
  ]
}
```

### Ranking dos vereadores mais votados de Quixadá

`GET /resultados-eleitorais/analises/ranking?municipio=Quixadá&cargo=vereador&limite=3`

```json
[
  { "posicao": 1, "nome_urna": "LUIZ NETO", "partido": "PSD", "total_votos": 2218, "situacao": "ELEITO POR QP" },
  { "posicao": 2, "nome_urna": "MICHEL JUCÁ", "partido": "PSD", "total_votos": 2131, "situacao": "ELEITO POR QP" },
  { "posicao": 3, "nome_urna": "DARLAN PIABA", "partido": "PSD", "total_votos": 2024, "situacao": "ELEITO POR QP" }
]
```

### Votos por partido para vereador em Quixadá

`GET /resultados-eleitorais/analises/partidos?municipio=quixada&cargo=vereador`

```json
[
  { "partido": "PSD", "total_votos": 16964, "total_candidatos": 18, "media_votos_por_candidato": 942.44 },
  { "partido": "PSB", "total_votos": 8559, "total_candidatos": 16, "media_votos_por_candidato": 534.94 },
  { "partido": "PL", "total_votos": 7883, "total_candidatos": 17, "media_votos_por_candidato": 463.71 }
]
```

### Votação para prefeito por município

`GET /resultados-eleitorais/analises/municipios?cargo=prefeito`

| Município | Total de votos | Maior votação em zona | Candidatos |
|---|---|---|---|
| Banabuiú | 13.550 | 7.583 | 2 |
| Canindé | 48.519 | 27.388 | 2 |
| Horizonte | 49.791 | 36.398 | 3 |
| Itapipoca | 82.276 | 56.361 | 2 |
| Quixadá | 49.282 | 34.121 | 2 |

### Crescimento populacional

`GET /analises/crescimento-populacional?limite=2`

```json
[
  { "nome": "Horizonte", "populacao_2022": 74755, "populacao_estimada_2024": 79934, "crescimento_absoluto": 5179, "crescimento_percentual": 6.93 },
  { "nome": "Itapipoca", "populacao_2022": 131123, "populacao_estimada_2024": 137892, "crescimento_absoluto": 6769, "crescimento_percentual": 5.16 }
]
```

### Eleitorado em relação à população

`GET /analises/eleitorado-por-populacao?municipio=quixada`

```json
[
  { "municipio": "Quixadá", "total_eleitores": 60825, "populacao_estimada_2024": 88483, "percentual_eleitorado": 68.74 }
]
```

### Resumo da participação eleitoral

`GET /participacao-eleitoral/analises/resumo?ano=2024&turno=1`

```json
[
  {
    "total_municipios": 5,
    "total_eleitores_aptos": 296532,
    "total_comparecimento": 256934,
    "total_abstencao": 39598,
    "media_eleitores_aptos": 59306.4,
    "media_taxa_comparecimento": 86.91,
    "taxa_geral_comparecimento": 86.65,
    "taxa_geral_abstencao": 13.35
  }
]
```

### Taxas de participação por município (TSE x IBGE)

`GET /participacao-eleitoral/analises/participacao?ano=2024&turno=1`

| Município | Eleitores aptos | Comparecimento | Abstenção | Eleitores / população |
|---|---|---|---|---|
| Banabuiú | 15.754 | 89,08% | 10,92% | 89,24% |
| Canindé | 59.811 | 85,51% | 14,49% | 77,47% |
| Horizonte | 60.746 | 87,34% | 12,66% | 76,00% |
| Itapipoca | 99.396 | 87,41% | 12,59% | 72,08% |

## Validações e tratamento de erros

- Os dados recebidos são validados com **Pydantic**, e as mensagens de erro de validação são devolvidas em português, por exemplo `{"detail": "codigo_ibge: deve conter exatamente 7 números"}`.
- Os identificadores das rotas são validados antes da consulta, por exemplo `{"detail": "O sq_candidato deve conter apenas números"}`.
- Códigos HTTP utilizados:

| Código | Situação |
|---|---|
| 200 | Consulta ou atualização realizada |
| 201 | Documento cadastrado |
| 204 | Documento excluído |
| 400 | Dado ou identificador inválido |
| 404 | Documento, município ou rota não encontrados |
| 409 | Documento já cadastrado |
| 422 | Erro de validação dos dados enviados |
| 503 | MongoDB indisponível |

- Falhas de comunicação com o MongoDB são tratadas com `PyMongoError` e retornam 503. Nas rotas de candidatos e resultados, essas falhas e as operações de cadastro, atualização e exclusão são registradas com o módulo `logging`.
- No Swagger, os parâmetros com opções fixas (como `ordenar_por`, `ordem` e `agrupar_por`) aparecem como campos de seleção.

## Requisitos atendidos

| Requisito | Como foi atendido |
|---|---|
| RF01 — Importação de dados | Scripts de transformação do IBGE e do TSE e importação com `insert_many()` |
| RF02 — Gerenciamento de documentos | CRUD de candidatos e de participação eleitoral; operações em lote na importação (`insert_many`) e na exclusão de um candidato com os seus resultados (`delete_many`) |
| RF03 — Filtros de consulta | Operadores `$gt`, `$gte`, `$lte`, `$ne`, `$in`, `$or` e `$regex`; intervalo de datas na participação eleitoral |
| RF04 — Ordenação e paginação | `sort()`, `skip()` e `limit()` nas listagens |
| RF05 — Consultas relacionadas | `$lookup` entre candidatos e resultados eleitorais, e de municípios com eleitorado, candidatos, resultados e participação |
| RF06 — Consultas estatísticas | Agregações com `$group`, `$sum`, `$avg`, `$max` e contagens |
| RF07 — Relatórios | Rankings, perfis, comparativos e relatório eleitoral e demográfico |
| RT01 | Python, FastAPI, MongoDB e PyMongo |
| RT02 | Cinco coleções com pelo menos oito atributos por documento |
| RT03 | Relacionamentos 1:1 e 1:N, justificados na modelagem |
| RT04 | Schemas Pydantic e códigos HTTP apropriados |
| RT05 | Índices criados em `scripts/criar_indices.py` |
| RT06 | Logging, validação de identificadores e tratamento de exceções |
| RT07 | Este README e documentação interativa no Swagger |

## Divisão do trabalho

| Integrante | Responsabilidades |
|---|---|
| Ithawana | Fonte de dados, modelagem, estrutura do projeto, conexão com o MongoDB, transformação e importação dos dados, schemas, municípios, eleitorado, análises demográficas e índices |
| Mary | Candidatos e resultados eleitorais: CRUD, filtros, ordenação, paginação, agregações, rankings e `$lookup` entre candidatos e resultados |
| Moacir | Participação eleitoral: CRUD, filtros, consultas de comparecimento e abstenção, cruzamento IBGE x TSE e relatórios |
