"""Testes unitários — ISSUE-006: Módulo de escrita no GeoPackage."""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import Point

from pipeline.gpkg_writer import (
    atualizar_registro,
    carregar_gpkg,
    exportar_gpkg,
    localizar_registro,
    para_chave_gpkg,
    para_chave_gpkg_from_field,
)
from pipeline.models import AtributosEspecie, Identificacao


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def gdf_fake() -> gpd.GeoDataFrame:
    """GeoDataFrame com 3 espécies no formato snake_case real do GPKG."""
    return gpd.GeoDataFrame(
        {
            "species_database_source": [
                "acoita_cavalo_luehea_divaricata",
                "alecrim_holocalyx_balansae",
                "amendoim_pterogyne_nitens",
            ],
            "porte_e_altura": [None, None, None],
            "formato_da_copa": [None, None, None],
            "geometry": [Point(0, 0), Point(1, 1), Point(2, 2)],
        },
        crs="EPSG:4326",
    )


@pytest.fixture
def gdf_legado() -> gpd.GeoDataFrame:
    """GeoDataFrame com valores no formato legado (nome-popular (Cientifico))."""
    return gpd.GeoDataFrame(
        {
            "species_database_source": [
                "angico-cascudo (Anadenanthera peregrina var. falcata)",
                "angico_branco (Anadenanthera colubrina var. colubrina),",
            ],
            "porte_e_altura": [None, None],
            "geometry": [Point(0, 0), Point(1, 1)],
        },
        crs="EPSG:4326",
    )


# ---------------------------------------------------------------------------
# Testes: para_chave_gpkg
# ---------------------------------------------------------------------------

class TestParaChaveGpkg:
    @pytest.mark.parametrize("popular,cientifico,esperado", [
        ("Açoita-Cavalo",   "Luehea divaricata",                     "acoita_cavalo_luehea_divaricata"),
        ("Alecrim",         "Holocalyx balansae",                     "alecrim_holocalyx_balansae"),
        ("Amendoim",        "Pterogyne nitens",                       "amendoim_pterogyne_nitens"),
        ("Angico-Branco",   "Anadenanthera colubrina var. colubrina", "angico_branco_anadenanthera_colubrina_var._colubrina"),
        ("Angico-Cascudo",  "Anadenanthera peregrina var. falcata",   "angico_cascudo_anadenanthera_peregrina_var._falcata"),
        ("Angico-Gurucaia", "Parapiptadenia rigida",                  "angico_gurucaia_parapiptadenia_rigida"),
        ("Angico",          "Piptadenia paniculata",                  "angico_piptadenia_paniculata"),
        ("Guaraperê",       "Lamanonia ternata",                      "guarapere_lamanonia_ternata"),
    ])
    def test_gera_chave_correta(self, popular, cientifico, esperado):
        assert para_chave_gpkg(popular, cientifico) == esperado

    def test_autor_descartado(self):
        """Tokens de autoria como 'Mart.' devem ser removidos da chave."""
        chave = para_chave_gpkg("Açoita-Cavalo", "Luehea divaricata Mart.")
        assert chave == "acoita_cavalo_luehea_divaricata"

    def test_var_preservado_com_ponto(self):
        """O token 'var.' deve aparecer na chave com o ponto."""
        chave = para_chave_gpkg("Angico", "Anadenanthera peregrina var. falcata")
        assert "var._falcata" in chave


class TestParaChaveGpkgFromField:
    @pytest.mark.parametrize("campo,esperado", [
        ("acoita_cavalo_luehea_divaricata",                          "acoita_cavalo_luehea_divaricata"),
        ("guarapere_lamanonia_ternata",                              "guarapere_lamanonia_ternata"),
        ("angico-cascudo (Anadenanthera peregrina var. falcata)",    "angico_cascudo_anadenanthera_peregrina_var._falcata"),
        ("angico_branco (Anadenanthera colubrina var. colubrina),",  "angico_branco_anadenanthera_colubrina_var._colubrina"),
    ])
    def test_normaliza_campo_corretamente(self, campo, esperado):
        assert para_chave_gpkg_from_field(campo) == esperado


# ---------------------------------------------------------------------------
# Testes: localizar_registro
# ---------------------------------------------------------------------------

