# Graph Report - .  (2026-04-19)

## Corpus Check
- Corpus is ~6,751 words - fits in a single context window. You may not need a graph.

## Summary
- 122 nodes · 335 edges · 11 communities detected
- Extraction: 45% EXTRACTED · 55% INFERRED · 0% AMBIGUOUS · INFERRED: 185 edges (avg confidence: 0.55)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Core Orchestration and Logic|Core Orchestration and Logic]]
- [[_COMMUNITY_GeoPackage Handling|GeoPackage Handling]]
- [[_COMMUNITY_Custom Error Handling|Custom Error Handling]]
- [[_COMMUNITY_CLI and Internal Helpers|CLI and Internal Helpers]]
- [[_COMMUNITY_PDF and Data Models|PDF and Data Models]]
- [[_COMMUNITY_Tech Stack and API|Tech Stack and API]]
- [[_COMMUNITY_Documentation and Overview|Documentation and Overview]]
- [[_COMMUNITY_Tests|Tests]]
- [[_COMMUNITY_Initialization|Initialization]]
- [[_COMMUNITY_LLM Prompts|LLM Prompts]]
- [[_COMMUNITY_Data Formats|Data Formats]]

## God Nodes (most connected - your core abstractions)
1. `cmd_run()` - 22 edges
2. `ErroCarregamentoGPKG` - 20 edges
3. `AtributosEspecie` - 20 edges
4. `ContextoExecucao` - 20 edges
5. `ErroExtracaoPDF` - 17 edges
6. `Reporter` - 17 edges
7. `ErroConfiguracaoLLM` - 15 edges
8. `ErroLimiteLLM` - 15 edges
9. `ResultadoExecucao` - 15 edges
10. `ErroExportacaoGPKG` - 14 edges

## Surprising Connections (you probably didn't know these)
- `Extracted Botanical Attributes` --rationale_for--> `AtributosEspecie`  [INFERRED]
  README.md → src/pipeline/models.py
- `Orquestrador do pipeline e entry point CLI.` --uses--> `ErroExtracaoPDF`  [INFERRED]
  src/pipeline/__main__.py → src/pipeline/exceptions.py
- `Configura o logging raiz com base nos flags passados na CLI.` --uses--> `ErroExtracaoPDF`  [INFERRED]
  src/pipeline/__main__.py → src/pipeline/exceptions.py
- `Executa apenas extração de texto e segmentação por espécie (sem LLM, sem GPKG).` --uses--> `ErroExtracaoPDF`  [INFERRED]
  src/pipeline/__main__.py → src/pipeline/exceptions.py
- `Executa o pipeline completo: extração → segmentação → LLM → GPKG.` --uses--> `ErroExtracaoPDF`  [INFERRED]
  src/pipeline/__main__.py → src/pipeline/exceptions.py

## Hyperedges (group relationships)
- **Core Pipeline Execution Flow** — pdf_extractor_extrair_texto, species_segmenter_segmentar, llm_extractor_extrair_atributos, gpkg_writer_escrever_resultado [EXTRACTED 1.00]

## Communities

