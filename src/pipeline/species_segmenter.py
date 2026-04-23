"""Módulo de segmentação e normalização de espécies."""

from __future__ import annotations

import logging
import re

from pipeline.models import BlocoEspecie

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Regex de detecção de delimitador de espécie
# ---------------------------------------------------------------------------
# Padrão binomial: Genero (Capital) + especie (minúscula)
_RE_NOME_CIENTIFICO = re.compile(
    r"^[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÚÇÑ][a-záàâãéèêíïóôõúçñ]+"
    r"\s+[a-z][a-záàâãéèêíïóôõúçñ]+"  # Note o [a-z] obrigatório no início da 2ª palavra
    r"(?:\s+(?:var\.|subsp\.|f\.)\s+[a-z][a-záàâãéèêíïóôõúçñ]+)?"
    r"(?:\s+[A-ZÁÀÂÃ][a-záàâãéèêíïóôõúçñ.]+)?$"
)

# Títulos de seção que não devem ser confundidos com nomes de espécies
_TITULOS_IGNORAR = {
    # Seções Principais
    "Tronco com",
    "Local vivas",
    "Comitê Local de Publicações",
    "Descrição por Espécie",
    "Normalização bibliográfica",
    "Crescimento e Produção",
    "Produtos e Utilizações",
    "Características da Madeira",
    "Principais Pragas e Doenças",
    "Principais Pragas",
    "Taxonomia e Nomenclatura",
    "Descrição Botânica",
    "Descrição",
    "Espécies Afins",
    "Tratamento de Sementes",
    "Produção de Mudas",
    "Conservação de",
    "Recursos Genéticos",
    "Tecnologia de Sementes",
    "Melhoramento e Conservação",
    "Ocorrência Natural",
    "Aspectos Ecológicos",
    "Biologia Reprodutiva e Fenologia",
    "Biologia Reprodutiva",
    "Clima",
    "Solos",
    "Sementes",
    "Semente",
    "Características Silviculturais",
    # Sub-seções e Títulos de Imagens (Comuns em photo pages)
    "Flores",
    "Folhas",
    "Frutos",
    "Frutos e folhas",
    "Sementes Frutos",
    "Tronco",
    "Ramificação",
    "Casca externa",
    "Casca interna",
    "Casca",
    "Copa",
    "Hábito",
    "Sistema sexual",
    "Vetor de polinização",
    "Floração",
    "Frutificação",
    "Dispersão de frutos e sementes",
    "Variação altitudinal",
    "Latitude",
    "Distribuição geográfica",
    "Densidade",
    "Massa específica aparente",
    "Massa específica básica",
    "Cor",
    "Durabilidade natural",
    "Preservação",
    "Secagem",
    "Trabalhabilidade",
    "Madeira serrada e roliça",
    "Energia",
    "Celulose e papel",
    "Apícola",
    "Alimentação humana",
    "Alimentação animal",
    "Medicinal",
    "Paisagístico",
    "Reflorestamento para recuperação ambiental",
    "Outras Características",
    "Outros Usos",
    "Artesanato",
    "Sistemas agroflorestais",
    "Principais Pragas e Doenças",
}
# Nome popular: não numérico, não termina com ':', aceita hífens e acentos
_RE_NOME_POPULAR = re.compile(r"^[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÚÇÑ][\w\-\sáàâãéèêíïóôõúçñÁÀÂÃÉÈÊÍÏÓÔÕÚÇÑ]*$")
# Marcador de página interno: <PAGINA:N>
_RE_MARCADOR_PAGINA = re.compile(r"^<PAGINA:(\d+)>$")
# Linha que é apenas um número inteiro
_RE_SO_NUMERO = re.compile(r"^\d+$")