class TestLocalizarRegistro:
    def test_encontra_por_chave_exata(self, gdf_fake):
        indices = localizar_registro(gdf_fake, "Luehea divaricata", "Açoita-Cavalo")
        assert indices == [0]

    def test_encontra_multiplas_ocorrencias(self):
        """Deve retornar todos os índices que possuem o mesmo valor de chave."""
        gdf = gpd.GeoDataFrame({
            "species_database_source": ["teste_sp", "outra_sp", "teste_sp"],
            "geometry": [Point(0,0), Point(1,1), Point(2,2)]
        })
        indices = localizar_registro(gdf, "sp", "teste")
        assert indices == [0, 2]

    def test_encontra_segunda_especie(self, gdf_fake):
        indices = localizar_registro(gdf_fake, "Holocalyx balansae", "Alecrim")
        assert indices == [1]

    def test_encontra_sem_popular(self, gdf_fake):
        """Deve encontrar via substring do nome científico sem popular."""
        indices = localizar_registro(gdf_fake, "Luehea divaricata", "")
        # Como o popular é vazio, a Strat 1 falha, mas a Strat 2 (substring)
        # encontra 'acoita_cavalo_luehea_divaricata' pois contém 'luehea_divaricata'
        assert indices == [0]

    def test_retorna_lista_vazia_para_especie_inexistente(self, gdf_fake):
        indices = localizar_registro(gdf_fake, "Especie inexistente", "Desconhecida")
        assert indices == []

    def test_encontra_formato_legado(self, gdf_legado):
        """Deve encontrar registros no formato legado com parênteses."""
        indices = localizar_registro(
            gdf_legado,
            "Anadenanthera peregrina var. falcata",
            "Angico-Cascudo",
        )
        assert indices == [0]


# ---------------------------------------------------------------------------
# Testes: atualizar_registro
# ---------------------------------------------------------------------------

class TestAtualizarRegistro:
    def test_atualiza_campo_com_valor(self, gdf_fake):
        # Add the columns that will be updated
        for col in ["identificacao_familia_botanica", "dimensoes_altura_minima_comum_m"]:
            gdf_fake[col] = None
        atributos = AtributosEspecie(
            identificacao=Identificacao(
                id=None,
                especie_cientifica="Luehea divaricata",
                nome_popular="Açoita-Cavalo",
                familia_botanica="Malvaceae",
            ),
            species_database_source="acoita_cavalo_luehea_divaricata",
        )
        atualizar_registro(gdf_fake, [0], atributos)
        assert gdf_fake.at[0, "identificacao_familia_botanica"] == "Malvaceae"

    def test_atualiza_multiplos_campos_em_lote(self):
        gdf = gpd.GeoDataFrame({
            "identificacao_familia_botanica": [None, None, "Original"],
            "geometry": [Point(0,0), Point(1,1), Point(2,2)]
        })
        atributos = AtributosEspecie(
            identificacao=Identificacao(
                id=None,
                especie_cientifica="Teste",
                nome_popular="Teste",
                familia_botanica="Nova Familia",
            ),
            species_database_source="teste",
        )
        atualizar_registro(gdf, [0, 1], atributos)
        assert gdf.at[0, "identificacao_familia_botanica"] == "Nova Familia"
        assert gdf.at[1, "identificacao_familia_botanica"] == "Nova Familia"
        assert gdf.at[2, "identificacao_familia_botanica"] == "Original"


# ---------------------------------------------------------------------------
# Testes: exportar_gpkg
# ---------------------------------------------------------------------------

class TestExportarGPKG:
    def test_cria_arquivo_enriched(self, gdf_fake, tmp_path):
        output = tmp_path / "teste_enriched.gpkg"
        exportar_gpkg(gdf_fake, output)
        assert output.exists()

    def test_crs_preservado(self, gdf_fake, tmp_path):
        output = tmp_path / "teste_crs.gpkg"
        exportar_gpkg(gdf_fake, output)
        gdf_lido = gpd.read_file(output)
        assert gdf_lido.crs == gdf_fake.crs

    def test_registros_preservados(self, gdf_fake, tmp_path):
        output = tmp_path / "teste_registros.gpkg"
        exportar_gpkg(gdf_fake, output)
        gdf_lido = gpd.read_file(output)
        assert len(gdf_lido) == len(gdf_fake)
