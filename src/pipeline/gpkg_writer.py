"""Módulo de correspondência e escrita no GeoPackage."""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import geopandas as gpd
from rapidfuzz import process as fuzz_process

from pipeline.exceptions import ErroCarregamentoGPKG, ErroExportacaoGPKG
from pipeline.models import AtributosEspecie

# Colunas de atributos que o módulo pode atualizar (exclui geometry e metadados)
# _COLUNAS_ATRIBUTOS = [
#     "porte_e_altura",
#     "formato_da_copa",
#     "sistema_radicular",
#     "permanencia_das_folhas",
#     "ritmo_de_desenvolvimento",
#     "contem_bifurcacao_altura",
#     "floracao_periodo_e_cor",
#     "frutificacao_tamanho",
#     "toxicidade_periculosidade",
#     "species_database_source",
# ]
_COLUNAS_ATRIBUTOS = [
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

_FUZZY_THRESHOLD = 75  # score mínimo para aceitar correspondência fuzzy


def carregar_gpkg(gpkg_path: Path) -> gpd.GeoDataFrame:
    """Carrega o GeoPackage em memória e valida colunas mínimas."""
    if not gpkg_path.exists():
        raise ErroCarregamentoGPKG(f"GPKG não encontrado: {gpkg_path}")
    try:
        gdf = gpd.read_file(gpkg_path)
    except Exception as exc:
        raise ErroCarregamentoGPKG(f"Erro ao carregar GPKG '{gpkg_path}': {exc}") from exc

    if "species_database_source" not in gdf.columns:
        raise ErroCarregamentoGPKG(
            f"Coluna 'species_database_source' ausente no GPKG '{gpkg_path}'. "
            "Verifique se o arquivo correto foi fornecido."
        )
    return gdf


def localizar_registro(
    gdf: gpd.GeoDataFrame,
    nome_cientifico: str,
    nome_popular: str = "",
) -> list[int]:
    """
    Localiza os índices de todos os registros no GeoDataFrame que correspondem à espécie.

    Estratégias (em ordem de prioridade):
      1. Chave canônica exata: para_chave_gpkg(popular, científico) == campo
      2. Substring do nome científico normalizado dentro do campo
      3. Fuzzy matching da chave canônica contra todos os campos (score ≥ 85)

    Retorna uma lista de inteiros (pode ser vazia).
    """
    chave = para_chave_gpkg(nome_popular, nome_cientifico)
    cient_norm = _normalizar_simples(nome_cientifico)
    indices_encontrados: set[int] = set()

    # Estratégia 1: chave canônica exata
    # Buscamos todos os valores que batem com a chave
    for idx, valor in gdf["species_database_source"].items():
        if valor and _normalizar_simples(str(valor)) == chave:
            indices_encontrados.add(int(idx))

    if indices_encontrados:
        return sorted(list(indices_encontrados))

    # Estratégia 2: nome científico normalizado como substring
    for idx, valor in gdf["species_database_source"].items():
        if valor and cient_norm in _normalizar_simples(str(valor)):
            indices_encontrados.add(int(idx))

    if indices_encontrados:
        return sorted(list(indices_encontrados))

    # Estratégia 3: fuzzy da chave canônica contra chaves canônicas dos campos
    # Nota: extractOne retorna apenas a melhor correspondência.
    # Se houver múltiplas ocorrências com o MESMO valor no GPKG, pegamos todas.
    opcoes = {
        idx: para_chave_gpkg_from_field(str(valor))
        for idx, valor in gdf["species_database_source"].items()
        if valor
    }

    if not opcoes:
        return []

    resultado = fuzz_process.extractOne(
        chave,
        opcoes,
        score_cutoff=_FUZZY_THRESHOLD,
    )

    if resultado is not None:
        _match, _score, idx_referencia = resultado
        # Uma vez que temos a melhor correspondência, pegamos todas as linhas
        # que possuem exatamente esse valor no species_database_source
        valor_original = gdf.at[idx_referencia, "species_database_source"]
        for idx, valor in gdf["species_database_source"].items():
            if valor == valor_original:
                indices_encontrados.add(int(idx))

    return sorted(list(indices_encontrados))


def atualizar_registro(
    gdf: gpd.GeoDataFrame, indices: list[int], atributos: AtributosEspecie
) -> None:
    """
    Atualiza os campos de todos os registros identificados no GeoDataFrame.
    Regra de não-regressão: campos já preenchidos no GPKG NÃO são sobrescritos
    por valores None vindos da LLM.
    """
    if not indices:
        return

    dados = atributos.flatten()

    for campo, valor in dados.items():
        if campo not in gdf.columns:
            continue
        if valor is None:
            # Não sobrescrever valor existente com None
            continue

        # Atualiza todas as ocorrências em lote
        gdf.loc[indices, campo] = valor


def exportar_gpkg(gdf: gpd.GeoDataFrame, output_path: Path) -> None:
    """Salva o GeoDataFrame enriquecido como novo arquivo GPKG."""
    if output_path.exists():
        # Segurança: nunca deve ser o mesmo arquivo de entrada
        # (validação real feita pelo orquestrador)
        pass
    try:
        gdf.to_file(output_path, driver="GPKG")
    except Exception as exc:
        raise ErroExportacaoGPKG(
            f"Erro ao exportar GPKG para '{output_path}': {exc}"
        ) from exc


# ---------------------------------------------------------------------------
# Funções públicas de conversão de chave (usadas também pelo llm_extractor)
# ---------------------------------------------------------------------------

def para_chave_gpkg(nome_popular: str, nome_cientifico: str) -> str:
    """
    Gera a chave canônica snake_case usada no campo species_database_source do GPKG.

    Exemplos:
      ("Açoita-Cavalo", "Luehea divaricata")   → "acoita_cavalo_luehea_divaricata"
      ("Alecrim",       "Holocalyx balansae")   → "alecrim_holocalyx_balansae"
      ("Angico-Cascudo","Anadenanthera peregrina var. falcata")
                                               → "angico_cascudo_anadenanthera_peregrina_var._falcata"
    """
    parte_pop = _texto_para_snake(nome_popular)
    parte_cient = _cientifico_para_snake(nome_cientifico)
    if parte_pop and parte_cient:
        return f"{parte_pop}_{parte_cient}"
    return parte_pop or parte_cient


def para_chave_gpkg_from_field(valor: str) -> str:
    """
    Normaliza um valor do campo species_database_source para snake_case canônico,
    independente do formato original (snake_puro ou legado com parênteses/hífens).

    Exemplos de entrada e saída:
      'acoita_cavalo_luehea_divaricata'              → inalterado
      'angico-cascudo (Anadenanthera peregrina var. falcata)'
                                                     → 'angico_cascudo_anadenanthera_peregrina_var._falcata'
    """
    # Remove vírgulas soltas e espaços extras
    valor = valor.strip().rstrip(",")

    # Detecta formato legado: "nome-popular (Nome Cientifico)"
    m = re.match(r"^([^(]+)\(([^)]+)\)\s*$", valor)
    if m:
        popular_raw = m.group(1).strip()
        cient_raw = m.group(2).strip()
        return para_chave_gpkg(popular_raw, cient_raw)

    # Já está em snake_case — apenas normaliza
    return _normalizar_simples(valor)


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------

def _texto_para_snake(texto: str) -> str:
    """
    Converte texto livre para snake_case sem acentos.
    Ex: "Açoita-Cavalo" → "acoita_cavalo"
    Ex: "Angico-Cascudo" → "angico_cascudo"
    """
    sem_acento = _remover_acentos(texto.lower())
    # Troca hífens e espaços por underscore
    resultado = re.sub(r"[\s\-]+", "_", sem_acento)
    # Remove caracteres especiais exceto underscores, letras e dígitos
    resultado = re.sub(r"[^\w]", "", resultado)
    return resultado.strip("_")


def _cientifico_para_snake(nome: str) -> str:
    """
    Converte nome científico para snake_case preservando o ponto de 'var.' e 'subsp.'.
    Ex: "Luehea divaricata"                      → "luehea_divaricata"
    Ex: "Anadenanthera peregrina var. falcata"   → "anadenanthera_peregrina_var._falcata"
    Ex: "Luehea divaricata Mart."                → "luehea_divaricata"  (autor removido)
    """
    sem_acento = _remover_acentos(nome.lower().strip())
    tokens = sem_acento.split()
    resultado: list[str] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in ("var.", "subsp.", "f."):
            # Preserva o token da categoria + próximo epíteto
            resultado.append(tok)
            i += 1
            if i < len(tokens):
                resultado.append(tokens[i])
                i += 1
        elif re.match(r"^[a-z][a-z.]*\.$", tok) and len(tok) <= 6:
            # Token de autoria (ex: mart., zucc.) — descarta
            i += 1
        else:
            resultado.append(tok)
            i += 1
    # Junta com underscore (tok "var." já inclui ponto)
    return "_".join(resultado)


def _remover_acentos(texto: str) -> str:
    nfd = unicodedata.normalize("NFD", texto)
    return "".join(c for c in nfd if unicodedata.category(c) != "Mn")


def _normalizar_simples(texto: str) -> str:
    """Lowercase + remove acentos + strip."""
    return _remover_acentos(texto.lower()).strip()
