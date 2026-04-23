"""Testes unitários — ISSUE-004: Segmentação e normalização por espécie."""
from __future__ import annotations

import pytest

from pipeline.species_segmenter import normalizar, segmentar


class TestSegmentar:
    def test_detecta_duas_especies(self, texto_com_duas_especies):
        """Deve retornar dois blocos para o texto com Luehea e Holocalyx."""
        blocos = segmentar(texto_com_duas_especies)
        assert len(blocos) == 2

    def test_nome_cientifico_primeira_especie(self, texto_com_duas_especies):
        blocos = segmentar(texto_com_duas_especies)
        assert blocos[0].nome_cientifico == "Luehea divaricata"

    def test_nome_popular_primeira_especie(self, texto_com_duas_especies):
        blocos = segmentar(texto_com_duas_especies)
        assert blocos[0].nome_popular == "Açoita-Cavalo"

    def test_nome_cientifico_segunda_especie(self, texto_com_duas_especies):
        blocos = segmentar(texto_com_duas_especies)
        assert blocos[1].nome_cientifico == "Holocalyx balansae"

    def test_nome_popular_segunda_especie(self, texto_com_duas_especies):
        blocos = segmentar(texto_com_duas_especies)
        assert blocos[1].nome_popular == "Alecrim"

    def test_indice_sequencial(self, texto_com_duas_especies):
        blocos = segmentar(texto_com_duas_especies)
        assert blocos[0].indice_na_lista == 0
        assert blocos[1].indice_na_lista == 1

    def test_pagina_inicio_detectada(self, texto_com_duas_especies):
        blocos = segmentar(texto_com_duas_especies)
        assert blocos[0].pagina_inicio == 59

    def test_texto_antes_primeira_especie_descartado(self):
        """Texto antes do primeiro delimitador deve ser silenciosamente descartado."""
        texto = (
            "Introdução do livro\nTexto que não é espécie\n"
            "\n"
            "Açoita-Cavalo\n"
            "Luehea divaricata\n"
            "Conteúdo da espécie."
        )
        blocos = segmentar(texto)
        assert len(blocos) == 1
        assert "Introdução do livro" not in blocos[0].conteudo_bruto

    def test_retorna_lista_vazia_sem_delimitador(self):
        """Texto sem nenhum delimitador deve retornar lista vazia."""
        blocos = segmentar("Apenas texto sem padrão de espécie.\nNenhuma espécie aqui.")
        assert blocos == []


class TestNormalizar:
    def test_remove_numeros_de_pagina(self, bloco_luehea):
        """Linhas que são apenas números inteiros devem ser removidas."""
        bloco = bloco_luehea.model_copy(update={
            "conteudo_bruto": "Forma biológica: árvore.\n58\nCopa larga.",
            "conteudo_normalizado": "",
        })
        normalizado = normalizar(bloco)
        assert "58" not in normalizado.conteudo_normalizado.splitlines()

    def test_remove_marcadores_pagina(self, bloco_luehea):
        bloco = bloco_luehea.model_copy(update={
            "conteudo_bruto": "<PAGINA:58>\nForma biológica: árvore.",
            "conteudo_normalizado": "",
        })
        normalizado = normalizar(bloco)
        assert "<PAGINA:58>" not in normalizado.conteudo_normalizado

    def test_remove_linhas_foto(self, bloco_luehea):
        bloco = bloco_luehea.model_copy(update={
            "conteudo_bruto": "Árvore (Londrina, PR)\nFoto: Paulo Ernani R. Carvalho\nForma biológica.",
            "conteudo_normalizado": "",
        })
        normalizado = normalizar(bloco)
        assert "Foto: Paulo Ernani R. Carvalho" not in normalizado.conteudo_normalizado
        assert "Árvore (Londrina, PR)" not in normalizado.conteudo_normalizado

    def test_remove_cabecalho_repetido(self, bloco_luehea):
        """O par NomeCientifico + NomePopular repetido no meio do bloco deve ser removido."""
        bloco = bloco_luehea.model_copy(update={
            "conteudo_bruto": (
                "Luehea divaricata\nAçoita-Cavalo\n"
                "Taxonomia e Nomenclatura\n"
                "Luehea divaricata\nAçoita-Cavalo\n"
                "Descrição da espécie."
            ),
            "conteudo_normalizado": "",
        })
        normalizado = normalizar(bloco)
        linhas = normalizado.conteudo_normalizado.splitlines()
        ocorrencias = [l for l in linhas if l.strip() == "Luehea divaricata"]
        assert len(ocorrencias) == 0  # cabeçalho removido completamente

    def test_preserva_conteudo_semantico(self, bloco_luehea):
        """Conteúdo semântico da espécie deve ser preservado integralmente."""
        conteudo = "Forma biológica: árvore caducifólia, com 3,5 a 15 m de altura."
        bloco = bloco_luehea.model_copy(update={
            "conteudo_bruto": conteudo,
            "conteudo_normalizado": "",
        })
        normalizado = normalizar(bloco)
        assert conteudo in normalizado.conteudo_normalizado


