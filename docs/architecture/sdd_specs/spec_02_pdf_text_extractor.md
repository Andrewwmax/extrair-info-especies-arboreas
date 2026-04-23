# SPEC-02 — Módulo de Extração de Texto do PDF

> **FRs Cobertos:** FR-02  
> **Módulo:** `pipeline.pdf_extractor`

---

## 1. Responsabilidade

Este módulo é responsável por **ler um arquivo PDF nativo** e extrair seu conteúdo textual completo, preservando a estrutura de páginas e os marcadores numéricos de página como âncoras para o módulo de segmentação.

---

## 2. Entidade Produzida

### `TextoBruto`

| Campo | Tipo | Descrição |
|---|---|---|
| `paginas` | Lista de `PaginaBruta` | Uma entrada por página do PDF |
| `total_paginas` | inteiro | Número total de páginas processadas |
| `pdf_path` | caminho | Caminho do arquivo de origem |

### `PaginaBruta`

| Campo | Tipo | Descrição |
|---|---|---|
| `numero_pagina` | inteiro | Número ordinal da página (1-indexed) |
| `numero_pagina_livro` | inteiro ou nulo | Número de página conforme impresso no livro (extraído do topo do texto, se presente) |
| `conteudo` | string | Texto extraído da página, com quebras de linha preservadas |

---

## 3. Fluxo de Extração

```
ENTRADA: pdf_path (caminho para arquivo .pdf)

PARA CADA página do PDF (em ordem):
  1. Extrair texto bruto da página preservando quebras de linha.
  2. Tentar detectar o número de página impresso no livro:
       - A primeira linha não-vazia da página, se for um número inteiro isolado,
         é considerada o número de página do livro (ex: "58", "59").
       - Caso contrário, número_pagina_livro = null.
  3. Criar PaginaBruta e adicioná-la à lista.

SAÍDA: TextoBruto
```

---

## 4. Contrato da Interface

### Entrada

```
ExtrairTexto(pdf_path: Caminho) → TextoBruto
```

### Saída em caso de erro

Se o arquivo não puder ser lido (corrompido, protegido por senha, etc.), o módulo deve lançar um erro do tipo `ErroExtracaoPDF` com a mensagem descritiva. O orquestrador captura esse erro e encerra com código 2.

---

## 5. Concatenação para Downstream

Ao entregar o texto ao módulo de segmentação (SPEC-03), os módulos devem compor a representação como **texto contínuo com marcadores de página**:

```
<PAGINA:58>
...conteúdo da página 58...
<PAGINA:59>
...conteúdo da página 59...
```

Esse formato permite que o segmentador use os marcadores como âncoras opcionais além dos padrões de dois `\n\n`.

---

## 6. Invariantes

- A ordem das páginas é preservada exatamente como no PDF.
- O texto é extraído sem modificação de conteúdo (sem remoção de stopwords ou normalização nesta etapa).
- O módulo não tem conhecimento de espécies ou delimitadores — apenas extrai texto.
