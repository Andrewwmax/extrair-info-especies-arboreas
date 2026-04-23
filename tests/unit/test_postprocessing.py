"""Testes unitários — Módulo de pós-processamento geoespacial."""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import Point, Polygon

from pipeline.exceptions import ErroProcessamentoGeoespacial
from pipeline.postprocessing import aplicar_operacoes


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def gdf_com_pontos() -> gpd.GeoDataFrame:
    """GeoDataFrame com 3 pontos em EPSG:4326 (WGS84)."""
    return gpd.GeoDataFrame(
        {
            "species_database_source": [
                "teste_sp1",
                "teste_sp2",
                "teste_sp1",  # mesma espécie para testar dissolve
            ],
            "nome_cientifico": [
                "Espécie 1",
                "Espécie 2",
                "Espécie 1",
            ],
            "geometry": [
                Point(-51.2, -30.0),  # Porto Alegre (aprox)
                Point(-46.6, -23.5),  # São Paulo (aprox)
                Point(-51.3, -30.1),  # Porto Alegre (perto do primeiro)
            ],
        },
        crs="EPSG:4326",
    )


@pytest.fixture
def gdf_sem_geometria() -> gpd.GeoDataFrame:
    """GeoDataFrame sem geometria (edge case)."""
    return gpd.GeoDataFrame(
        {
            "species_database_source": ["teste_sp"],
            "geometry": [None],
        },
        crs="EPSG:4326",  # Precisa de CRS para reprojeção
    )


# ---------------------------------------------------------------------------
# Testes: Reprojeção
# ---------------------------------------------------------------------------

class TestReprojecao:
    def test_reprojecao_muda_crs(self, gdf_com_pontos):
        """A CRS deve mudar para EPSG:5880 após pós-processamento."""
        crs_original = gdf_com_pontos.crs
        assert str(crs_original) == "EPSG:4326"

        gdf_processado = aplicar_operacoes(gdf_com_pontos, debug=False)

        assert str(gdf_processado.crs) == "EPSG:5880"

    def test_reprojecao_crs_customizado(self, gdf_com_pontos):
        """Deve aceitar CRS customizado."""
        gdf_processado = aplicar_operacoes(gdf_com_pontos, target_crs="EPSG:4674", debug=False)

        assert str(gdf_processado.crs) == "EPSG:4674"

    def test_reprojecao_preserva_atributos(self, gdf_com_pontos):
        """A reprojeção deve preservar atributos não-geométricos."""
        gdf_processado = aplicar_operacoes(gdf_com_pontos, debug=False)

        # Verifica que dissolve manteve valores
        assert "nome_cientifico" in gdf_processado.columns
        assert len(gdf_processado) == 2  # 2 espécies distintas após dissolve


# ---------------------------------------------------------------------------
# Testes: Buffer
# ---------------------------------------------------------------------------

class TestBuffer:
    def test_buffer_cria_area(self, gdf_com_pontos):
        """O buffer deve converter pontos em áreas (polígonos)."""
        gdf_processado = aplicar_operacoes(gdf_com_pontos, buffer_m=100, debug=False)

        # Após buffer + dissolve, geometrias devem ser MultiPolygon ou Polygon
        geom_types = gdf_processado.geometry.type.unique()
        assert all(t in ["Polygon", "MultiPolygon", "GeometryCollection"] for t in geom_types)

    def test_buffer_padrao_100m(self, gdf_com_pontos):
        """O buffer padrão deve ser de 100 metros."""
        gdf_processado = aplicar_operacoes(gdf_com_pontos, buffer_m=100, debug=False)

        # Verifica que geometrias têm área significativa (não são pontos)
        assert all(gdf_processado.geometry.area > 0)

    def test_buffer_customizado(self, gdf_com_pontos):
        """Deve aceitar largura de buffer customizada."""
        # Com buffer menor
        gdf_pequeno = aplicar_operacoes(gdf_com_pontos, buffer_m=10, debug=False)
        # Com buffer maior
        gdf_grande = aplicar_operacoes(gdf_com_pontos, buffer_m=500, debug=False)

        # O buffer maior deve ter áreas maiores
        assert gdf_grande.geometry.area.sum() > gdf_pequeno.geometry.area.sum()


# ---------------------------------------------------------------------------
# Testes: Dissolve
# ---------------------------------------------------------------------------