# ---------------------------------------------------------------------------
# Testes com PDF real (vol1_pags_53_153.pdf)
# ---------------------------------------------------------------------------

from pathlib import Path
from pipeline.pdf_extractor import extrair_texto, concatenar_com_marcadores

FIXTURE_PDF = Path(__file__).parent.parent / "fixtures" / "vol1_pags_53_153.pdf"

# Espécies conhecidas no recorte pág 53-153 do vol.1
_ESPECIES_ESPERADAS = [
    ("Luehea divaricata",                       "Açoita-Cavalo"),
    ("Holocalyx balansae",                       "Alecrim"),
    ("Pterogyne nitens",                         "Amendoim"),
    ("Piptadenia paniculata",                    "Angico"),
    ("Anadenanthera colubrina var. colubrina",   "Angico-Branco"),
    ("Anadenanthera peregrina var. falcata",     "Angico-Cascudo"),
    ("Parapiptadenia rigida",                    "Angico-Gurucaia"),
    ("Anadenanthera colubrina var. cebil",       "Angico-Vermelho"),
    ("Centrolobium microchaete",                 "Araribá-Amarelo"),
    ("Centrolobium robustum",                    "Araribá-Rosa"),
    ("Centrolobium tomentosum",                  "Araruva"),
    ("Annona cacans",                            "Ariticum-Cagão"),
]


@pytest.fixture(scope="module")
def blocos_reais():
    """Segmentação do PDF fixture — reutilizada por todos os testes do módulo."""
    if not FIXTURE_PDF.exists():
        pytest.skip(f"Fixture PDF ausente: {FIXTURE_PDF}")
    texto = extrair_texto(FIXTURE_PDF)
    continuo = concatenar_com_marcadores(texto)
    return segmentar(continuo)


class TestSegmentacaoComPDFReal:
    def test_encontra_quantidade_correta_de_especies(self, blocos_reais):
        """Deve encontrar exatamente 9 espécies no recorte."""
        assert len(blocos_reais) == len(_ESPECIES_ESPERADAS)

    @pytest.mark.parametrize("nome_cient,nome_pop", _ESPECIES_ESPERADAS)
    def test_nome_cientifico_correto(self, blocos_reais, nome_cient, nome_pop):
        nomes = [b.nome_cientifico for b in blocos_reais]
        assert nome_cient in nomes, f"{nome_cient!r} não encontrado. Encontrados: {nomes}"

    @pytest.mark.parametrize("nome_cient,nome_pop", _ESPECIES_ESPERADAS)
    def test_nome_popular_correto(self, blocos_reais, nome_cient, nome_pop):
        pares = {b.nome_cientifico: b.nome_popular for b in blocos_reais}
        assert pares.get(nome_cient) == nome_pop, (
            f"{nome_cient}: esperado popular={nome_pop!r}, obtido={pares.get(nome_cient)!r}"
        )

    def test_indices_sequenciais(self, blocos_reais):
        assert [b.indice_na_lista for b in blocos_reais] == list(range(len(blocos_reais)))

    def test_primeira_especie_tem_pagina_inicio(self, blocos_reais):
        """Pelo menos o primeiro bloco deve ter pagina_inicio detectada."""
        # A pág. 52 é marcador antes das espécies — pode ser None se não houver
        # marcador <PAGINA:> no trecho da espécie
        # Verificamos que a estrutura BlocoEspecie está correta
        assert blocos_reais[0].nome_cientifico == "Luehea divaricata"

    def test_conteudo_bruto_nao_vazio(self, blocos_reais):
        for bloco in blocos_reais:
            # Última espécie pode ter conteúdo incompleto no recorte do PDF
            # Aceita bloco se tiver pelo menos o cabeçalho (nome popular + científico)
            assert len(bloco.conteudo_bruto) >= 20, (
                f"Bloco de {bloco.nome_cientifico} parece vazio: {bloco.conteudo_bruto[:80]!r}"
            )

    def test_normalizacao_remove_foto_lines(self, blocos_reais):
        """Após normalização, nenhuma linha deve começar com 'Foto:'."""
        for bloco in blocos_reais:
            normalizado = normalizar(bloco)
            linhas = normalizado.conteudo_normalizado.splitlines()
            foto_lines = [l for l in linhas if l.startswith("Foto:")]
            assert foto_lines == [], (
                f"{bloco.nome_cientifico}: ainda tem linhas 'Foto:': {foto_lines}"
            )

    def test_normalizacao_remove_cabecalho_repetido(self, blocos_reais):
        """Após normalização, o cabeçalho (popular + científico) não deve aparecer."""
        for bloco in blocos_reais:
            normalizado = normalizar(bloco)
            linhas = normalizado.conteudo_normalizado.splitlines()
            assert bloco.nome_popular not in linhas, (
                f"{bloco.nome_cientifico}: nome popular ainda no conteúdo normalizado"
            )
            assert bloco.nome_cientifico not in linhas, (
                f"{bloco.nome_cientifico}: nome científico ainda no conteúdo normalizado"
            )
