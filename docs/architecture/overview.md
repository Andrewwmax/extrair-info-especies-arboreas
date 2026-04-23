# Arquitetura do Sistema — Extrator de Espécies Arbóreas

> **Versão:** 1.0 | **Data:** 2026-04-14  
> **Padrão:** Pipeline modular determinístico com separação de responsabilidades

---

## 1. Visão Geral

O sistema segue uma **arquitetura de pipeline linear** (não hexagonal nem em camadas de domínio complexas), adequada à natureza sequencial e sem estado persistente do problema. Cada módulo é uma função pura ou classe com responsabilidade única, facilitando testes e substituição.

```
                        ┌─────────────────────────────────────┐
                        │         CLI / Entry Point           │
                        │   python -m pipeline --pdf --gpkg   │
                        └──────────────┬──────────────────────┘
                                       │ ContextoExecucao
                        ┌─────────────▼──────────────────────┐
                        │         Orchestrator               │
                        │   (coordena; não contém lógica)    │
                        └──┬────────┬────────┬────────┬──────┘
                           │        │        │        │
               ┌───────────▼┐  ┌────▼────┐ ┌▼──────┐ ┌▼──────────┐
               │PDF Extractor│  │Segmenter│ │  LLM  │ │GPKG Writer│
               │ TextoBruto  │  │Blocos   │ │Extract│ │Corresponde│
               └─────────────┘  └─────────┘ └───────┘ └───────────┘
                                                              │
                        ┌─────────────────────────────────────▼──┐
                        │                 Reporter                │
                        │    (JSONL incremental + stdout)         │
                        └────────────────────────────────────────┘
```

---

## 2. Estrutura de Diretórios

```
extrair-info-especies-arboreas/
│
├── src/
│   └── pipeline/
│       ├── __init__.py         # expõe versão do pacote
│       ├── __main__.py         # entry point: python -m pipeline
│       ├── models.py           # todos os modelos Pydantic (ISSUE-002)
│       ├── orchestrator.py     # coordenação + validações de boot (ISSUE-008)
│       ├── pdf_extractor.py    # extração de texto do PDF (ISSUE-003)
│       ├── species_segmenter.py# segmentação + normalização (ISSUE-004)
│       ├── llm_extractor.py    # chamada LLM + parsing (ISSUE-005)
│       ├── gpkg_writer.py      # leitura/escrita GeoPackage (ISSUE-006)
│       └── reporter.py         # logging JSONL + terminal (ISSUE-007)
│
├── tests/
│   ├── unit/
│   │   ├── test_pdf_extractor.py
│   │   ├── test_species_segmenter.py
│   │   ├── test_llm_extractor.py
│   │   ├── test_gpkg_writer.py
│   │   └── test_reporter.py
│   ├── integration/
│   │   └── test_pipeline_e2e.py
│   └── fixtures/
│       ├── exemplo_texto_extraido.txt  # (já existente em docs/knowledge/)
│       └── vol_1_sample.gpkg           # subconjunto de 5 registros para testes
│
├── prompts/
│   └── extraction_prompt.txt   # system prompt e template do user prompt
│
├── logs/                        # gerado em runtime (gitignored)
│
├── docs/                        # documentação SDD (já criada)
│   ├── product/
│   └── architecture/
│
├── pyproject.toml
├── .env                         # gitignored
├── .env.example
└── README.md
```

---

## 3. Stack Definitiva

| Camada | Biblioteca | Versão Mínima | Justificativa |
|---|---|---|---|
| Leitura de PDF | `pdfplumber` | ≥ 0.10 | Extração de texto nativo com preservação de layout |
| Modelos de dados | `pydantic` | ≥ 2.0 | Validação e serialização dos contratos entre módulos |
| Leitura/escrita GIS | `geopandas` | ≥ 0.14 | Manipulação de GeoDataFrames e arquivos GPKG |
| Driver GIS | `fiona` | ≥ 1.9 | Backend de I/O para geopandas |
| Cliente HTTP | `httpx` | ≥ 0.27 | Chamadas síncronas à API OpenRouter com timeout configurável |
| CLI | `typer` | ≥ 0.12 | Interface de linha de comando tipada e com help automático |
| Variáveis de ambiente | `python-dotenv` | ≥ 1.0 | Carregamento de `.env` |
| Busca fuzzy | `rapidfuzz` | ≥ 3.0 | Correspondência nome científico ↔ registro GPKG |
| Gerenciador de pacotes | `uv` | — | Instalação e execução reprodutível |
| Testes | `pytest` | ≥ 8.0 | Framework de testes |
| Mocking HTTP | `pytest-httpx` | ≥ 0.30 | Mock de chamadas httpx nos testes unitários |

