"""Fixtures compartilhadas entre todos os testes."""
from __future__ import annotations

from pathlib import Path

import pytest

from pipeline.models import (
    AtributosEspecie,
    BlocoEspecie,
    ContextoExecucao,
    Identificacao,
    PaginaBruta,
    TextoBruto,
)

# Texto de exemplo real (extraído do docs/knowledge)
TEXTO_EXEMPLO = Path(__file__).parent.parent / "docs" / "knowledge" / "exemplo_texto_extraido.txt"
GPKG_EXEMPLO = Path(__file__).parent.parent / "docs" / "knowledge" / "vol_1_consolidated.gpkg"


@pytest.fixture
def texto_com_duas_especies() -> str:
    """Texto contínuo com marcadores de página e duas espécies (Luehea + Holocalyx).
    Padrão real do livro: 1 linha vazia → nome popular → nome científico.
    """
    return (
        "Texto introdutório que deve ser descartado.\n"
        "\n"
        "Açoita-Cavalo\n"
        "Luehea divaricata\n"
        "\n"
        "<PAGINA:59>\n"
        "Açoita-Cavalo\n"
        "Luehea divaricata\n"
        "Taxonomia e Nomenclatura\n"
        "Forma biológica: árvore caducíp..., com 3,5 a 15 m de altura.\n"
        "Ramificação: irregular. Copa larga e densa.\n"
        "Fuste geralmente curto, com até 10 m de comprimento.\n"
        "Floração: de dezembro a abril.\n"
        "Flores com pétalas róseas.\n"
        "Espécies Afins\n"
        "Gênero Luehea, essencialmente neotropical.\n"
        "\n"
        "Alecrim\n"
        "Holocalyx balansae\n"
        "\n"
        "<PAGINA:68>\n"
        "Alecrim\n"
        "Holocalyx balansae\n"
        "Forma biológica: árvore perenifólia, com 10 a 25 m de altura.\n"
        "Copa globosa.\n"
    )


@pytest.fixture
def bloco_luehea() -> BlocoEspecie:
    return BlocoEspecie(
        nome_cientifico="Luehea divaricata",
        nome_popular="Açoita-Cavalo",
        pagina_inicio=59,
        pagina_fim=65,
        conteudo_bruto="Luehea divaricata\nAçoita-Cavalo\n58\nFoto: Paulo\nForma biológica: árvore caducifólia.",
        conteudo_normalizado="Forma biológica: árvore caducifólia.",
        indice_na_lista=0,
    )


@pytest.fixture
def atributos_luehea() -> AtributosEspecie:
    return AtributosEspecie(
        identificacao=Identificacao(
            especie_cientifica="Luehea divaricata",
            nome_popular="Açoita-Cavalo",
            familia_botanica="Malvaceae",
        ),
        species_database_source="acoita_cavalo_luehea_divaricata",
    )


@pytest.fixture
def contexto_dry_run(tmp_path: Path) -> ContextoExecucao:
    return ContextoExecucao(
        pdf_path=tmp_path / "livro.pdf",
        gpkg_path=tmp_path / "vol.gpkg",
        output_dir=tmp_path / "output",
        log_dir=tmp_path / "logs",
        dry_run=True,
        verbose=False,
        run_id="20260414-test01",
    )
