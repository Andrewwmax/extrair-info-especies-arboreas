# ISSUE-003 — Módulo de Extração de Texto do PDF

> **Spec:** SPEC-02  
> **Dependências:** ISSUE-001, ISSUE-002  
> **Prioridade:** 🔴 Alta

---

## Do que se trata

Implementação do módulo `pipeline.pdf_extractor` responsável por abrir um arquivo PDF nativo e extrair o conteúdo textual página a página, detectando o número de página impresso no livro e construindo o objeto `TextoBruto`.

---

## Tarefas

- [ ] Implementar função `extrair_texto(pdf_path: Path) -> TextoBruto`
- [ ] Para cada página do PDF:
  - Extrair texto com `pdfplumber` preservando quebras de linha
  - Detectar número de página do livro: primeira linha não-vazia, se for inteiro isolado
  - Construir `PaginaBruta`
- [ ] Implementar função `concatenar_com_marcadores(texto: TextoBruto) -> str`
  - Gera string com `<PAGINA:N>` antes de cada página
- [ ] Implementar exceção customizada `ErroExtracaoPDF`
- [ ] Tratar PDFs protegidos por senha (capturar exceção de pdfplumber e relançar como `ErroExtracaoPDF`)

---

## Cenários de Falha a Mitigar

- PDF corrompido / não legível → lançar `ErroExtracaoPDF` com caminho e motivo
- PDF com páginas sem texto (ex: página de foto inteira) → `conteudo = ""`, `numero_pagina_livro = None`
- Número de página ambíguo (ex: número no meio do texto) → só considerar o número se estiver **na primeira linha não-vazia** da página

---

## Critérios de Aceite

- ✅ `extrair_texto("livro.pdf")` retorna `TextoBruto` com `total_paginas > 0`
- ✅ Páginas com número de livro detectado têm `numero_pagina_livro` preenchido
- ✅ `concatenar_com_marcadores(texto)` produz string com `<PAGINA:58>` para cada página numerada
- ✅ PDF inválido levanta `ErroExtracaoPDF` (não `Exception` genérica)
