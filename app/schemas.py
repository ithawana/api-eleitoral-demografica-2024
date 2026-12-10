from datetime import date
from pydantic import BaseModel, ConfigDict, Field, model_validator


class MunicipioCreate(BaseModel):
    codigo_ibge: str = Field(pattern=r"^\d{7}$")
    codigo_tse: str = Field(pattern=r"^\d{5}$")
    nome: str = Field(min_length=1)
    uf: str = Field(min_length=2, max_length=2)
    regiao: str = Field(min_length=1)
    populacao_2022: int = Field(ge=0)
    populacao_estimada_2024: int = Field(ge=0)
    densidade_demografica_2022: float = Field(ge=0)


class MunicipioRead(MunicipioCreate):
    id: str = Field(alias="_id")

class CandidatoCreate(BaseModel):
    sq_candidato: str = Field(pattern=r"^\d+$")
    municipio: str = Field(min_length=1)
    nome: str = Field(min_length=1)
    nome_urna: str = Field(min_length=1)
    numero: str = Field(pattern=r"^\d+$")
    cargo: str = Field(min_length=1)
    partido: str = Field(min_length=1)
    genero: str = Field(min_length=1)
    escolaridade: str = Field(min_length=1)
    raca: str = Field(min_length=1)


class CandidatoRead(CandidatoCreate):
    id: str = Field(alias="_id")
    codigo_ibge: str
    situacao: str | None = None
    data_eleicao: date | None = None
    municipio: str | None = None


class CandidatoUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: str | None = Field(default=None, min_length=1)
    nome_urna: str | None = Field(default=None, min_length=1)
    numero: str | None = Field(default=None, pattern=r"^\d+$")
    cargo: str | None = Field(default=None, min_length=1)
    partido: str | None = Field(default=None, min_length=1)
    genero: str | None = Field(default=None, min_length=1)
    escolaridade: str | None = Field(default=None, min_length=1)
    raca: str | None = Field(default=None, min_length=1)
    situacao: str | None = Field(default=None, min_length=1)
    data_eleicao: date | None = None


class EleitoradoCreate(BaseModel):
    codigo_ibge: str = Field(pattern=r"^\d{7}$")
    ano: int
    total_eleitores: int = Field(ge=0)
    eleitores_feminino: int = Field(ge=0)
    eleitores_masculino: int = Field(ge=0)
    eleitores_16_17: int = Field(ge=0)
    eleitores_18_24: int = Field(ge=0)
    eleitores_60_mais: int = Field(ge=0)


class EleitoradoRead(EleitoradoCreate):
    id: str = Field(alias="_id")

class ResultadoEleitoralCreate(BaseModel):
    sq_candidato: str = Field(pattern=r"^\d+$")
    codigo_ibge: str = Field(pattern=r"^\d{7}$")
    ano: int
    turno: int = Field(ge=1, le=2)
    zona_eleitoral: int = Field(gt=0)
    cargo: str = Field(min_length=1)
    votos_nominais: int = Field(ge=0)
    votos_nominais_validos: int = Field(ge=0)
    data_eleicao: date


class ResultadoEleitoralRead(ResultadoEleitoralCreate):
    id: str = Field(alias="_id")
    municipio: str | None = None


class ParticipacaoEleitoralCreate(BaseModel):
    codigo_ibge: str = Field(pattern=r"^\d{7}$")
    codigo_tse: str = Field(pattern=r"^\d{5}$")
    ano: int
    turno: int = Field(ge=1, le=2)
    data_eleicao: date
    eleitores_aptos: int = Field(ge=0)
    comparecimento: int = Field(ge=0)
    abstencao: int = Field(ge=0)

    @model_validator(mode="after")
    def validar_participacao(self):
        if self.comparecimento + self.abstencao != self.eleitores_aptos:
            raise ValueError(
                "A soma do comparecimento e da abstenção "
                "deve ser igual ao número de eleitores aptos."
            )

        return self


class ParticipacaoEleitoralRead(ParticipacaoEleitoralCreate):
    id: str = Field(alias="_id")