"""Testes unitários — ISSUE-008: Orquestrador CLI."""
from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from pipeline.__main__ import app

runner = CliRunner()


class TestValidacaoBootRunCLI:
    def test_pdf_inexistente_encerra_com_codigo_2(self, tmp_path):
        """--pdf inexistente deve encerrar com código 2 e mensagem de erro."""
        gpkg = tmp_path / "vol.gpkg"
        gpkg.touch()
        result = runner.invoke(app, [
            "run",
            "--pdf", str(tmp_path / "nao_existe.pdf"),
            "--gpkg", str(gpkg),
        ], env={"OPENROUTER_API_KEY": "test-key"})
        assert result.exit_code == 2
        assert "não encontrado" in result.output.lower() or "não encontrado" in (result.stderr or "")

    def test_gpkg_inexistente_encerra_com_codigo_2(self, tmp_path):
        """--gpkg inexistente deve encerrar com código 2."""
        pdf = tmp_path / "livro.pdf"
        pdf.touch()
        result = runner.invoke(app, [
            "run",
            "--pdf", str(pdf),
            "--gpkg", str(tmp_path / "nao_existe.gpkg"),
        ], env={"OPENROUTER_API_KEY": "test-key"})
        assert result.exit_code == 2

    def test_sem_api_key_encerra_com_codigo_2(self, tmp_path):
        """Sem OPENROUTER_API_KEY deve encerrar com código 2 e mensagem explicativa."""
        pdf = tmp_path / "livro.pdf"
        pdf.touch()
        gpkg = tmp_path / "vol.gpkg"
        gpkg.touch()
        result = runner.invoke(app, [
            "run",
            "--pdf", str(pdf),
            "--gpkg", str(gpkg),
        ], env={"OPENROUTER_API_KEY": ""})
        assert result.exit_code == 2
        assert "OPENROUTER_API_KEY" in result.output

    def test_help_run_exibe_todos_os_argumentos(self):
        """run --help deve exibir todos os argumentos esperados."""
        result = runner.invoke(app, ["run", "--help"])
        assert result.exit_code == 0
        assert "--pdf" in result.output
        assert "--gpkg" in result.output
        assert "--dry-run" in result.output
        assert "--output-dir" in result.output
        assert "--log-dir" in result.output
        assert "--verbose" in result.output
        assert "--debug" in result.output


class TestSubcomandoSegment:
    def test_pdf_inexistente_encerra_com_codigo_2(self, tmp_path):
        """segment com --pdf inexistente deve encerrar com código 2."""
        result = runner.invoke(app, [
            "segment",
            "--pdf", str(tmp_path / "nao_existe.pdf"),
        ])
        assert result.exit_code == 2
        assert "não encontrado" in result.output.lower()

    def test_help_segment_exibe_argumentos(self):
        """segment --help deve exibir --pdf, --output e --debug."""
        result = runner.invoke(app, ["segment", "--help"])
        assert result.exit_code == 0
        assert "--pdf" in result.output
        assert "--output" in result.output
        assert "--debug" in result.output
        assert "--verbose" in result.output

    def test_help_raiz_lista_subcomandos(self):
        """--help raiz deve listar os subcomandos 'run' e 'segment'."""
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "run" in result.output
        assert "segment" in result.output
