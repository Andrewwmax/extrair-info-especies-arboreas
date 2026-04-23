"""Módulo de logging e relatório de execução."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

from pipeline.models import ContextoExecucao, ResultadoExecucao, StatusExecucao

_ICONES = {
    StatusExecucao.SUCESSO: "✅",
    StatusExecucao.ESPECIE_NAO_ENCONTRADA_NO_GPKG: "⚠️ ",
    StatusExecucao.ERRO_LLM: "❌",
    StatusExecucao.ERRO_PARSING: "❌",
}


class Reporter:
    def __init__(self, contexto: ContextoExecucao, total_especies: int) -> None:
        self._ctx = contexto
        self._total = total_especies
        self._resultados: list[ResultadoExecucao] = []
        self._inicio = datetime.now()

        # Prepara o arquivo de log
        log_dir = Path(contexto.log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        sufixo = "_dry_run" if contexto.dry_run else ""
        nome_arquivo = f"run_{contexto.run_id}{sufixo}.jsonl"
        self._log_path = log_dir / nome_arquivo

        # Escreve a linha de metadata imediatamente
        self._log_path.write_text("")  # cria/limpa o arquivo
        self._gravar_linha({
            "tipo": "METADATA",
            "run_id": contexto.run_id,
            "inicio": self._inicio.isoformat(),
            "pdf_path": str(contexto.pdf_path),
            "gpkg_path": str(contexto.gpkg_path),
            "dry_run": contexto.dry_run,
            "modelo_llm": __import__("os").environ.get("LLM_MODEL_ID", ""),
        })

    def registrar(self, resultado: ResultadoExecucao) -> None:
        """Registra um resultado: grava no JSONL e exibe no terminal."""
        self._resultados.append(resultado)
        self._gravar_linha(resultado.model_dump(mode="json"))
        self._exibir_progresso(resultado)

    def gerar_resumo(self) -> None:
        """Exibe o bloco de resumo final no terminal."""
        total = self._total
        sucessos = sum(1 for r in self._resultados if r.status == StatusExecucao.SUCESSO)
        nao_encontrados = sum(
            1 for r in self._resultados
            if r.status == StatusExecucao.ESPECIE_NAO_ENCONTRADA_NO_GPKG
        )
        erros_llm = sum(1 for r in self._resultados if r.status == StatusExecucao.ERRO_LLM)
        erros_parsing = sum(1 for r in self._resultados if r.status == StatusExecucao.ERRO_PARSING)

        print("\n" + "━" * 50)
        print("RESUMO FINAL")
        print("━" * 50)
        print(f"Total de espécies:           {total}")
        print(f"  ✅ Sucesso:                 {sucessos}")
        print(f"  ⚠️  Não encontradas no GPKG: {nao_encontrados}")
        print(f"  ❌ Erros LLM:               {erros_llm}")
        print(f"  ❌ Erros de parsing:        {erros_parsing}")
        if self._ctx.dry_run:
            print("\n[DRY-RUN] Nenhum arquivo modificado.")
        print("━" * 50)

    def salvar_log(self) -> Path:
        """Retorna o caminho do arquivo de log (já gravado incrementalmente)."""
        return self._log_path

    # ---------------------------------------------------------------------------
    # Helpers internos
    # ---------------------------------------------------------------------------

    def _gravar_linha(self, dados: dict) -> None:
        """Grava uma linha JSON no arquivo de log (append incremental)."""
        try:
            with self._log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(dados, ensure_ascii=False, default=str) + "\n")
        except OSError as exc:
            print(f"[AVISO] Falha ao gravar linha no log: {exc}", file=sys.stderr)

    def _exibir_progresso(self, resultado: ResultadoExecucao) -> None:
        icone = _ICONES.get(resultado.status, "?")
        print(
            f"[{resultado.indice}/{resultado.total}] "
            f"{icone} {resultado.nome_cientifico} ({resultado.nome_popular})"
            f" — {resultado.campos_preenchidos}/{resultado.total_campos} campos"
        )
        if self._ctx.verbose and resultado.campos_nulos:
            print(f"    nulos: {', '.join(resultado.campos_nulos)}")
        if resultado.detalhes:
            print(f"    detalhe: {resultado.detalhes}")
