# SDD Specs — Visão Geral do Sistema

> **Projeto:** Extrator de Informações de Espécies Arbóreas  
> **Versão:** 1.0 | **Data:** 2026-04-14  
> **Origem:** PRD v1.0

---

## Mapa de Módulos

```
CLI Entry Point (FR-01)
    │
    ▼
[SPEC-01] Orquestrador de Pipeline
    │
    ├──► [SPEC-02] Módulo de Extração de Texto (FR-02)
    │         └── Raw Text
    │
    ├──► [SPEC-03] Módulo de Segmentação por Espécie (FR-03 + FR-04)
    │         └── Lista de Blocos de Espécie
    │
    ├──► [SPEC-04] Módulo de Extração de Atributos via LLM (FR-05)
    │         └── Schema de Atributos Preenchido
    │
    ├──► [SPEC-05] Módulo de Correspondência e Escrita no GPKG (FR-06 + FR-07 + FR-08)
    │         └── GPKG Enriquecido
    │
    └──► [SPEC-06] Módulo de Logging e Relatório (FR-09 + FR-10)
              └── Arquivo de Log + Saída CLI
```

---

## Índice das Specs

| Arquivo | Módulo | FRs Cobertos |
|---|---|---|
| [spec_01_pipeline_orchestrator.md](./spec_01_pipeline_orchestrator.md) | Orquestrador de Pipeline + CLI | FR-01 |
| [spec_02_pdf_text_extractor.md](./spec_02_pdf_text_extractor.md) | Extração de Texto do PDF | FR-02 |
| [spec_03_species_segmenter.md](./spec_03_species_segmenter.md) | Segmentação e Normalização por Espécie | FR-03, FR-04 |
| [spec_04_llm_attribute_extractor.md](./spec_04_llm_attribute_extractor.md) | Extração de Atributos via LLM | FR-05 |
| [spec_05_gpkg_writer.md](./spec_05_gpkg_writer.md) | Correspondência e Escrita no GeoPackage | FR-06, FR-07, FR-08 |
| [spec_06_logging_reporter.md](./spec_06_logging_reporter.md) | Logging e Relatório de Execução | FR-09, FR-10 |

---

## Domínio Principal

### Entidades

- **`Livro`** — arquivo PDF de entrada, identificado por caminho e nome de arquivo.
- **`BlocoEspecie`** — trecho de texto delimitado que descreve uma única espécie arbórea. Contém nome científico, nome popular e conteúdo textual bruto.
- **`AtributosEspecie`** — conjunto de atributos semânticos extraídos de um `BlocoEspecie`. Segue schema fixo com 10 campos.
- **`RegistroGPKG`** — registro pré-existente no GeoPackage, identificável por nome científico, com colunas para os atributos a serem preenchidos.
- **`ResultadoExecucao`** — registro de status de processamento de uma espécie (sucesso/falha + campos preenchidos).

### Fluxo de Domínio

```
Livro → [extração] → TextoBruto
TextoBruto → [segmentação] → Lista<BlocoEspecie>
BlocoEspecie → [normalização] → BlocoNormalizado
BlocoNormalizado → [LLM] → AtributosEspecie
AtributosEspecie + RegistroGPKG → [correspondência + escrita] → RegistroGPKG (atualizado)
Cada etapa → ResultadoExecucao → Log
```
