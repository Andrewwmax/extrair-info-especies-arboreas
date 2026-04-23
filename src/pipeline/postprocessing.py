"""Módulo de pós-processamento geoespacial."""
from __future__ import annotations

import logging
from typing import Any

import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon, GeometryCollection

from pipeline.exceptions import ErroProcessamentoGeoespacial

logger = logging.getLogger(__name__)

# Parâmetros de suavização do QGIS script
_SMOOTH_ITERATIONS = 5
_SMOOTH_OFFSET = 0.25


def aplicar_operacoes(
    gdf: gpd.GeoDataFrame,
    target_crs: str = "EPSG:5880",
    buffer_m: float = 100,
    debug: bool = False,
) -> gpd.GeoDataFrame:
    """
    Aplica operações geoespaciais encadeadas: reprojeção → buffer → dissolve → smooth.

    A ordem das operações é fixa e não pode ser alterada:
      1. Reprojeção para CRS alvo (default: EPSG:5880 - SIRGAS 2000)
      2. Buffer ao redor de cada ponto (default: 100m)
      3. Dissolve agregando por species_database_source
      4. Suavização de geometrias (Chaikin smoothing)

    Args:
        gdf: GeoDataFrame com geometrias (geralmente pontos)
        target_crs: CRS alvo para reprojeção
        buffer_m: Largura do buffer em metros
        debug: Ativa logs detalhados

    Returns:
        GeoDataFrame processado com geometrias suavizadas

    Raises:
        ErroProcessamentoGeoespacial: Se qualquer operação falhar
    """
    if debug:
        logger.info("Iniciando pós-processamento geoespacial")
        logger.info("  CRS alvo: %s", target_crs)
        logger.info("  Buffer: %s metros", buffer_m)
        logger.info("  Features de entrada: %d", len(gdf))

    # 1. Reprojeção
    if debug:
        logger.debug("  [1/4] Reprojetando para %s...", target_crs)
    try:
        gdf = gdf.to_crs(target_crs)
        if debug:
            logger.debug("      CRS atual: %s", gdf.crs)
    except Exception as exc:
        raise ErroProcessamentoGeoespacial(f"Falha na reprojeção: {exc}") from exc

    # 2. Buffer
    if debug:
        logger.debug("  [2/4] Aplicando buffer de %s metros...", buffer_m)
    try:
        gdf["geometry"] = gdf.geometry.buffer(buffer_m)
        if debug:
            logger.debug("      Geometrias após buffer: %s", gdf.geometry.type.unique())
    except Exception as exc:
        raise ErroProcessamentoGeoespacial(f"Falha no buffer: {exc}") from exc

    # 3. Dissolve (por species_database_source)
    if debug:
        logger.debug("  [3/4] Dissolvendo por species_database_source...")
    try:
        gdf = gdf.dissolve(by="species_database_source", as_index=False)
        if debug:
            logger.debug("      Features após dissolve: %d", len(gdf))
    except Exception as exc:
        raise ErroProcessamentoGeoespacial(f"Falha no dissolve: {exc}") from exc

    # 4. Smooth (Chaikin smoothing)
    if debug:
        logger.debug("  [4/4] Suavizando geometrias (%d iterações)...", _SMOOTH_ITERATIONS)
    try:
        gdf["geometry"] = gdf.geometry.apply(_suavizar_geometria)
        if debug:
            logger.debug("      Geometrias após smooth: %s", gdf.geometry.type.unique())
    except Exception as exc:
        raise ErroProcessamentoGeoespacial(f"Falha na suavização: {exc}") from exc

    if debug:
        logger.info("Pós-processamento concluído com sucesso")
        logger.info("  Features de saída: %d", len(gdf))
        logger.info("  CRS de saída: %s", gdf.crs)

    return gdf


def _suavizar_geometria(geom: Any) -> Any:
    """
    Aplica Chaikin smoothing a uma geometria.

    Algoritmo simplificado baseado em subdivisção recursiva:
    - Cada segmento é subdividido em 4 segmentos
    - Pontos intermediários são deslocados 25% do offset original

    Args:
        geom: Geometria shapely (Polygon, MultiPolygon, etc.)

    Returns:
        Geometria suavizada do mesmo tipo
    """
    if geom is None or geom.is_empty:
        return geom

    # Para MultiPolygon, aplica recursivamente a cada Polygon
    if isinstance(geom, MultiPolygon):
        polys = [_suavizar_geometria(g) for g in geom.geoms]
        return MultiPolygon(polys)

    # Para Polygon, aplica Chaikin smoothing
    if isinstance(geom, Polygon):
        coords = list(geom.exterior.coords)

        # Chaikin smoothing simplificado (itera N vezes)
        for _ in range(_SMOOTH_ITERATIONS):
            coords = _chaikin_subdivide(coords)

        # Reconstrói o Polygon com as coordenadas suavizadas
        # Mantém os interiores se houver
        if geom.interiors:
            # Suaviza também os interiores (simples)
            interiors = []
            for interior in geom.interiors:
                interior_coords = list(interior.coords)
                for _ in range(_SMOOTH_ITERATIONS):
                    interior_coords = _chaikin_subdivide(interior_coords)
                interiors.append(interior_coords)
            return Polygon(coords, holes=interiors)
        return Polygon(coords)

    # Para outros tipos, retorna inalterado
    return geom


def _chaikin_subdivide(coords: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """
    Subdivide uma sequência de coordenadas usando o algoritmo de Chaikin.

    Para cada segmento (p0, p1), cria 4 novos pontos:
      - q0 = p0 (não altera início)
      - q1 = p0 + offset * 0.25 (25% do caminho em direção a p1)
      - q2 = p0 + offset * 0.75 (75% do caminho em direção a p1)
      - q3 = p1 (próximo ponto original)

    Args:
        coords: Lista de tuplas (x, y) representando coordenadas

    Returns:
        Lista de coordenadas subdividida e suavizada
    """
    if len(coords) < 3:
        return coords

    new_coords = []

    # Mantém o primeiro ponto
    new_coords.append(coords[0])

    # Subdivide cada segmento
    for i in range(len(coords) - 1):
        p0 = coords[i]
        p1 = coords[i + 1]

        q1 = (
            p0[0] + _SMOOTH_OFFSET * (p1[0] - p0[0]),
            p0[1] + _SMOOTH_OFFSET * (p1[1] - p0[1]),
        )
        q2 = (
            p0[0] + (1 - _SMOOTH_OFFSET) * (p1[0] - p0[0]),
            p0[1] + (1 - _SMOOTH_OFFSET) * (p1[1] - p0[1]),
        )

        new_coords.append(q1)
        new_coords.append(q2)

    # Mantém o último ponto (que fecha o loop para Polygons)
    new_coords.append(coords[-1])

    return new_coords
