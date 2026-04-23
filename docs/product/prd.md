# PRD — Extrator de Informações de Espécies Arbóreas

> **Versão:** 1.0  
> **Data:** 2026-04-14  
> **Status:** Aprovado para especificação (Etapa 3 — SDD Specs)

---

## 1. Resumo Executivo

O produto é uma **ferramenta de linha de comando (CLI)** que automatiza a extração de atributos botânicos de livros técnicos em PDF e o enriquecimento de camadas GeoPackage (`.gpkg`) para uso em sistemas de informação geográfica (GIS).

O sistema recebe como entrada um livro em PDF (nativo/selecionável) e o arquivo `.gpkg` correspondente ao volume, segmenta automaticamente o texto por espécie, interpreta os atributos relevantes por meio de um modelo de linguagem (LLM), e persiste os dados extraídos nas colunas pré-definidas do GeoPackage.

**Problema resolvido:** eliminar o trabalho manual e lento de busca e transcrição de características de espécies dos livros para bases de dados GIS.

---

## 2. Escopo

### ✅ O que FAZER

- Receber via CLI um arquivo PDF e um arquivo `.gpkg` correspondente ao volume.
- Segmentar o texto do PDF em blocos individuais por espécie.
- Extrair o conteúdo textual de cada bloco de espécie.
- Usar uma LLM para interpretar o texto e preencher os atributos padronizados.
- Atualizar os registros correspondentes no `.gpkg` existente.
- Exportar um novo arquivo `.gpkg` com os atributos preenchidos.
- Gerar um relatório de execução (log) indicando sucesso/falha por espécie.

### ❌ O que NÃO FAZER

- Não processar PDFs escaneados (sem suporte a OCR).
- Não criar novos registros no `.gpkg` — apenas atualizar os existentes.
- Não expor uma API REST ou interface web.
- Não usar banco de dados relacional.
- Não processar outros formatos de livro além de PDF.
- Não traduzir ou interpretar conteúdo em idioma estrangeiro.

---

## 3. Requisitos Funcionais

### FR-01 — Ingestão via CLI

O sistema deve aceitar como argumentos obrigatórios de linha de comando:

- Caminho para o arquivo PDF do livro.
- Caminho para o arquivo `.gpkg` do volume correspondente.

### FR-02 — Extração de Texto do PDF

O sistema deve extrair o conteúdo textual completo do PDF preservando a ordem das páginas e os marcadores numéricos de página (ex: `58`, `59`) que delimitam quebras de página no texto extraído.

### FR-03 — Segmentação por Espécie

O sistema deve identificar e segmentar o texto em blocos individuais por espécie, com base nas seguintes regras:

- **Início do bloco:** duas linhas em branco consecutivas (`\n\n`) seguidas de um nome científico (ex: `Luehea divaricata`) na linha seguinte e o nome popular (ex: `Açoita-Cavalo`) na linha imediatamente posterior.
- **Fim do bloco:** detecção do padrão de início da espécie seguinte (duas linhas em branco + nome científico + nome popular) ou **fim do arquivo**.
- **Nota:** A seção "Espécies Afins" é o último conteúdo relevante de cada espécie antes do próximo delimitador.

### FR-04 — Normalização do Bloco de Texto

Antes de enviar para a LLM, o sistema deve remover do bloco de texto:

- Linhas contendo apenas números (marcadores de página).
- Linhas contendo apenas metadados fotográficos (ex: "Foto: Nome Autor").
- Repetições do cabeçalho `Nome Científico\nNome Popular` dentro do bloco.

### FR-05 — Extração de Atributos via LLM

O sistema deve enviar o bloco de texto de cada espécie a um modelo de linguagem (via API) com um prompt estruturado para extrair **exclusivamente** os seguintes atributos:

| Campo no `.gpkg` | Descrição do Atributo |
|---|---|
| `porte_e_altura` | Altura típica e porte da árvore (em metros e descrição qualitativa) |
| `formato_da_copa` | Forma/tipo de copa (ex: globosa, irregular, aparasolada) |
| `sistema_radicular` | Tipo de sistema radicular (superficial, pivotante, etc.) |
| `permanencia_das_folhas` | Folhas permanentes (perenifólia) ou caducas (caducifólia/semicaducifólia) |
| `ritmo_de_desenvolvimento` | Ritmo de crescimento (lento, moderado, rápido) |
| `contem_bifurcacao_altura` | Altura da primeira bifurcação ou presença de fuste único |
| `floracao_periodo_e_cor` | Período de floração e cor das flores |
| `frutificacao_tamanho` | Período de frutificação e tamanho/tipo do fruto |
| `toxicidade_periculosidade` | Toxicidade ou periculosidade para humanos/animais (se houver) |
| `species_database_source` | Nome científico + nome popular (fonte de identificação) |

