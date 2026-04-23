"""Módulo de extração de texto do PDF."""
from __future__ import annotations

import logging
from pathlib import Path

import pdfplumber

from pipeline.exceptions import ErroExtracaoPDF
from pipeline.models import PaginaBruta, TextoBruto

logger = logging.getLogger(__name__)


def extrair_texto(pdf_path: Path, *, debug: bool = False) -> TextoBruto:
    """Abre um PDF nativo e extrai o conteúdo textual página a página."""
    if not pdf_path.exists():
        raise ErroExtracaoPDF(f"PDF não encontrado: {pdf_path}")

    try:
        paginas: list[PaginaBruta] = []
        with pdfplumber.open(pdf_path) as pdf:
            total = len(pdf.pages)
            logger.info("PDF aberto: %s | %d páginas PDF detectadas", pdf_path.name, total)

            for i, page in enumerate(pdf.pages, start=1):
                conteudo = page.extract_text(x_tolerance=2, y_tolerance=2) or ""
                numero_pagina_livro = _detectar_numero_pagina(conteudo)
                paginas.append(
                    PaginaBruta(
                        numero_pagina=i,
                        numero_pagina_livro=numero_pagina_livro,
                        conteudo=conteudo,
                    )
                )

                if debug:
                    _log_pagina_debug(i, total, numero_pagina_livro, conteudo)

        texto = TextoBruto(paginas=paginas, total_paginas=len(paginas), pdf_path=pdf_path)

        # Resumo de extração
        com_numero = sum(1 for p in paginas if p.numero_pagina_livro is not None)
        sem_numero = len(paginas) - com_numero
        vazias = sum(1 for p in paginas if not p.conteudo.strip())
        logger.info(
            "Extração concluída | páginas: %d | com nº livro: %d | sem nº: %d | vazias: %d",
            len(paginas), com_numero, sem_numero, vazias,
        )

        if debug:
            _log_texto_final_debug(texto)

        return texto

    except ErroExtracaoPDF:
        raise
    except Exception as exc:
        raise ErroExtracaoPDF(f"Erro ao ler PDF '{pdf_path}': {exc}") from exc


def concatenar_com_marcadores(texto: TextoBruto) -> str:
    """
    Concatena todas as páginas em uma string contínua.
    Insere marcadores `<PAGINA:N>` antes de páginas com número de livro detectado.
    """
    partes: list[str] = []
    for pagina in texto.paginas:
        if pagina.numero_pagina_livro is not None:
            partes.append(f"<PAGINA:{pagina.numero_pagina_livro}>")
        partes.append(pagina.conteudo)
    resultado = "\n".join(partes)
    logger.debug("Texto concatenado: %d caracteres | %d linhas", len(resultado), resultado.count("\n"))
    return resultado


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------

def _detectar_numero_pagina(conteudo: str) -> int | None:
    """
    Detecta o número de página do livro.
    Critério: primeira linha não-vazia do conteúdo é um inteiro isolado.
    """
    for linha in conteudo.splitlines():
        linha = linha.strip()
        if not linha:
            continue
        try:
            return int(linha)
        except ValueError:
            return None
    return None


def _log_pagina_debug(
    i: int, total: int, numero_pagina_livro: int | None, conteudo: str
) -> None:
    """Exibe diagnóstico detalhado de uma página via logging.DEBUG."""
    linhas = conteudo.splitlines()
    primeiras = linhas[:5] if linhas else []
    ultimas = linhas[-3:] if len(linhas) > 5 else []

    logger.debug(
        "── Página PDF %d/%d ──────────────────────────\n"
        "  nº livro detectado : %s\n"
        "  total de linhas    : %d\n"
        "  total de chars     : %d\n"
        "  primeiras linhas   :\n%s\n"
        "  últimas linhas     :\n%s",
        i, total,
        numero_pagina_livro if numero_pagina_livro is not None else "(nenhum)",
        len(linhas),
        len(conteudo),
        "\n".join(f"    [{n+1}] {repr(l)}" for n, l in enumerate(primeiras)),
        "\n".join(f"    [{len(linhas)-len(ultimas)+n+1}] {repr(l)}" for n, l in enumerate(ultimas)),
    )


def _log_texto_final_debug(texto: TextoBruto) -> None:
    """Exibe análise do texto concatenado final para diagnóstico de segmentação."""
    continuo = concatenar_com_marcadores(texto)
    linhas = continuo.splitlines()
    marcadores = [l for l in linhas if l.startswith("<PAGINA:")]
    brancos_consecutivos = _contar_sequencias_branco(linhas)

    logger.warning(
        "── Texto Final Concatenado ───────────────────\n"
        "  total chars        : %d\n"
        "  total linhas       : %d\n"
        "  marcadores PAGINA  : %d → %s\n"
        "  blocos \\n\\n (≥2)   : %d ocorrências\n"
        "  primeiras 10 linhas:\n%s\n"
        "  últimas 10 linhas  :\n%s",
        len(continuo),
        len(linhas),
        len(marcadores),
        marcadores[:5],
        brancos_consecutivos,
        "\n".join(f"    [{n+1}] {repr(l)}" for n, l in enumerate(linhas[:10])),
        "\n".join(f"    [{len(linhas)-10+n+1}] {repr(l)}" for n, l in enumerate(linhas[-10:])),
    )


def _contar_sequencias_branco(linhas: list[str]) -> int:
    """Conta quantas sequências de ≥2 linhas em branco consecutivas existem."""
    count = 0
    em_branco = 0
    for linha in linhas:
        if not linha.strip():
            em_branco += 1
        else:
            if em_branco >= 2:
                count += 1
            em_branco = 0
    if em_branco >= 2:
        count += 1
    return count