def segmentar(texto_continuo: str, *, debug: bool = False) -> list[BlocoEspecie]:
    """
    Segmenta o texto contínuo em blocos individuais por espécie.

    Padrão do livro real:
      <1+ linhas em branco>
      <Nome Popular>          ← linha j
      <Nome Científico>       ← linha j+1  (binomial latino)

    Descarta silenciosamente o texto anterior ao primeiro delimitador.
    """
    linhas = texto_continuo.splitlines()
    # (índice_linha_popular, nome_cient, nome_pop)
    delimitadores: list[tuple[int, str, str]] = []

    logger.info("Iniciando segmentação | %d linhas no texto", len(linhas))

    i = 0
    while i < len(linhas) - 1:
        # Avalia par: popular (i) + científico (i+1)
        candidato_pop = linhas[i].strip()
        candidato_cient = linhas[i + 1].strip()

        # Critérios para Popular:
        # 1. Bate com o regex (não numérico, sem ':', etc)
        # 2. Comprimento curto (evita sentenças longas que por coincidência terminam em binomial)
        match_pop = bool(
            _RE_NOME_POPULAR.match(candidato_pop)
            and not _RE_SO_NUMERO.match(candidato_pop)
            and ":" not in candidato_pop
            and len(candidato_pop) > 2
            and len(candidato_pop) < 60
        )

        # Critério para Científico:
        # Bate com o regex binomial latino
        match_cient = bool(_RE_NOME_CIENTIFICO.match(candidato_cient))

        if match_pop and match_cient:
            # Ignora se for título de seção conhecido
            if candidato_pop in _TITULOS_IGNORAR or candidato_cient in _TITULOS_IGNORAR:
                i += 1
                continue

            # Deduplicação: se a última espécie encontrada for igual a esta
            # (comum no livro: pág de foto e pág de texto repetem o nome)
            if delimitadores:
                _, ult_cient, ult_pop = delimitadores[-1]
                if ult_cient == candidato_cient and ult_pop == candidato_pop:
                    if debug:
                        logger.debug("  Deduplicação: ignorando par repetido %r", candidato_cient)
                    i += 1
                    continue

            if debug:
                logger.debug(
                    "  ✅ DELIMITADOR ENCONTRADO na linha %d: %r / %r",
                    i,
                    candidato_cient,
                    candidato_pop,
                )
            delimitadores.append((i, candidato_cient, candidato_pop))
            # Pula o par encontrado para evitar reprocessamento
            i += 2
            continue

        i += 1

    logger.info(
        "Segmentação: %d delimitadores encontrados → %d espécies",
        len(delimitadores),
        len(delimitadores),
    )

    if not delimitadores:
        logger.warning(
            "Nenhuma espécie identificada no texto. Verifique o padrão de delimitadores."
        )
        return []

    blocos: list[BlocoEspecie] = []
    for idx, (pos_linha, nome_cient, nome_pop) in enumerate(delimitadores):
        # Conteúdo do bloco: da linha do nome científico até antes do próximo delimitador
        if idx + 1 < len(delimitadores):
            fim = delimitadores[idx + 1][0]
        else:
            fim = len(linhas)

        trecho_linhas = linhas[pos_linha:fim]
        conteudo_bruto = "\n".join(trecho_linhas)

        # Detecta página de início e fim via marcadores <PAGINA:N>
        pagina_inicio = _extrair_pagina(trecho_linhas, primeiro=True)
        pagina_fim = _extrair_pagina(trecho_linhas, primeiro=False)

        logger.debug(
            "[%d] Bloco: %r (%r) | linhas=%d | pág. %s–%s",
            idx,
            nome_cient,
            nome_pop,
            len(trecho_linhas),
            pagina_inicio or "?",
            pagina_fim or "?",
        )

        blocos.append(
            BlocoEspecie(
                nome_cientifico=nome_cient,
                nome_popular=nome_pop,
                pagina_inicio=pagina_inicio,
                pagina_fim=pagina_fim,
                conteudo_bruto=conteudo_bruto,
                conteudo_normalizado="",  # preenchido em normalizar()
                indice_na_lista=idx,
            )
        )

    return blocos


def normalizar(bloco: BlocoEspecie, *, debug: bool = False) -> BlocoEspecie:
    """
    Normaliza o conteúdo bruto de um BlocoEspecie:
    - Remove números de página isolados
    - Remove marcadores <PAGINA:N>
    - Remove linhas 'Foto: ...' e a linha imediatamente anterior (descrição de imagem)
    - Remove repetições do cabeçalho NomeCientifico/NomePopular
    - Recolhe múltiplas linhas em branco consecutivas para no máximo uma
    """
    linhas = bloco.conteudo_bruto.splitlines()
    resultado: list[str] = []
    removidas: list[str] = []

    i = 0
    while i < len(linhas):
        linha = linhas[i]
        linha_strip = linha.strip()

        # Remove marcador <PAGINA:N>
        if _RE_MARCADOR_PAGINA.match(linha_strip):
            if debug:
                logger.debug("  REMOVIDA [marcador pág]: %r", linha_strip)
            removidas.append(linha_strip)
            i += 1
            continue

        # Remove número de página isolado
        if _RE_SO_NUMERO.match(linha_strip):
            if debug:
                logger.debug("  REMOVIDA [nº pág isolado]: %r", linha_strip)
            removidas.append(linha_strip)
            i += 1
            continue

        # Remove linha de crédito fotográfico e a anterior (descrição de imagem)
        if linha_strip.startswith("Foto:"):
            if resultado and resultado[-1].strip():
                descricao = resultado.pop()
                if debug:
                    logger.debug("  REMOVIDA [desc. foto]: %r", descricao)
                removidas.append(descricao)
            if debug:
                logger.debug("  REMOVIDA [Foto]: %r", linha_strip)
            removidas.append(linha_strip)
            i += 1
            continue

        # Remove cabeçalho repetido em qualquer ordem:
        # popular+cientifico ou cientifico+popular
        proximo = linhas[i + 1].strip() if i + 1 < len(linhas) else ""
        e_cabecalho = (linha_strip == bloco.nome_cientifico and proximo == bloco.nome_popular) or (
            linha_strip == bloco.nome_popular and proximo == bloco.nome_cientifico
        )
        if e_cabecalho:
            if debug:
                logger.debug(
                    "  REMOVIDA [cabeçalho repetido]: %r + %r",
                    linha_strip,
                    proximo,
                )
            removidas.extend([linha_strip, proximo])
            i += 2
            continue

        resultado.append(linha_strip)
        i += 1

    # Recolhe múltiplas linhas em branco consecutivas → no máximo uma
    normalizado = _recolher_brancos("\n".join(resultado))

    if debug:
        logger.debug(
            "Normalização de %r: %d linhas → %d linhas | %d linhas removidas",
            bloco.nome_cientifico,
            len(linhas),
            len(normalizado.splitlines()),
            len(removidas),
        )

    return bloco.model_copy(update={"conteudo_normalizado": normalizado.strip()})


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------


def _extrair_pagina(linhas: list[str], *, primeiro: bool) -> int | None:
    """Extrai o primeiro ou último número de página via marcadores <PAGINA:N>."""
    encontrados: list[int] = []
    for linha in linhas:
        m = _RE_MARCADOR_PAGINA.match(linha.strip())
        if m:
            encontrados.append(int(m.group(1)))
    if not encontrados:
        return None
    return encontrados[0] if primeiro else encontrados[-1]


def _recolher_brancos(texto: str) -> str:
    """Substitui 3+ quebras de linha consecutivas por no máximo 2."""
    return re.sub(r"\n{3,}", "\n\n", texto)
