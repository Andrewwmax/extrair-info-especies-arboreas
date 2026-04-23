"""Testes unitários — ISSUE-007: Reporter (logging e relatório)."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest

from pipeline.models import ResultadoExecucao, StatusExecucao
from pipeline.reporter import Reporter


@pytest.fixture
def reporter(contexto_dry_run, tmp_path):
    ctx = contexto_dry_run.model_copy(update={"log_dir": tmp_path})
    return Reporter(ctx, total_especies=3)


class TestReporter:
    def test_inicializa_sem_erro(self, contexto_dry_run, tmp_path):
        ctx = contexto_dry_run.model_copy(update={"log_dir": tmp_path})
        r = Reporter(ctx, total_especies=5)
        assert r is not None

    def test_registrar_grava_linha_jsonl(self, reporter, tmp_path):
        """Após registrar um resultado, o arquivo JSONL deve conter ao menos 1 linha de dados."""
        resultado = ResultadoExecucao(
            run_id="20260414-test01",
            nome_cientifico="Luehea divaricata",
            nome_popular="Açoita-Cavalo",
            indice=1,
            total=3,
            status=StatusExecucao.SUCESSO,
            campos_preenchidos=9,
            total_campos=10,
            campos_nulos=["identificacao_familia_botanica"],
            timestamp=datetime.now(),
        )
        reporter.registrar(resultado)
        log_path = reporter.salvar_log()

        assert log_path.exists()
        linhas = log_path.read_text().strip().splitlines()
        # Primeira linha = metadata, segunda = resultado
        assert len(linhas) >= 2
        dado = json.loads(linhas[1])
        assert dado["nome_cientifico"] == "Luehea divaricata"
        assert dado["status"] == "SUCESSO"

    def test_cada_linha_e_json_valido(self, reporter):
        """Cada linha do JSONL deve ser um JSON válido e independente."""
        for i in range(3):
            resultado = ResultadoExecucao(
                run_id="20260414-test01",
                nome_cientifico=f"Especie {i}",
                nome_popular=f"Nome {i}",
                indice=i + 1,
                total=3,
                status=StatusExecucao.SUCESSO,
                campos_preenchidos=5,
                total_campos=10,
                campos_nulos=[],
                timestamp=datetime.now(),
            )
            reporter.registrar(resultado)

        log_path = reporter.salvar_log()
        for linha in log_path.read_text().strip().splitlines():
            json.loads(linha)  # não deve levantar exceção

    def test_metadata_na_primeira_linha(self, reporter):
        """Primeira linha do JSONL deve ser o registro de metadata da execução."""
        log_path = reporter.salvar_log()
        primeira_linha = json.loads(log_path.read_text().strip().splitlines()[0])
        assert primeira_linha["tipo"] == "METADATA"
        assert "run_id" in primeira_linha

    def test_dry_run_sufixo_no_nome_do_arquivo(self, contexto_dry_run, tmp_path):
        """Em modo dry_run, arquivo de log deve ter sufixo '_dry_run'."""
        ctx = contexto_dry_run.model_copy(update={"log_dir": tmp_path, "dry_run": True})
        r = Reporter(ctx, total_especies=1)
        log_path = r.salvar_log()
        assert "_dry_run" in log_path.name
