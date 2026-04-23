"""Módulo de extração de atributos via LLM (OpenRouter)."""

from __future__ import annotations

import json
import os
import re
import time
import httpx

from pathlib import Path
from dotenv import load_dotenv

from pipeline.exceptions import (
    ErroConfiguracaoLLM,
    ErroLimiteLLM,
    ErroRespostaLLM,
)
from pipeline.gpkg_writer import para_chave_gpkg
from pipeline.models import AtributosEspecie, BlocoEspecie, ContextoExecucao

load_dotenv(".env")

_OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
_PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "extraction_prompt.txt"
_SCHEMA_PATH = (
    Path(__file__).parent.parent.parent / "docs" / "knowledge" / "schema" / "especie-arborea.json"
)
_MAX_RETRIES = 3
_BACKOFF_SEGUNDOS = 2

_CAMPOS_LLM = [
    "identificacao_id_do_registro",
    "identificacao_especie_cientifico",
    "identificacao_nome_popular",
    "identificacao_familia_botanica",
    "localizacao_latitude",
    "localizacao_longitude",
    "dimensoes_altura_minima_comum_m",
    "dimensoes_altura_maxima_comum_m",
    "dimensoes_altura_maxima_potencial_m",
    "dimensoes_dap_minimo_diametro_cm",
    "dimensoes_dap_maximo_diametro_cm",
    "dimensoes_dap_maximo_potencial_cm",
    "morfologia_tipo_de_folhagem",
    "morfologia_formato_da_copa",
    "morfologia_densidade_da_copa",
    "fenologia_cor_da_flor",
    "fenologia_tamanho_da_flor",
    "fenologia_periodo_floracao_sul",
    "fenologia_periodo_floracao_sudeste",
    "fenologia_periodo_floracao_centro_oeste",
    "fenologia_periodo_floracao_norte",
    "fenologia_periodo_floracao_nordeste",
    "fruto_tipo_de_fruto",
    "fruto_forma_do_fruto",
    "fruto_comprimento_do_fruto_mm",
    "fruto_largura_do_fruto_mm",
    "infraestrutura_largura_minima_de_calcada_m",
    "infraestrutura_tipo_de_raiz",
    "infraestrutura_distancia_minima_de_tubulacao_m",
    "infraestrutura_altura_da_primeira_bifurcacao_m",
    "infraestrutura_conflito_com_fiacao_aerea",
    "manejo_urbano_ritmo_de_crescimento",
    "manejo_urbano_tolerancia_a_poda",
    "manejo_urbano_resistencia_a_quebra_vento",
    "manejo_urbano_residuos_frutos_sujeira",
    "manejo_urbano_residuos_folhas_sujeira",
    "manejo_urbano_longevidade_media",
    "seguranca_presenca_de_espinhos_aculeos",
    "seguranca_alergenicidade_toxicidade",
    "seguranca_estabilidade_da_copa",
    "ecologia_local_bioma_de_ocorrencia",
    "ecologia_local_exigencia_luminosa",
    "ecologia_local_atracao_de_fauna",
    "estetica_cor_da_folhagem",
    "estetica_valor_ornamental",
]


def extrair_atributos(
    bloco: BlocoEspecie, contexto: ContextoExecucao
) -> tuple[AtributosEspecie, dict]:
    """
    Envia o conteúdo normalizado do bloco para a LLM e retorna (AtributosEspecie, payload_requisicao).
    - HTTP 429 → ErroLimiteLLM (catastrófico, não há retry)
    - HTTP 401 → ErroConfiguracaoLLM (catastrófico)
    - Timeout / 5xx → retry até 3x com backoff exponencial
    - JSON inválido → retorna atributos nulos (erro isolado)
    """
    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    model_id = os.environ.get("LLM_MODEL_ID", "")
    system_prompt, user_template = _carregar_prompts()
    schema_dict = _carregar_schema()

    user_prompt = user_template.format(
        texto_especie=bloco.conteudo_normalizado,
    )

    payload = {
        "model": model_id,
        "temperature": 0,
        "max_tokens": 4096,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "especie_arborea",
                "strict": True,
                "schema": schema_dict,
            },
        },
    }

    # Chave canônica no formato do GPKG
    source = para_chave_gpkg(bloco.nome_popular, bloco.nome_cientifico)

    for tentativa in range(1, _MAX_RETRIES + 1):
        try:
            response = httpx.post(
                _OPENROUTER_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=45.0,
            )
        except (httpx.TimeoutException, httpx.RequestError):
            if tentativa < _MAX_RETRIES:
                time.sleep(_BACKOFF_SEGUNDOS * tentativa)
                continue
            return _atributos_vazios(bloco, source), payload

        # Erros catastróficos — não há retry
        if response.status_code == 429:
            raise ErroLimiteLLM(
                "ERRO CATASTRÓFICO: Limite de requisições da API atingido (HTTP 429). "
                "Aguarde antes de reexecutar."
            )
        if response.status_code == 401:
            raise ErroConfiguracaoLLM(
                "API key inválida ou ausente (HTTP 401). "
                "Verifique a variável de ambiente OPENROUTER_API_KEY."
            )

        # Erros recuperáveis (5xx)
        if response.status_code >= 500:
            if tentativa < _MAX_RETRIES:
                time.sleep(_BACKOFF_SEGUNDOS * tentativa)
                continue
            return _atributos_vazios(bloco, source), payload

        # Sucesso — parsear resposta
        try:
            res_json = response.json()
            conteudo = res_json["choices"][0]["message"]["content"]

            # Limpa markdown blocks se necessário
            conteudo = re.sub(r"```json\s*|\s*```", "", conteudo).strip()

            atributos = AtributosEspecie.model_validate_json(conteudo)
            atributos.species_database_source = source
            return atributos, payload
        except (KeyError, json.JSONDecodeError, Exception):
            return _atributos_vazios(bloco, source), payload

    return _atributos_vazios(bloco, source), payload


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------


def _carregar_prompts() -> tuple[str, str]:
    """Carrega system prompt e user template do arquivo externo."""
    if _PROMPT_PATH.exists():
        conteudo = _PROMPT_PATH.read_text(encoding="utf-8")
        partes = conteudo.split("---USER---", 1)
        if len(partes) == 2:
            return partes[0].strip(), partes[1].strip()

    # Fallback inline (caso o arquivo não exista ainda)
    system = (
        "Você é um especialista em botânica. Analise o texto técnico de uma espécie "
        "arbórea e extraia as informações solicitadas seguindo o JSON Schema fornecido. "
        "Responda APENAS com o objeto JSON, sem explicações adicionais."
    )
    user = (
        "Extraia os atributos botânicos do texto abaixo:\n\n"
        "TEXTO DA ESPÉCIE:\n---\n{texto_especie}\n---"
    )
    return system, user


def _carregar_schema() -> dict:
    """Carrega o JSON Schema oficial do arquivo."""
    if not _SCHEMA_PATH.exists():
        raise ErroConfiguracaoLLM(f"Arquivo de schema não encontrado em: {_SCHEMA_PATH}")
    try:
        return json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ErroConfiguracaoLLM(f"Erro ao carregar JSON Schema: {exc}") from exc


def _atributos_vazios(bloco: BlocoEspecie, source: str) -> AtributosEspecie:
    """Retorna AtributosEspecie com o mínimo necessário para não quebrar o pipeline."""
    from pipeline.models import Identificacao

    # O modelo exige identificação básica
    ident = Identificacao(especie_cientifica=bloco.nome_cientifico, nome_popular=bloco.nome_popular)
    return AtributosEspecie(identificacao=ident, species_database_source=source)