### Community 0 - "Core Orchestration and Logic"
Cohesion: 0.19
Nodes (19): ErroConfiguracaoLLM, Lançado quando a API key está ausente ou inválida (HTTP 401)., Orquestrador do pipeline e entry point CLI., Executa o pipeline completo: extração → segmentação → LLM → GPKG., Converte texto para lower snake case (ex: 'Luehea divaricata' -> 'luehea_divaric, Exporta cada espécie em um arquivo .txt separado., Configura o logging raiz com base nos flags passados na CLI., Executa apenas extração de texto e segmentação por espécie (sem LLM, sem GPKG). (+11 more)

### Community 1 - "GeoPackage Handling"
Cohesion: 0.18
Nodes (24): ErroCarregamentoGPKG, ErroExportacaoGPKG, Lançado quando falha a exportação do GeoPackage enriquecido., Lançado quando o GeoPackage não pode ser carregado., atualizar_registro(), carregar_gpkg(), _cientifico_para_snake(), exportar_gpkg() (+16 more)

### Community 2 - "Custom Error Handling"
Cohesion: 0.19
Nodes (20): Exception, ErroConfiguracaoLog, ErroLimiteLLM, ErroRespostaLLM, Exceções customizadas do pipeline., Lançado quando a API retorna HTTP 429 (rate limit).     Este é um ERRO CATASTRÓF, Lançado quando a resposta da LLM é inválida (JSON malformado, etc.)., Lançado quando o diretório de log não tem permissão de escrita. (+12 more)

### Community 3 - "CLI and Internal Helpers"
Cohesion: 0.2
Nodes (18): _campos_nulos(), cmd_run(), cmd_segment(), _configurar_logging(), _exibir_preview_dry_run(), _exportar_blocos(), _slugify(), _todos_nulos() (+10 more)

### Community 4 - "PDF and Data Models"
Cohesion: 0.26
Nodes (18): BaseModel, ErroExtracaoPDF, Lançado quando o PDF não pode ser lido ou está corrompido., PaginaBruta, TextoBruto, concatenar_com_marcadores(), _contar_sequencias_branco(), _detectar_numero_pagina() (+10 more)

### Community 5 - "Tech Stack and API"
Cohesion: 1.0
Nodes (2): Technology Stack, OpenRouter API

### Community 6 - "Documentation and Overview"
Cohesion: 1.0
Nodes (2): Pipeline Architecture, Project Overview

### Community 7 - "Tests"
Cohesion: 1.0
Nodes (0): 

### Community 8 - "Initialization"
Cohesion: 1.0
Nodes (0): 

### Community 9 - "LLM Prompts"
Cohesion: 1.0
Nodes (1): LLM System Prompt

### Community 10 - "Data Formats"
Cohesion: 1.0
Nodes (1): GeoPackage (GPKG)

## Knowledge Gaps
- **16 isolated node(s):** `Exceções customizadas do pipeline.`, `Lançado quando o PDF não pode ser lido ou está corrompido.`, `Lançado quando o GeoPackage não pode ser carregado.`, `Lançado quando falha a exportação do GeoPackage enriquecido.`, `Lançado quando a API key está ausente ou inválida (HTTP 401).` (+11 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **Thin community `Tech Stack and API`** (2 nodes): `Technology Stack`, `OpenRouter API`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Documentation and Overview`** (2 nodes): `Pipeline Architecture`, `Project Overview`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Tests`** (1 nodes): `test_graphfy.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Initialization`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `LLM Prompts`** (1 nodes): `LLM System Prompt`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Data Formats`** (1 nodes): `GeoPackage (GPKG)`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `cmd_run()` connect `CLI and Internal Helpers` to `Core Orchestration and Logic`, `GeoPackage Handling`, `Custom Error Handling`, `PDF and Data Models`?**
  _High betweenness centrality (0.226) - this node is a cross-community bridge._
- **Why does `ErroExtracaoPDF` connect `PDF and Data Models` to `Core Orchestration and Logic`, `Custom Error Handling`?**
  _High betweenness centrality (0.106) - this node is a cross-community bridge._
- **Why does `ErroCarregamentoGPKG` connect `GeoPackage Handling` to `Core Orchestration and Logic`, `Custom Error Handling`?**
  _High betweenness centrality (0.100) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `cmd_run()` (e.g. with `ContextoExecucao` and `extrair_texto()`) actually correct?**
  _`cmd_run()` has 15 INFERRED edges - model-reasoned connections that need verification._
- **Are the 17 inferred relationships involving `ErroCarregamentoGPKG` (e.g. with `Módulo de correspondência e escrita no GeoPackage.` and `Carrega o GeoPackage em memória e valida colunas mínimas.`) actually correct?**
  _`ErroCarregamentoGPKG` has 17 INFERRED edges - model-reasoned connections that need verification._
- **Are the 18 inferred relationships involving `AtributosEspecie` (e.g. with `Módulo de correspondência e escrita no GeoPackage.` and `Carrega o GeoPackage em memória e valida colunas mínimas.`) actually correct?**
  _`AtributosEspecie` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Are the 18 inferred relationships involving `ContextoExecucao` (e.g. with `Módulo de extração de atributos via LLM (OpenRouter).` and `Envia o conteúdo normalizado do bloco para a LLM e retorna AtributosEspecie.`) actually correct?**
  _`ContextoExecucao` has 18 INFERRED edges - model-reasoned connections that need verification._