"""Testes de integração multivolume — Validação dos recortes reais (Vols 1 a 5)."""
from __future__ import annotations

from pathlib import Path
import pytest

from pipeline.pdf_extractor import extrair_texto, concatenar_com_marcadores
from pipeline.species_segmenter import segmentar

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"

# Dados baseados na inspeção real dos recortes fornecidos
# Ordem: (Científico, Popular)
_ESPERADOS_VOL1 = [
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

_ESPERADOS_VOL2 = [
    ("Luehea candicans", "Açoita-Cavalo"),
    ("Chrysophyllum gonocarpum", "Aguaí-da-Serra"),
    ("Schefflera angustissimum", "Aipim-Brabo"),
    ("Protium heptaphyllum", "Almecegueira"),
    ("Samanea tubulosa", "Bordão-de-Velho"),
    ("Lithrea molleoides", "Bugreiro"),
    ("Myroxylon peruiferum", "Cabriúva-Vermelha"),
    ("Casearia sylvestris", "Cafezeiro-do-Mato"),
    ("Spondias mombin", "Cajá-da-Mata"),
    ("Ocotea pulchella", "Canela-do-Brejo"),
    ("Cryptocarya aschersoniana", "Canela-Fogo"),
    ("Nectandra megapotamica", "Canela-Imbuia"),
]

_ESPERADOS_VOL3 = [
    ("Andira anthelmia", "Angelim-Lombriga"),
    ("Leucochloron incuriale", "Angico-Rajado"),
    ("Rollinia sylvatica", "Ariticum-da-Mata"),
    ("Schinopsis brasiliensis", "Braúna-do-Sertão"),
    ("Helietta apiculata", "Canela-de-Veado"),
    ("Ocotea corymbosa", "Canela-Fedorenta"),
    ("Nectandra membranacea", "Canelão"),
    ("Escallonia bifida", "Canudo-de-Pito"),
    ("Aralia warmingiana", "Carobão"),
    ("Ocotea pulchella", "Carvalho-do-Cerrado"),
    ("Roupala montana", "Carvalho-do-Cerrado"),
    ("Drimys brasiliensis", "Cataia"),
]

_ESPERADOS_VOL4 = [
    ("Trattinnickia rhoifolia", "Amesclão"),
    ("Andira fraxinifolia", "Angelim-Doce"),
    ("Cordia superba", "Babosa-Branca"),
    ("Melanoxylon brauna", "Braúna-Preta"),
    ("Symphonia globulifera", "Bulandi"),
    ("Trithrinax brasiliensis", "Buriti-Palito"),
    ("Nectandra grandiflora", "Caneleira"),
    ("Terminalia argentea", "Capitão-do-Campo"),
    ("Tabebuia aurea", "Caraúba"),
    ("Ocotea pulchella", "Carvalho-da-Serra"),
    ("Euplassa cantareirae", "Carvalho-da-Serra"),
    ("Senna spectabilis var. excelsa", "Cássia-do-Nordeste"),
]

_ESPERADOS_VOL5 = [
    ("Luehea paniculata", "Açoita-Cavalo"),
    ("Protium kleinii", "Almíscar"),
    ("Buchenavia tetraphylla", "Amarelão"),
    ("Carapa guianensis", "Andiroba"),
    ("Tachigali rugosa", "Angá-Ferro"),
    ("Andira surinamensis", "Angelim"),
    ("Annona rugulosa", "Ariticum-de-Porco"),
    ("Garcinia gardneriana", "Bacupari"),
    ("Posoqueria latifolia", "Baga-de-Macaco"),
    ("Ocotea pulchella", "Bom-Nome"),
    ("Maytenus rigida", "Bom-Nome"),
]


@pytest.mark.parametrize("vol_num, esperados", [
    (1, _ESPERADOS_VOL1),
    (2, _ESPERADOS_VOL2),
    (3, _ESPERADOS_VOL3),
    (4, _ESPERADOS_VOL4),
    (5, _ESPERADOS_VOL5),
])
def test_segmentacao_vol_especifico(vol_num, esperados):
    """Valida se o segmentador identifica corretamente as espécies em cada volume."""
    suffix = "53_153" if vol_num == 1 else "53_148"
    pdf_path = FIXTURES_DIR / f"vol{vol_num}_pags_{suffix}.pdf"
    
    if not pdf_path.exists():
        pytest.skip(f"Fixture não encontrada: {pdf_path}")

    # Extração e segmentação
    texto = extrair_texto(pdf_path)
    continuo = concatenar_com_marcadores(texto)
    blocos = segmentar(continuo)

    # Validação quantitativa
    assert len(blocos) == len(esperados), f"Vol {vol_num} deveria ter {len(esperados)} espécies, encontrou {len(blocos)}"

    # Validação qualitativa (nomes científicos e populares)
    encontrados = [(b.nome_cientifico, b.nome_popular) for b in blocos]
    for exp_cient, exp_pop in esperados:
        assert (exp_cient, exp_pop) in encontrados, f"Espécie {(exp_cient, exp_pop)} ausente no Vol {vol_num}"
