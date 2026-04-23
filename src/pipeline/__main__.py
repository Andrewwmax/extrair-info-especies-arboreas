"""Orquestrador do pipeline e entry point CLI."""

from __future__ import annotations

import os
import re
import uuid
import typer
import logging
import unicodedata
import graphify

from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

from pipeline.exceptions import (
    ErroCarregamentoGPKG,
    ErroConfiguracaoLLM,
    ErroExtracaoPDF,
    ErroLimiteLLM,
    ErroProcessamentoGeoespacial,
)
from pipeline.models import ContextoExecucao, ResultadoExecucao, StatusExecucao, AtributosEspecie

load_dotenv()

app = typer.Typer(
    name="pipeline",
    help="Pipeline CLI para extração de atributos botânicos de PDFs e enriquecimento de GeoPackage.",
    no_args_is_help=True,
)

# ---------------------------------------------------------------------------
# Helpers de logging
# ---------------------------------------------------------------------------


def _configurar_logging(debug: bool, verbose: bool) -> None:
    """Configura o logging raiz com base nos flags passados na CLI."""
    if debug:
        level = logging.DEBUG
        fmt = "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"
    elif verbose:
        level = logging.INFO
        fmt = "%(asctime)s [%(levelname)s] %(message)s"
    else:
        level = logging.WARNING
        fmt = "[%(levelname)s] %(message)s"

    logging.basicConfig(level=level, format=fmt, force=True)


# ---------------------------------------------------------------------------
# Subcomando: segment
# (extração + segmentação apenas, sem LLM nem GPKG)
# ---------------------------------------------------------------------------


@app.command("segment")
def cmd_segment(
    pdf: Path = typer.Option(..., "--pdf", help="Caminho para o PDF do livro"),
    output: Path = typer.Option(None, "--output", help="Salva o texto concatenado em arquivo .txt"),
    debug: bool = typer.Option(
        False, "--debug", help="Ativa logs detalhados de extração e segmentação"
    ),
    verbose: bool = typer.Option(False, "--verbose", help="Ativa logs INFO"),
) -> None:
    """
    Executa apenas extração de texto e segmentação por espécie (sem LLM, sem GPKG).

    Útil para depurar a identificação de espécies antes de processar o lote completo.
    """
    _configurar_logging(debug=debug, verbose=verbose)

    if not pdf.exists():
        typer.echo(f"[ERRO] PDF não encontrado: {pdf}", err=True)
        raise typer.Exit(code=2)

    from pipeline import pdf_extractor, species_segmenter

    # ── Extração ─────────────────────────────────────────────────────────────
    typer.echo(f"[INFO] Extraindo texto de: {pdf}")
    try:
        texto_bruto = pdf_extractor.extrair_texto(pdf, debug=debug)
    except ErroExtracaoPDF as exc:
        typer.echo(f"[ERRO] Falha ao ler o PDF: {exc}", err=True)
        raise typer.Exit(code=2)

    typer.echo(f"[INFO] Extração concluída: {texto_bruto.total_paginas} páginas PDF")

    texto_continuo = pdf_extractor.concatenar_com_marcadores(texto_bruto)

    # ── Segmentação ───────────────────────────────────────────────────────────
    typer.echo("[INFO] Segmentando espécies...")
    blocos = species_segmenter.segmentar(texto_continuo, debug=debug)

    if not blocos:
        typer.echo("[AVISO] Nenhuma espécie identificada.", err=True)
        raise typer.Exit(code=1)

    # Salva arquivos individuais se --output (diretório) fornecido
    if output:
        _exportar_blocos(blocos, output, debug=debug)

    typer.echo(f"\n{'━' * 55}")
    typer.echo(f"  ESPÉCIES IDENTIFICADAS: {len(blocos)}")
    typer.echo(f"{'━' * 55}")

    for bloco in blocos:
        bloco_norm = species_segmenter.normalizar(bloco, debug=debug)
        pag_info = ""
        if bloco_norm.pagina_inicio:
            pag_info = f" [pág. {bloco_norm.pagina_inicio}–{bloco_norm.pagina_fim or '?'}]"

        typer.echo(
            f"  [{bloco_norm.indice_na_lista + 1:>3}] "
            f"{bloco_norm.nome_popular} ({bloco_norm.nome_cientifico})"
            f"{pag_info}"
        )

        if verbose or debug:
            linhas_norm = bloco_norm.conteudo_normalizado.splitlines()
            typer.echo(
                f"        {len(linhas_norm)} linhas normalizadas "
                f"| {len(bloco_norm.conteudo_normalizado)} chars"
            )
            if debug:
                # Exibe as primeiras 5 linhas do conteúdo normalizado
                preview = linhas_norm[:5]
                for ln in preview:
                    if ln.strip():
                        typer.echo(f"        > {ln.strip()[:100]}")

    typer.echo(f"{'━' * 55}\n")
    raise typer.Exit(code=0)


