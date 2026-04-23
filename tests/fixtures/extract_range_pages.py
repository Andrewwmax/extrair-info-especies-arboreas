import pypdf

SRC = 'docs/knowledge/Especies-Arboreas-Brasileiras-vol-5red.pdf'
DST = 'tests/fixtures/vol5_pags_53_148.pdf'

reader = pypdf.PdfReader(SRC)
total = len(reader.pages)
print(f'Total de páginas no PDF: {total}')

# Páginas 53-153 (1-indexed) → índices 52-152 (0-indexed)
writer = pypdf.PdfWriter()
for idx in range(52, 149):  # 101 páginas
    writer.add_page(reader.pages[idx])

with open(DST, 'wb') as f:
    writer.write(f)

import os
size_mb = os.path.getsize(DST) / 1024 / 1024
print(f'Fixture criada: {DST} ({size_mb:.1f} MB, {len(writer.pages)} páginas)')
