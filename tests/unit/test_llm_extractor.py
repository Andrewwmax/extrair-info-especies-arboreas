"""Testes unitários — ISSUE-005: Extração de atributos via LLM."""
from __future__ import annotations

import json

import pytest

from pipeline.exceptions import ErroConfiguracaoLLM, ErroLimiteLLM
from pipeline.llm_extractor import extrair_atributos
from pipeline.models import AtributosEspecie


class TestExtrairAtributos:
    def test_species_database_source_preenchido_sem_llm(self, bloco_luehea, contexto_dry_run, httpx_mock):
        """species_database_source deve ser preenchido pelo sistema, independente da LLM."""
        httpx_mock.add_response(
            json={
                "choices": [{
                    "message": {
                        "content": json.dumps({
                            "identificacao": {
                                "id": None,
                                "especie_cientifica": "Luehea divaricata",
                                "nome_popular": "Açoita-Cavalo",
                            },
                            "dimensoes": {
                                "altura_minima_comum_m": 3.5,
                                "altura_maxima_comum_m": 15.0,
                            },
                            "morfologia": {
                                "tipo_folhagem": "Caducifolia",
                                "formato_copa": "Larga",
                            },
                        })
                    }
                }]
            }
        )
        resultado, _ = extrair_atributos(bloco_luehea, contexto_dry_run)
        assert resultado.species_database_source == "acoita_cavalo_luehea_divaricata"

    def test_retorna_atributos_nulos_quando_llm_retorna_json_invalido(
        self, bloco_luehea, contexto_dry_run, httpx_mock
    ):
        """Resposta não-JSON da LLM deve retornar AtributosEspecie com campos nulos."""
        httpx_mock.add_response(text="Isso não é um JSON válido.")
        resultado, _ = extrair_atributos(bloco_luehea, contexto_dry_run)
        # Verifica que identificacao básica está presente (do bloco)
        assert resultado.identificacao.especie_cientifica == "Luehea divaricata"
        assert resultado.identificacao.nome_popular == "Açoita-Cavalo"
        # Campos derivados da LLM devem ser None
        assert resultado.dimensoes is None
        assert resultado.species_database_source == "acoita_cavalo_luehea_divaricata"

    def test_erro_catastrofico_429(self, bloco_luehea, contexto_dry_run, httpx_mock):
        """HTTP 429 deve levantar ErroLimiteLLM — nunca retornar atributos nulos."""
        httpx_mock.add_response(status_code=429)
        with pytest.raises(ErroLimiteLLM):
            extrair_atributos(bloco_luehea, contexto_dry_run)

    def test_erro_401_levanta_erro_configuracao(self, bloco_luehea, contexto_dry_run, httpx_mock):
        """HTTP 401 deve levantar ErroConfiguracaoLLM."""
        httpx_mock.add_response(status_code=401)
        with pytest.raises(ErroConfiguracaoLLM):
            extrair_atributos(bloco_luehea, contexto_dry_run)

    def test_campos_extras_na_resposta_sao_ignorados(
        self, bloco_luehea, contexto_dry_run, httpx_mock
    ):
        """Campos extras retornados pela LLM devem ser ignorados silenciosamente."""
        httpx_mock.add_response(
            json={
                "choices": [{
                    "message": {
                        "content": json.dumps({
                            "identificacao": {
                                "id": None,
                                "especie_cientifica": "Luehea divaricata",
                                "nome_popular": "Açoita-Cavalo",
                            },
                            "dimensoes": {
                                "altura_minima_comum_m": 15.0,
                            },
                            "campo_que_nao_existe": "valor_inesperado",
                        })
                    }
                }]
            }
        )
        resultado, _ = extrair_atributos(bloco_luehea, contexto_dry_run)
        assert not hasattr(resultado, "campo_que_nao_existe")
        assert resultado.dimensoes is not None
        assert resultado.dimensoes.altura_minima_comum_m == 15.0
