"""Modelos de domínio do pipeline de extração de espécies arbóreas."""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, field_validator


# ---------------------------------------------------------------------------
# Entidades de extração de PDF
# ---------------------------------------------------------------------------

class PaginaBruta(BaseModel):
    numero_pagina: int
    numero_pagina_livro: int | None
    conteudo: str


class TextoBruto(BaseModel):
    paginas: list[PaginaBruta]
    total_paginas: int
    pdf_path: Path


# ---------------------------------------------------------------------------
# Entidades de segmentação
# ---------------------------------------------------------------------------

class BlocoEspecie(BaseModel):
    nome_cientifico: str
    nome_popular: str
    pagina_inicio: int | None
    pagina_fim: int | None
    conteudo_bruto: str
    conteudo_normalizado: str
    indice_na_lista: int


# ---------------------------------------------------------------------------
# Sub-modelos do Schema de Espécie Arbórea
# ---------------------------------------------------------------------------

class Identificacao(BaseModel):
    id: int | None = None
    especie_cientifica: str
    nome_popular: str
    familia_botanica: str | None = None


class Localizacao(BaseModel):
    latitude: float | None = None
    longitude: float | None = None


class Dimensoes(BaseModel):
    altura_minima_comum_m: float | None = None
    altura_maxima_comum_m: float | None = None
    altura_maxima_potencial_m: float | None = None
    dap_minimo_cm: float | None = None
    dap_maximo_cm: float | None = None
    dap_maximo_potencial_cm: float | None = None


class Morfologia(BaseModel):
    tipo_folhagem: str | None = None
    formato_copa: str | None = None
    densidade_copa: str | None = None


class FloracaoRegioes(BaseModel):
    sul: str | None = None
    sudeste: str | None = None
    centro_oeste: str | None = None
    nordeste: str | None = None
    norte: str | None = None


class Fenologia(BaseModel):
    cor_flor: str | None = None
    tamanho_flor: str | None = None
    floracao: FloracaoRegioes | None = None


class Fruto(BaseModel):
    tipo_fruto: str | None = None
    forma_fruto: str | None = None
    comprimento_mm: str | None = None
    largura_mm: str | None = None


class Infraestrutura(BaseModel):
    largura_minima_calcada_m: float | None = None
    tipo_raiz: str | None = None
    distancia_minima_tubulacao_m: float | None = None
    altura_primeira_bifurcacao_m: float | str | None = None
    conflito_fiacao_aerea: str | None = None


class ManejoUrbano(BaseModel):
    ritmo_crescimento: str | None = None
    tolerancia_poda: int | None = None
    resistencia_quebra: str | None = None
    residuos_frutos_sujeira: str | None = None
    residuos_folhas_sujeira: str | None = None
    longevidade_media: float | None = None


class Seguranca(BaseModel):
    possui_espinhos: bool | None = None
    alergenicidade_toxicidade: str | None = None
    estabilidade_copa: str | None = None


class EcologiaLocal(BaseModel):
    biomas_ocorrencia: list[str] | None = None
    exigencia_luminosa: str | None = None
    atracao_fauna: list[str] | None = None


class Estetica(BaseModel):
    cor_folhagem: str | None = None
    valor_ornamental: str | None = None


class MetadadosIA(BaseModel):
    fonte_dados: str | None = None
    confianca_geral: float | None = None
    observacoes: str | None = None


# ---------------------------------------------------------------------------
# Entidades de atributos extraídos
# ---------------------------------------------------------------------------

