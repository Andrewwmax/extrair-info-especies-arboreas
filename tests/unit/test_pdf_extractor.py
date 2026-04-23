"""Testes unitários — ISSUE-003: Módulo de extração de texto do PDF."""
from __future__ import annotations

from pathlib import Path

import pytest

from pipeline.exceptions import ErroExtracaoPDF
from pipeline.models import PaginaBruta, TextoBruto
from pipeline.pdf_extractor import concatenar_com_marcadores, extrair_texto

FIXTURE_PDF = Path(__file__).parent.parent / "fixtures" / "vol1_pags_53_153.pdf"
_PDF_FAKE = Path("/tmp/nao_existe.pdf")


# ---------------------------------------------------------------------------
# Testes com PDF falso / sem arquivo
# ---------------------------------------------------------------------------

class TestExtrairTextoErros:
    def test_levanta_erro_para_pdf_inexistente(self):
        """PDF inexistente deve levantar ErroExtracaoPDF (não FileNotFoundError genérico)."""
        with pytest.raises(ErroExtracaoPDF):
            extrair_texto(_PDF_FAKE)


# ---------------------------------------------------------------------------
# Testes com PDF real (101 páginas, vol. 1 pág 53-153)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def texto_real() -> TextoBruto:
    """Cache do TextoBruto extraído do PDF fixture — reutilizado em todos os testes do módulo."""
    if not FIXTURE_PDF.exists():
        pytest.skip(f"Fixture PDF ausente: {FIXTURE_PDF}")
    return extrair_texto(FIXTURE_PDF)


@pytest.fixture(scope="module")
def texto_continuo_real(texto_real) -> str:
    return concatenar_com_marcadores(texto_real)


class TestExtrairTextoComPDFReal:
    def test_retorna_instancia_texto_bruto(self, texto_real):
        assert isinstance(texto_real, TextoBruto)

    def test_total_paginas_correto(self, texto_real):
        """PDF de 101 páginas deve retornar exatamente 101 páginas."""
        assert texto_real.total_paginas == 101

    def test_pdf_path_preservado(self, texto_real):
        assert texto_real.pdf_path == FIXTURE_PDF

    def test_paginas_sao_paginas_brutas(self, texto_real):
        assert all(isinstance(p, PaginaBruta) for p in texto_real.paginas)
        assert len(texto_real.paginas) == texto_real.total_paginas

    def test_pelo_menos_uma_pagina_com_numero_livro(self, texto_real):
        """Pelo menos 1 página deve ter numero_pagina_livro detectado."""
        com_numero = [p for p in texto_real.paginas if p.numero_pagina_livro is not None]
        assert len(com_numero) >= 1

    def test_paginas_vazias_tem_conteudo_vazio(self, texto_real):
        """Páginas de foto (sem texto) devem ter conteudo == '' e numero_pagina_livro == None."""
        vazias = [p for p in texto_real.paginas if not p.conteudo.strip()]
        # O PDF tem páginas de fotos sem texto
        assert all(p.numero_pagina_livro is None for p in vazias)

    def test_conteudo_contem_texto_luehea(self, texto_real):
        """O texto extraído deve conter o nome da primeira espécie do recorte."""
        todo_texto = " ".join(p.conteudo for p in texto_real.paginas)
        assert "Luehea divaricata" in todo_texto

    def test_conteudo_contem_texto_holocalyx(self, texto_real):
        """O texto extraído deve conter a segunda espécie."""
        todo_texto = " ".join(p.conteudo for p in texto_real.paginas)
        assert "Holocalyx balansae" in todo_texto

    def test_numero_paginas_sequencial(self, texto_real):
        """O campo numero_pagina deve ser sequencial de 1 a N."""
        numeros = [p.numero_pagina for p in texto_real.paginas]
        assert numeros == list(range(1, texto_real.total_paginas + 1))


class TestConcatenarComMarcadoresComPDFReal:
    def test_retorna_string_nao_vazia(self, texto_continuo_real):
        assert isinstance(texto_continuo_real, str)
        assert len(texto_continuo_real) > 0

    def test_paginas_sem_numero_nao_geram_marcador(self, tmp_path):
        """Páginas sem numero_pagina_livro não devem gerar marcador <PAGINA:N>."""
        texto = TextoBruto(
            paginas=[
                PaginaBruta(numero_pagina=1, numero_pagina_livro=None, conteudo="Sem número"),
            ],
            total_paginas=1,
            pdf_path=tmp_path / "livro.pdf",
        )
        resultado = concatenar_com_marcadores(texto)
        assert "<PAGINA:" not in resultado
        assert "Sem número" in resultado

    def test_gera_marcadores_pagina(self, tmp_path):
        """Texto concatenado deve conter <PAGINA:N> para cada página numerada."""
        texto = TextoBruto(
            paginas=[
                PaginaBruta(numero_pagina=1, numero_pagina_livro=58, conteudo="Conteúdo 58"),
                PaginaBruta(numero_pagina=2, numero_pagina_livro=59, conteudo="Conteúdo 59"),
                PaginaBruta(numero_pagina=3, numero_pagina_livro=None, conteudo="Sem número"),
            ],
            total_paginas=3,
            pdf_path=tmp_path / "livro.pdf",
        )
        resultado = concatenar_com_marcadores(texto)
        assert "<PAGINA:58>" in resultado
        assert "<PAGINA:59>" in resultado
        assert "Conteúdo 58" in resultado

    def test_texto_continuo_contem_especies(self, texto_continuo_real):
        """Texto concatenado deve conter nomes das espécies."""
        assert "Luehea divaricata" in texto_continuo_real
        assert "Açoita-Cavalo" in texto_continuo_real

    def test_numero_pagina_livro_detectado_na_primeira_linha(self, texto_real):
        """
        A página PDF 2 da fixture é a única que começa com inteiro isolado ('52').
        Verifica que numero_pagina_livro == 52 para essa página.
        """
        pagina_dois = texto_real.paginas[1]  # índice 1 = página PDF 2
        assert pagina_dois.numero_pagina_livro == 52