# ---------------------------------------------------------------------------
# Subcomando: run
# (pipeline completo)
# ---------------------------------------------------------------------------


@app.command("run")
def cmd_run(
    pdf: Path = typer.Option(..., "--pdf", help="Caminho para o PDF do livro"),
    gpkg: Path = typer.Option(..., "--gpkg", help="Caminho para o GeoPackage do volume"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Executa sem escrever no GPKG"),
    output_dir: Path = typer.Option(None, "--output-dir", help="Diretório de saída"),
    log_dir: Path = typer.Option(Path("logs/"), "--log-dir", help="Diretório de log"),
    verbose: bool = typer.Option(False, "--verbose", help="Progresso detalhado"),
    debug: bool = typer.Option(False, "--debug", help="Ativa logs detalhados (DEBUG)"),
    postprocess: bool = typer.Option(
        False,
        "--postprocess",
        help="Ativa pós-processamento geoespacial (reproject + buffer + dissolve + smooth)",
    ),
    buffer_m: float = typer.Option(
        50000,
        "--buffer-m",
        help="Largura do buffer em metros para o pós-processamento (default: 100)",
    ),
    target_crs: str = typer.Option(
        "EPSG:5880",
        "--target-crs",
        help="CRS alvo para reprojeção no pós-processamento (default: EPSG:5880)",
    ),
) -> None:
    """Executa o pipeline completo: extração → segmentação → LLM → GPKG."""
    _configurar_logging(debug=debug, verbose=verbose)
    run_id = f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"

    # ── Validações de boot ──────────────────────────────────────────────────
    erros: list[str] = []

    if not pdf.exists():
        erros.append(f"PDF não encontrado: {pdf}")
    elif pdf.suffix.lower() != ".pdf":
        erros.append(f"Arquivo informado não é um PDF: {pdf}")

    if not gpkg.exists():
        erros.append(f"GeoPackage não encontrado: {gpkg}")
    elif gpkg.suffix.lower() != ".gpkg":
        erros.append(f"Arquivo informado não é um GeoPackage: {gpkg}")

    if not os.environ.get("OPENROUTER_API_KEY"):
        erros.append(
            "Variável de ambiente OPENROUTER_API_KEY não definida. "
            "Configure-a no arquivo .env ou no ambiente do sistema."
        )

    _saida = output_dir or gpkg.parent
    _log = log_dir
    _log.mkdir(parents=True, exist_ok=True)

    if erros:
        for e in erros:
            typer.echo(f"[ERRO] {e}", err=True)
        raise typer.Exit(code=2)

    # ── Monta contexto ──────────────────────────────────────────────────────
    contexto = ContextoExecucao(
        pdf_path=pdf,
        gpkg_path=gpkg,
        output_dir=_saida,
        log_dir=_log,
        dry_run=dry_run,
        verbose=verbose,
        run_id=run_id,
    )

    typer.echo(f"[INFO] Pipeline iniciada | run_id={run_id}")
    typer.echo(f"[INFO] PDF: {pdf}")
    typer.echo(f"[INFO] GPKG: {gpkg}")
    if dry_run:
        typer.echo("[DRY-RUN] Modo habilitado — nenhum arquivo será modificado.")

    # ── Importações tardias ─────────────────────────────────────────────────
    from pipeline import gpkg_writer, pdf_extractor, species_segmenter
    from pipeline.llm_extractor import extrair_atributos
    from pipeline.reporter import Reporter

    # ── Extração de texto ───────────────────────────────────────────────────
    try:
        texto_bruto = pdf_extractor.extrair_texto(pdf, debug=debug)
    except ErroExtracaoPDF as exc:
        typer.echo(f"[ERRO] Falha ao ler o PDF: {exc}", err=True)
        raise typer.Exit(code=2)

    texto_continuo = pdf_extractor.concatenar_com_marcadores(texto_bruto)

    # ── Segmentação ─────────────────────────────────────────────────────────
    blocos = species_segmenter.segmentar(texto_continuo, debug=debug)
    if not blocos:
        typer.echo("[AVISO] Nenhuma espécie identificada no PDF.", err=True)
        raise typer.Exit(code=1)

    typer.echo(f"[INFO] Espécies identificadas: {len(blocos)}")

    # ── Exportação de Blocos (para referência manual) ──────────────────────
    segments_dir = _saida / "segments"
    _exportar_blocos(blocos, segments_dir, debug=debug)

    # ── Carrega GPKG ────────────────────────────────────────────────────────
    try:
        gdf = gpkg_writer.carregar_gpkg(gpkg)
    except ErroCarregamentoGPKG as exc:
        typer.echo(f"[ERRO] Falha ao carregar GeoPackage: {exc}", err=True)
        raise typer.Exit(code=2)

    # ── Pipeline por espécie ────────────────────────────────────────────────
    reporter = Reporter(contexto, total_especies=len(blocos))
    houve_falha = False

    for bloco_bruto in blocos:
        bloco = species_segmenter.normalizar(bloco_bruto, debug=debug)
        status = StatusExecucao.SUCESSO
        detalhes: str | None = None
        atributos = None

        # Extração LLM
        try:
            atributos, payload = extrair_atributos(bloco, contexto)
        except ErroLimiteLLM as exc:
            typer.echo(f"\n[ERRO CATASTRÓFICO] {exc}", err=True)
            reporter.gerar_resumo()
            reporter.salvar_log()
            raise typer.Exit(code=2)
        except ErroConfiguracaoLLM as exc:
            typer.echo(f"\n[ERRO CATASTRÓFICO] {exc}", err=True)
            reporter.salvar_log()
            raise typer.Exit(code=2)

        if atributos is None or _todos_nulos(atributos):
            status = StatusExecucao.ERRO_LLM
            houve_falha = True

        if not dry_run and atributos and status == StatusExecucao.SUCESSO:
            indices = gpkg_writer.localizar_registro(gdf, bloco.nome_cientifico, bloco.nome_popular)
            if not indices:
                status = StatusExecucao.ESPECIE_NAO_ENCONTRADA_NO_GPKG
                detalhes = f"Nenhum registro localizado para '{bloco.nome_cientifico}'"
                houve_falha = True
            else:
                gpkg_writer.atualizar_registro(gdf, indices, atributos)
                if verbose:
                    typer.echo(f"  [OK] {len(indices)} ocorrências atualizadas no GPKG.")

        if dry_run and atributos:
            _exibir_preview_dry_run(bloco.nome_cientifico, bloco.nome_popular, atributos)

        # Cálculo de preenchimento baseado no dicionário achatado
        dados_planos = atributos.flatten() if atributos else {}

        # Filtra apenas os campos que estão na lista de colunas do GPKG
        campos_nulos = [campo for campo in _CAMPOS_ATRIBUTOS if dados_planos.get(campo) is None]
        total_campos = len(_CAMPOS_ATRIBUTOS)
        campos_preenchidos = total_campos - len(campos_nulos)

        reporter.registrar(
            ResultadoExecucao(
                run_id=run_id,
                nome_cientifico=bloco.nome_cientifico,
                nome_popular=bloco.nome_popular,
                indice=bloco.indice_na_lista + 1,
                total=len(blocos),
                status=status,
                campos_preenchidos=campos_preenchidos,
                total_campos=total_campos,
                campos_nulos=campos_nulos,
                extraido=atributos,
                requisicao=payload,
                timestamp=datetime.now(),
                detalhes=detalhes,
            )
        )

    # ── Pós-processamento Geoespacial (opcional) ─────────────────────────────
    output_path = _saida / f"{gpkg.stem}_enriched{gpkg.suffix}"
    if postprocess:
        typer.echo("[INFO] Iniciando pós-processamento geoespacial...")
        from pipeline import postprocessing

        try:
            gdf = postprocessing.aplicar_operacoes(
                gdf,
                target_crs=target_crs,
                buffer_m=buffer_m,
                debug=debug,
            )
            typer.echo("[INFO] Pós-processamento geoespacial aplicado com sucesso")
            # Altera o nome do arquivo de saída para indicar processamento
            output_path = _saida / f"{gpkg.stem}_enriched_processed{gpkg.suffix}"
        except ErroProcessamentoGeoespacial as exc:
            typer.echo(f"[ERRO] Falha no pós-processamento: {exc}", err=True)
            houve_falha = True

    # ── Exportação ──────────────────────────────────────────────────────────
    if not dry_run:
        output_path = _saida / f"{gpkg.stem}_enriched{gpkg.suffix}"
        try:
            gpkg_writer.exportar_gpkg(gdf, output_path)
            typer.echo(f"[INFO] GPKG salvo em: {output_path}")
        except Exception as exc:
            typer.echo(f"[ERRO] Falha ao exportar GPKG: {exc}", err=True)
            houve_falha = True

    reporter.gerar_resumo()
    reporter.salvar_log()

    raise typer.Exit(code=1 if houve_falha else 0)


# ---------------------------------------------------------------------------
# Helpers compartilhados
# ---------------------------------------------------------------------------

_CAMPOS_ATRIBUTOS = [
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


def _campos_nulos(atributos) -> list[str]:
    return [campo for campo in _CAMPOS_ATRIBUTOS if getattr(atributos, campo, None) is None]


def _todos_nulos(atributos: AtributosEspecie) -> bool:
    """Verifica se todos os campos extraídos (exceto IDs/Metadados) estão nulos."""
    dados = atributos.flatten()
    # Ignora campos de identificação básica no teste de "vazio"
    ignorar = {
        "identificacao_id_do_registro",
        "identificacao_especie_cientifico",
        "identificacao_nome_popular",
        "species_database_source",
    }
    return all(valor is None for campo, valor in dados.items() if campo not in ignorar)


def _exibir_preview_dry_run(nome_cient: str, nome_pop: str, atributos: AtributosEspecie) -> None:
    typer.echo(f"\n[DRY-RUN] {nome_cient} ({nome_pop})")
    dados = atributos.flatten()
    for campo in _CAMPOS_ATRIBUTOS:
        valor = dados.get(campo)
        typer.echo(f"  {campo}: {repr(valor)}")


def _slugify(text: str) -> str:
    """Converte texto para lower snake case (ex: 'Luehea divaricata' -> 'luehea_divaricata')."""
    # Normaliza para remover acentos
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    # Substitui qualquer coisa que não seja alfa-numérico por underscore
    text = re.sub(r"[^a-z0-9]+", "_", text)
    # Remove underscores extras no início/fim
    return text.strip("_")


def _exportar_blocos(blocos: list, output_dir: Path, debug: bool = False) -> None:
    """Exporta cada espécie em um arquivo .txt separado."""
    from pipeline import species_segmenter

    output_dir.mkdir(parents=True, exist_ok=True)

    for b in blocos:
        # Garante que temos o conteúdo normalizado
        b_norm = species_segmenter.normalizar(b, debug=debug)
        filename = f"{_slugify(f'{b_norm.nome_popular}_{b_norm.nome_cientifico}')}.txt"
        file_path = output_dir / filename

        content = (
            f"Nome Popular: {b_norm.nome_popular}\n"
            f"Nome Cientifico: {b_norm.nome_cientifico}\n"
            f"{'=' * 40}\n\n"
            f"{b_norm.conteudo_normalizado}"
        )
        file_path.write_text(content, encoding="utf-8")

    typer.echo(f"[INFO] {len(blocos)} arquivos de espécies exportados para: {output_dir}")


if __name__ == "__main__":
    app()