### FR-06 — Correspondência Espécie ↔ Registro no GPKG

O sistema deve localizar o registro correspondente no `.gpkg` com base no nome científico extraído, realizando busca flexível (case-insensitive, tolerante a variações de espaçamento).

### FR-07 — Escrita no GeoPackage

O sistema deve atualizar os campos do registro encontrado com os atributos extraídos pela LLM. Campos com valor nulo ou não encontrado devem permanecer como `NULL` no `.gpkg`.

### FR-08 — Exportação do GeoPackage Enriquecido

Ao final do processamento, o sistema deve salvar um novo arquivo `.gpkg` com sufixo `_enriched` (ex: `vol_1_consolidated_enriched.gpkg`) no mesmo diretório do arquivo original.

### FR-09 — Log de Execução

O sistema deve gerar um log de execução indicando para cada espécie processada:

- Nome científico identificado.
- Status: `SUCESSO`, `ESPECIE_NAO_ENCONTRADA_NO_GPKG`, `ERRO_LLM` ou `ERRO_PARSING`.
- Campos preenchidos vs. campos nulos.

### FR-10 — Modo Dry-Run

O sistema deve suportar um flag `--dry-run` que executa toda a pipeline (segmentação, extração, parsing via LLM) sem escrever no `.gpkg`, exibindo o resultado no terminal para validação.

---

## 4. Requisitos Não-Funcionais

### NFR-01 — Robustez

O sistema **não deve interromper** o processamento do lote inteiro por falha em uma espécie. Erros individuais devem ser registrados e o pipeline deve prosseguir.

### NFR-02 — Rastreabilidade

Cada execução deve gerar um arquivo de log com timestamp, permitindo auditar quais espécies foram processadas e com quais resultados.

### NFR-03 — Reproducibilidade

Para a mesma entrada (PDF + `.gpkg` + versão do prompt), o sistema deve produzir resultados determinísticos (ou próximos disso, configurando `temperature=0` na LLM).

### NFR-04 — Manutenibilidade

O prompt enviado à LLM deve ser parametrizável (arquivo externo ou constante editável), permitindo ajuste sem alteração do código-fonte.

### NFR-05 — Observabilidade

O sistema deve exibir progresso em tempo real no terminal (ex: `Processando espécie 3/47: Luehea divaricata...`).

### NFR-06 — Portabilidade

O sistema deve executar em qualquer ambiente com Python 3.12+ e acesso à internet (para a API da LLM), sem dependências de banco de dados ou serviços externos além da API LLM.

---

## 5. Critérios de Sucesso / Métricas

| Métrica | Meta |
|---|---|
| Taxa de segmentação correta de espécies | ≥ 95% das espécies identificadas e delimitadas corretamente |
| Taxa de preenchimento de campos pelo LLM | ≥ 80% dos campos preenchidos para espécies com texto completo |
| Taxa de correspondência espécie → GPKG | ≥ 98% de correspondências bem-sucedidas (dado que o GPKG já contém os registros) |
| Ausência de corrupção do GPKG | 100% — o arquivo original nunca deve ser sobrescrito |
| Tempo de execução por espécie | ≤ 30 segundos por espécie (incluindo chamada LLM) |

---

## 6. Timeline Estimada

| Fase | Descrição | Estimativa |
|---|---|---|
| Especificação (SDD) | Transformar PRD em specs agnósticas + issues atômicas | 1 sessão |
| Arquitetura | Definição de módulos e fluxo de dados | 1 sessão |
| TDD | Criação dos testes unitários e de integração | 1–2 sessões |
| Implementação | Desenvolvimento orientado aos testes | 2–3 sessões |
| Validação | Revisão de cobertura e execução real com o volume 1 | 1 sessão |

---

## Próximo Passo

✅ PRD aprovado. Prosseguir para o **Passo 3: Criação das Especificações SDD** (`03_sdd_specs.md`).