class AtributosEspecie(BaseModel):
    model_config = ConfigDict(extra="ignore")

    identificacao: Identificacao
    localizacao: Localizacao | None = None
    dimensoes: Dimensoes | None = None
    morfologia: Morfologia | None = None
    fenologia: Fenologia | None = None
    fruto: Fruto | None = None
    infraestrutura: Infraestrutura | None = None
    manejo_urbano: ManejoUrbano | None = None
    seguranca: Seguranca | None = None
    ecologia_local: EcologiaLocal | None = None
    estetica: Estetica | None = None
    metadados_ia: MetadadosIA | None = None

    # Campo de controle interno (não vem da LLM)
    species_database_source: str = ""

    def flatten(self) -> dict[str, any]:
        """
        Converte a estrutura aninhada em um dicionário plano compatível
        com as colunas do GeoPackage.
        """
        out = {}
        
        # Identificação
        if self.identificacao:
            out["identificacao_id_do_registro"] = self.identificacao.id
            out["identificacao_especie_cientifico"] = self.identificacao.especie_cientifica
            out["identificacao_nome_popular"] = self.identificacao.nome_popular
            out["identificacao_familia_botanica"] = self.identificacao.familia_botanica

        # Localização
        if self.localizacao:
            out["localizacao_latitude"] = self.localizacao.latitude
            out["localizacao_longitude"] = self.localizacao.longitude

        # Dimensões
        if self.dimensoes:
            out["dimensoes_altura_minima_comum_m"] = self.dimensoes.altura_minima_comum_m
            out["dimensoes_altura_maxima_comum_m"] = self.dimensoes.altura_maxima_comum_m
            out["dimensoes_altura_maxima_potencial_m"] = self.dimensoes.altura_maxima_potencial_m
            out["dimensoes_dap_minimo_diametro_cm"] = self.dimensoes.dap_minimo_cm
            out["dimensoes_dap_maximo_diametro_cm"] = self.dimensoes.dap_maximo_cm
            out["dimensoes_dap_maximo_potencial_cm"] = self.dimensoes.dap_maximo_potencial_cm

        # Morfologia
        if self.morfologia:
            out["morfologia_tipo_de_folhagem"] = self.morfologia.tipo_folhagem
            out["morfologia_formato_da_copa"] = self.morfologia.formato_copa
            out["morfologia_densidade_da_copa"] = self.morfologia.densidade_copa

        # Fenologia
        if self.fenologia:
            out["fenologia_cor_da_flor"] = self.fenologia.cor_flor
            out["fenologia_tamanho_da_flor"] = self.fenologia.tamanho_flor
            if self.fenologia.floracao:
                out["fenologia_periodo_floracao_sul"] = self.fenologia.floracao.sul
                out["fenologia_periodo_floracao_sudeste"] = self.fenologia.floracao.sudeste
                out["fenologia_periodo_floracao_centro_oeste"] = self.fenologia.floracao.centro_oeste
                out["fenologia_periodo_floracao_norte"] = self.fenologia.floracao.norte
                out["fenologia_periodo_floracao_nordeste"] = self.fenologia.floracao.nordeste

        # Fruto
        if self.fruto:
            out["fruto_tipo_de_fruto"] = self.fruto.tipo_fruto
            out["fruto_forma_do_fruto"] = self.fruto.forma_fruto
            out["fruto_comprimento_do_fruto_mm"] = self.fruto.comprimento_mm
            out["fruto_largura_do_fruto_mm"] = self.fruto.largura_mm

        # Infraestrutura
        if self.infraestrutura:
            out["infraestrutura_largura_minima_de_calcada_m"] = self.infraestrutura.largura_minima_calcada_m
            out["infraestrutura_tipo_de_raiz"] = self.infraestrutura.tipo_raiz
            out["infraestrutura_distancia_minima_de_tubulacao_m"] = self.infraestrutura.distancia_minima_tubulacao_m
            out["infraestrutura_altura_da_primeira_bifurcacao_m"] = self.infraestrutura.altura_primeira_bifurcacao_m
            out["infraestrutura_conflito_com_fiacao_aerea"] = self.infraestrutura.conflito_fiacao_aerea

        # Manejo Urbano
        if self.manejo_urbano:
            out["manejo_urbano_ritmo_de_crescimento"] = self.manejo_urbano.ritmo_crescimento
            out["manejo_urbano_tolerancia_a_poda"] = self.manejo_urbano.tolerancia_poda
            out["manejo_urbano_resistencia_a_quebra_vento"] = self.manejo_urbano.resistencia_quebra
            out["manejo_urbano_residuos_frutos_sujeira"] = self.manejo_urbano.residuos_frutos_sujeira
            out["manejo_urbano_residuos_folhas_sujeira"] = self.manejo_urbano.residuos_folhas_sujeira
            out["manejo_urbano_longevidade_media"] = self.manejo_urbano.longevidade_media

        # Segurança
        if self.seguranca:
            out["seguranca_presenca_de_espinhos_aculeos"] = self.seguranca.possui_espinhos
            out["seguranca_alergenicidade_toxicidade"] = self.seguranca.alergenicidade_toxicidade
            out["seguranca_estabilidade_da_copa"] = self.seguranca.estabilidade_copa

        # Ecologia Local
        if self.ecologia_local:
            # Listas são convertidas para string separada por vírgula para o GPKG
            biomas = self.ecologia_local.biomas_ocorrencia
            out["ecologia_local_bioma_de_ocorrencia"] = ", ".join(biomas) if biomas else None
            out["ecologia_local_exigencia_luminosa"] = self.ecologia_local.exigencia_luminosa
            fauna = self.ecologia_local.atracao_fauna
            out["ecologia_local_atracao_de_fauna"] = ", ".join(fauna) if fauna else None

        # Estética
        if self.estetica:
            out["estetica_cor_da_folhagem"] = self.estetica.cor_folhagem
            out["estetica_valor_ornamental"] = self.estetica.valor_ornamental

        # Metadados / Chave original
        out["species_database_source"] = self.species_database_source

        return out

    @field_validator("species_database_source")
    @classmethod
    def source_nao_vazio(cls, v: str) -> str:
        return v


# ---------------------------------------------------------------------------
# Status e resultado da execução
# ---------------------------------------------------------------------------

class StatusExecucao(StrEnum):
    SUCESSO = "SUCESSO"
    ESPECIE_NAO_ENCONTRADA_NO_GPKG = "ESPECIE_NAO_ENCONTRADA_NO_GPKG"
    ERRO_LLM = "ERRO_LLM"
    ERRO_PARSING = "ERRO_PARSING"


class ResultadoExecucao(BaseModel):
    run_id: str
    nome_cientifico: str
    nome_popular: str
    indice: int
    total: int
    status: StatusExecucao
    campos_preenchidos: int
    total_campos: int
    campos_nulos: list[str]
    extraido: AtributosEspecie | None = None
    requisicao: dict | None = None
    timestamp: datetime
    detalhes: str | None = None


# ---------------------------------------------------------------------------
# Contexto imutável de execução
# ---------------------------------------------------------------------------

class ContextoExecucao(BaseModel):
    model_config = ConfigDict(frozen=True)

    pdf_path: Path
    gpkg_path: Path
    output_dir: Path
    log_dir: Path
    dry_run: bool = False
    verbose: bool = False
    run_id: str
