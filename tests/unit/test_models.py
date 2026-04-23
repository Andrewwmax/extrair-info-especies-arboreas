"""Testes unitários — ISSUE-002: Modelos Pydantic de domínio."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from pipeline.models import (
    AtributosEspecie,
    BlocoEspecie,
    ContextoExecucao,
    Identificacao,
    PaginaBruta,
    ResultadoExecucao,
    StatusExecucao,
    TextoBruto,
)


class TestAtributosEspecie:
    def test_todos_campos_opcionais_aceitam_none(self):
        """AtributosEspecie deve ser criável com identificacao mínima e demais campos None."""
        atributos = AtributosEspecie(
            identificacao=Identificacao(
                id=None,
                especie_cientifica="Especie teste",
                nome_popular="Nome teste",
            ),
            species_database_source="especie_teste_nome_teste"
        )
        # Campos obrigatórios do schema JSON estão preenchidos
        assert atributos.identificacao.especie_cientifica == "Especie teste"
        assert atributos.identificacao.nome_popular == "Nome teste"
        # Campos opcionais devem ser None
        assert atributos.localizacao is None
        assert atributos.dimensoes is None

    def test_campos_extras_ignorados(self):
        """Campos extras vindos da LLM devem ser ignorados silenciosamente."""
        atributos = AtributosEspecie.model_validate({
            "identificacao": {
                "id": None,
                "especie_cientifica": "Especie teste",
                "nome_popular": "Nome teste",
            },
            "campo_inexistente": "valor",
            "species_database_source": "especie_teste",
        })
        assert atributos.identificacao.especie_cientifica == "Especie teste"
        assert not hasattr(atributos, "campo_inexistente")

    def test_species_database_source_preenchido(self, atributos_luehea):
        assert atributos_luehea.species_database_source == "acoita_cavalo_luehea_divaricata"


class TestStatusExecucao:
    def test_e_string_enum(self):
        assert StatusExecucao.SUCESSO == "SUCESSO"
        assert StatusExecucao.ERRO_LLM == "ERRO_LLM"
        assert StatusExecucao.ESPECIE_NAO_ENCONTRADA_NO_GPKG == "ESPECIE_NAO_ENCONTRADA_NO_GPKG"
        assert StatusExecucao.ERRO_PARSING == "ERRO_PARSING"

    def test_todos_os_valores_existem(self):
        valores = {s.value for s in StatusExecucao}
        assert valores == {"SUCESSO", "ESPECIE_NAO_ENCONTRADA_NO_GPKG", "ERRO_LLM", "ERRO_PARSING"}


class TestContextoExecucao:
    def test_e_imutavel(self, contexto_dry_run):
        """ContextoExecucao deve ser imutável (frozen=True)."""
        with pytest.raises(Exception):  # ValidationError do Pydantic
            contexto_dry_run.dry_run = False

    def test_dry_run_padrao_false(self, tmp_path):
        ctx = ContextoExecucao(
            pdf_path=tmp_path / "a.pdf",
            gpkg_path=tmp_path / "b.gpkg",
            output_dir=tmp_path,
            log_dir=tmp_path,
            run_id="abc",
        )
        assert ctx.dry_run is False
        assert ctx.verbose is False


class TestBlocoEspecie:
    def test_criacao_basica(self, bloco_luehea):
        assert bloco_luehea.nome_cientifico == "Luehea divaricata"
        assert bloco_luehea.nome_popular == "Açoita-Cavalo"
        assert bloco_luehea.indice_na_lista == 0


class TestResultadoExecucao:
    def test_criacao_sucesso(self):
        resultado = ResultadoExecucao(
            run_id="test",
            nome_cientifico="Luehea divaricata",
            nome_popular="Açoita-Cavalo",
            indice=1,
            total=10,
            status=StatusExecucao.SUCESSO,
            campos_preenchidos=9,
            total_campos=10,
            campos_nulos=["identificacao_familia_botanica"],
            timestamp=datetime.now(),
        )
        assert resultado.status == StatusExecucao.SUCESSO
        assert resultado.detalhes is None