---

## 4. Padrões de Desenvolvimento

### 4.1. Injeção de Dependência Simples
O `ContextoExecucao` (Pydantic model imutável) é criado pelo CLI e passado para o `Orchestrator`, que o repassa para todos os módulos. **Não há globals nem singletons.**

### 4.2. Funções Puras por Padrão
Os módulos `pdf_extractor`, `species_segmenter` e `reporter` exportam **funções puras** (entrada → saída, sem efeitos colaterais). `gpkg_writer` mantém o GeoDataFrame como estado local dentro da execução.

### 4.3. Erros Tipados
Cada módulo define suas exceções próprias (ex: `ErroExtracaoPDF`, `ErroCarregamentoGPKG`). O Orchestrator captura exceções de boot e falhas individuais separadamente.

### 4.4. Sem Globals de Configuração
Toda configuração é derivada do `ContextoExecucao` ou das variáveis de ambiente lidas no boot. Nenhum módulo lê variáveis de ambiente diretamente (exceto o Orchestrator no boot).

---

## 5. Fluxo de Dados

```
PDF (arquivo) ──[pdf_extractor]──► TextoBruto
                                        │
                              concatenar_com_marcadores()
                                        │
                                   texto: str
                                        │
                             [species_segmenter]
                                        │
                             list[BlocoEspecie] (brutos)
                                        │
                             normalizar(bloco) → brutos
                                        │
                     ┌──────────────────┘   (loop por espécie)
                     │
                [llm_extractor] ──► API OpenRouter
                     │
                AtributosEspecie
                     │
              [gpkg_writer] ──► GeoDataFrame (em memória)
                     │
              ResultadoExecucao
                     │
               [reporter] ──► stdout + arquivo .jsonl
                                        │
                             (fim do loop)
                                        │
                             [gpkg_writer.exportar_gpkg()]
                                        │
                              *_enriched.gpkg (arquivo)
```

---

## 6. Grafo de Dependências entre Issues

```
ISSUE-001 (scaffold)
    └──► ISSUE-002 (models)
              ├──► ISSUE-003 (pdf_extractor)
              ├──► ISSUE-004 (species_segmenter)  ◄── depende de ISSUE-003
              ├──► ISSUE-005 (llm_extractor)       ◄── depende de ISSUE-004
              ├──► ISSUE-006 (gpkg_writer)         ◄── depende de ISSUE-005
              ├──► ISSUE-007 (reporter)
              └──► ISSUE-008 (orchestrator)        ◄── depende de tudo
```

**Ordem de implementação recomendada:** 001 → 002 → 003 → 004 → 007 → 005 → 006 → 008

---

## 7. Decisões Arquiteturais Relevantes

| Decisão | Alternativa Rejeitada | Motivo |
|---|---|---|
| Pipeline linear síncrona | Async / multiprocessing | Volume de espécies previsível; overhead de paralelismo desnecessário na v1 |
| `httpx` síncrono | `aiohttp` async | Simplicidade; sem ganho real de async para pipeline sequencial |
| `geopandas` em memória | `fiona` direto com cursors | API mais expressiva; GPKG com 7365 features cabe confortavelmente em RAM |
| JSON Lines (JSONL) para log | SQLite / JSON array | Resistente a crashes; append incremental; fácil de processar com `jq` |
| `rapidfuzz` para busca fuzzy | `difflib` stdlib | Até 100x mais rápido; API mais ergonômica |
| Prompt em arquivo externo | Hardcoded em código | Permite ajuste sem re-deploy; facilita iteração no prompt |
| **HTTP 429 = erro catastrófico** (sem retry) | Retry com backoff | ✅ *Aprovado pelo stakeholder*: rate limit indica problema de cota — retries apenas pioram. Salvar log parcial e encerrar com exit(2) e mensagem explícita. |
