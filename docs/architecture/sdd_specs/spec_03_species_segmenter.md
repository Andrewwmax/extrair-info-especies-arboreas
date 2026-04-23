# SPEC-03 — Módulo de Segmentação e Normalização por Espécie

> **FRs Cobertos:** FR-03, FR-04  
> **Módulo:** `pipeline.species_segmenter`

---

## 1. Responsabilidade

Este módulo recebe o `TextoBruto` (ou texto contínuo com marcadores `<PAGINA:N>`) e o transforma em uma **lista ordenada de `BlocoEspecie`**, onde cada bloco representa o conteúdo textual completo e normalizado de uma única espécie.

---

## 2. Entidades

### `BlocoEspecie`

| Campo | Tipo | Descrição |
|---|---|---|
| `nome_cientifico` | string | Ex: `"Luehea divaricata"` |
| `nome_popular` | string | Ex: `"Açoita-Cavalo"` |
| `pagina_inicio` | inteiro ou nulo | Número de página do livro onde a espécie começa |
| `pagina_fim` | inteiro ou nulo | Número de página do livro onde a espécie termina |
| `conteudo_bruto` | string | Texto completo do bloco antes da normalização |
| `conteudo_normalizado` | string | Texto limpo, pronto para envio à LLM |
| `indice_na_lista` | inteiro | Posição da espécie na sequência do livro (0-indexed) |

---

## 3. Algoritmo de Segmentação (FR-03)

### 3.1. Padrão de Delimitador de Espécie

Um delimitador de início de espécie é detectado quando as seguintes condições são atendidas sequencialmente no texto:

1. Duas ou mais linhas consecutivas **em branco** (apenas `\n`).
2. Uma linha com **nome científico**: contém exatamente duas palavras, a primeira com letra maiúscula e a segunda em minúscula (padrão binomial: `Palavra palavra`). Pode conter um terceiro token de autor (ex: `Martius`).
3. A linha imediatamente seguinte contém o **nome popular**: uma ou mais palavras, não numéricas, sem padrão de subtítulo técnico (não termina com `:`, não é exclusivamente numérica).

```
PADRÃO:
  \n\n
  <NomeCientifico>     ← regex: ^[A-Z][a-záàâãéèêíïóôõúçñ]+ [a-záàâãéèêíïóôõúçñ]+
  <NomePopular>        ← regex: ^[A-ZÀ-Ú][a-záàâãéèêíïóôõúçñA-ZÀ-Ú\-\s]+$
```

### 3.2. Algoritmo

```
ENTRADA: texto_continuo (string com marcadores <PAGINA:N>)

1. Encontrar todas as posições de delimitadores de espécie no texto.
2. PARA CADA par (posição_i, posição_i+1):
     a. Extrair conteudo_bruto = texto entre posição_i e posição_i+1.
     b. Extrair nome_cientifico e nome_popular do delimitador.
     c. Determinar pagina_inicio e pagina_fim via marcadores <PAGINA:N> no trecho.
     d. Criar BlocoEspecie com conteudo_bruto.
3. O último bloco termina no fim do texto.

SAÍDA: Lista<BlocoEspecie> (com conteudo_bruto preenchido, conteudo_normalizado ainda vazio)
```

---

## 4. Algoritmo de Normalização (FR-04)

Após a segmentação, cada `BlocoEspecie.conteudo_bruto` é normalizado para gerar `conteudo_normalizado`:

### Remoções obrigatórias

| Tipo de linha | Critério de detecção | Exemplo |
|---|---|---|
| Marcador de página do livro | Linha inteira é um número inteiro isolado | `"58"`, `"63"` |
| Marcadores `<PAGINA:N>` | Linha começa com `<PAGINA:` | `<PAGINA:58>` |
| Linha de crédito fotográfico | Linha começa com `"Foto:"` | `"Foto: Paulo Ernani R. Carvalho"` |
| Linha de descrição de imagem | Linha é seguida por linha `"Foto:"` | `"Árvore (Londrina, PR)"` |
| Cabeçalho repetido de espécie | Repetição do par `NomeCientifico\nNomePopular` dentro do bloco | Ocorre no início de cada página do livro |

### Normalizações adicionais

- Recolher múltiplas linhas em branco consecutivas para no máximo uma linha em branco.
- Remover espaços à esquerda e à direita de cada linha.
- Não remover, alterar ou reordenar conteúdo semântico.

---

## 5. Contrato da Interface

### Entrada
```
Segmentar(texto_continuo: string) → Lista<BlocoEspecie>
```

### Saída em caso de nenhuma espécie detectada
Se nenhum delimitador for encontrado, o módulo deve retornar lista vazia e registrar um aviso `AVISO_SEM_ESPECIES`. O orquestrador decide se encerra ou continua.

---

## 6. Casos Especiais

| Caso | Tratamento |
|---|---|
| Espécie com nome científico de três palavras (ex: `Luehea divaricata Mart.`) | Aceitar como válido se a terceira palavra é abreviatura com ponto ou nome próprio capitalizado |
| Nome popular com hífen (ex: `Açoita-Cavalo`) | Aceitar como válido — hífens são permitidos |
| Bloco sem seção "Espécies Afins" | Não é requisito para terminar o bloco — o delimitador é sempre o início da próxima espécie |
| Texto inicial do PDF antes da primeira espécie | Não é um bloco de espécie — descartado silenciosamente |

---

## 7. Invariantes

- A ordem dos blocos preserva a ordem de aparição no PDF.
- `BlocoEspecie.nome_cientifico` nunca é nulo nem vazio.
- O `conteudo_normalizado` não contém marcadores de página nem créditos fotográficos.
- A normalização nunca altera o conteúdo semântico do texto.