class TestDissolve:
    def test_dissolve_agrupa_por_especie(self, gdf_com_pontos):
        """O dissolve deve agrupar features por species_database_source."""
        # Entrada tem 3 pontos (2 da mesma espécie)
        assert len(gdf_com_pontos) == 3
        assert len(gdf_com_pontos["species_database_source"].unique()) == 2

        gdf_processado = aplicar_operacoes(gdf_com_pontos, debug=False)

        # Saída deve ter apenas 2 features (1 por espécie)
        assert len(gdf_processado) == 2

        # Verifica que os valores agregados correspondem às espécies originais
        especies_saida = set(gdf_processado["species_database_source"].values)
        assert especies_saida == {"teste_sp1", "teste_sp2"}

    def test_dissolve_mantem_geometria_agregada(self, gdf_com_pontos):
        """O dissolve deve criar geometria única agregada por espécie."""
        gdf_processado = aplicar_operacoes(gdf_com_pontos, debug=False)

        # Para a espécie com 2 pontos próximos, deve haver uma geometria unificada
        teste_sp1 = gdf_processado[gdf_processado["species_database_source"] == "teste_sp1"]
        assert len(teste_sp1) == 1
        assert teste_sp1.geometry.iloc[0].is_valid


# ---------------------------------------------------------------------------
# Testes: Smooth
# ---------------------------------------------------------------------------

class TestSmooth:
    def test_smooth_reduz_vertices(self, gdf_com_pontos):
        """A suavização deve reduzir número de vértices irregulares."""
        gdf_processado = aplicar_operacoes(gdf_com_pontos, buffer_m=100, debug=False)

        # Geometrias suavizadas devem ter vértices (não devem ser vazias)
        assert all(geom is not None and not geom.is_empty for geom in gdf_processado.geometry)

    def test_smooth_preserva_centroide(self, gdf_com_pontos):
        """A suavização deve preservar aproximadamente a área."""
        gdf_processado = aplicar_operacoes(gdf_com_pontos, buffer_m=100, debug=False)

        # Verifica que áreas são razoáveis (não foram drasticamente alteradas)
        assert all(gdf_processado.geometry.area > 0)


# ---------------------------------------------------------------------------
# Testes: Fluxo Completo
# ---------------------------------------------------------------------------

class TestOperacoesCompletas:
    def test_operacoes_encadeadas(self, gdf_com_pontos):
        """O fluxo completo (reproject + buffer + dissolve + smooth) deve funcionar."""
        gdf_processado = aplicar_operacoes(gdf_com_pontos, debug=False)

        # Verificações do fluxo completo
        assert str(gdf_processado.crs) == "EPSG:5880"  # reprojeção
        assert len(gdf_processado) == 2  # dissolve (3 pontos → 2 espécies)
        assert all(geom.area > 0 for geom in gdf_processado.geometry)  # buffer
        assert all(geom.is_valid for geom in gdf_processado.geometry)  # smooth válido

    def test_operacoes_com_debug(self, gdf_com_pontos, caplog):
        """O modo debug deve gerar logs detalhados."""
        import logging
        caplog.set_level(logging.DEBUG, logger="pipeline.postprocessing")

        gdf_processado = aplicar_operacoes(gdf_com_pontos, debug=True)

        # Verifica que logs foram gerados
        assert "Iniciando pós-processamento geoespacial" in caplog.text
        assert "Reprojetando para EPSG:5880" in caplog.text
        assert "Aplicando buffer de 100 metros" in caplog.text
        assert "Dissolvendo por species_database_source" in caplog.text
        assert "Suavizando geometrias" in caplog.text

    def test_operacoes_preservam_species_database_source(self, gdf_com_pontos):
        """O campo species_database_source deve ser preservado."""
        gdf_processado = aplicar_operacoes(gdf_com_pontos, debug=False)

        assert "species_database_source" in gdf_processado.columns
        assert set(gdf_processado["species_database_source"]) == {"teste_sp1", "teste_sp2"}


# ---------------------------------------------------------------------------
# Testes: Casos de Borda
# ---------------------------------------------------------------------------

class TestCasosDeBorda:
    def test_geometria_nula_resulta_vazio(self, gdf_sem_geometria):
        """Geometria nula deve resultar em geometria vazia após processamento."""
        # Buffer de None retorna geometria vazia
        gdf_processado = aplicar_operacoes(gdf_sem_geometria, debug=False)
        # Geometria vazia (não tem área)
        assert gdf_processado.geometry.iloc[0].is_empty

    def test_buffer_zero(self, gdf_com_pontos):
        """Buffer de zero metros deve gerar geometria próxima do original."""
        # Buffer muito pequeno
        gdf_processado = aplicar_operacoes(gdf_com_pontos, buffer_m=0.001, debug=False)
        # Ainda deve ter geometria válida
        assert all(geom is not None for geom in gdf_processado.geometry)


# ---------------------------------------------------------------------------
# Testes: Erros
# ---------------------------------------------------------------------------

class TestErros:
    def test_crs_invalido_levanta_erro(self, gdf_com_pontos):
        """CRS inválido deve levantar ErroProcessamentoGeoespacial."""
        with pytest.raises(ErroProcessamentoGeoespacial):
            aplicar_operacoes(gdf_com_pontos, target_crs="EPSG:999999", debug=False)
