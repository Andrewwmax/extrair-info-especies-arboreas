# Arquitetura do Sistema — Extrator de Espécies Arbóreas

> **Versão:** 1.1 | **Data:** 2026-04-19
> **Última Atualização:** Correção de testes e atualização de schema aninhado
> **Padrão:** Pipeline modular determinístico com separação de responsabilidades
> **Status Testes:** 115/115 passando ✅

---

## python

- Use stritamente o .venv para executar o python ou pip
- Use uv para executar o python ou pip
- Sempre verifique se o ambiente virtual está ativado

## 1. Visão Geral

O sistema segue uma **arquitetura de pipeline linear** (não hexagonal nem em camadas de domínio complexas), adequada à natureza sequencial e sem estado persistente do problema. Cada módulo é uma função pura ou classe com responsabilidade única, facilitando testes e substituição.

```
                        ┌─────────────────────────────────────┐
                        │         CLI / Entry Point           │
                        │   python -m pipeline run --pdf --gpkg│
                        │   python -m pipeline segment --pdf   │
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
                           │        │        │
               ┌───────────▼────────┴────────▼───────────────┐
               │              Exceptions (8 tipos)          │
               │   ErroExtracaoPDF, ErroCarregamentoGPKG,  │
               │   ErroConfiguracaoLLM, ErroLimiteLLM, etc  │
               └──────────────────────────────────────────┘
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
│       ├── __main__.py         # entry point CLI (run + segment)
│       ├── models.py           # modelos Pydantic aninhados (ISSUE-002)
│       ├── exceptions.py       # 8 exceções customizadas
│       ├── pdf_extractor.py    # extração de texto do PDF (ISSUE-003)
│       ├── species_segmenter.py# segmentação + normalização (ISSUE-004)
│       ├── llm_extractor.py    # chamada LLM + parsing (ISSUE-005)
│       ├── gpkg_writer.py      # leitura/escrita GeoPackage (ISSUE-006)
│       └── reporter.py         # logging JSONL + terminal (ISSUE-007)
│
├── tests/
│   ├── conftest.py             # fixtures compartilhadas
│   ├── unit/
│   │   ├── test_models.py      # testes de modelos Pydantic
│   │   ├── test_pdf_extractor.py
│   │   ├── test_species_segmenter.py
│   │   ├── test_llm_extractor.py
│   │   ├── test_gpkg_writer.py
│   │   ├── test_reporter.py
│   │   └── test_orchestrator.py # testes CLI e validações de boot
│   ├── integration/
│   │   └── test_multivolume_segmentation.py  # 5 volumes
│   └── fixtures/
│       ├── extract_range_pages.py
│       └── vol{1-5}_pags_53_*.pdf  # recortes reais para testes
│
├── prompts/
│   └── extraction_prompt.txt   # system prompt + user template
│
├── logs/                        # gerado em runtime (gitignored)
├── segments/                    # exportação de blocos por espécie (gitignored)
│
├── docs/
│   ├── knowledge/
│   │   ├── schema/
│   │   │   └── especie-arborea.json  # schema oficial aninhado
│   │   └── exemplo_texto_extraido.txt
│   ├── product/
│   └── architecture/
│       ├── issues/
│       ├── overview.md
│       └── sdd_specs/
│
├── pyproject.toml
├── uv.lock
├── .env                         # gitignored
├── .env.example
├── .graphifyignore
├── AGENTS.md                    # este arquivo
└── README.md
```

---

## 3. Stack Definitiva

| Camada | Biblioteca | Versão Mínima | Justificativa |
|---|---|---|---|
| Leitura de PDF | `pdfplumber` | ≥ 0.10 | Extração de texto nativo com preservação de layout |
| Modelos de dados | `pydantic` | ≥ 2.0 | Validação e serialização dos contratos entre módulos (schema aninhado) |
| Leitura/escrita GIS | `geopandas` | ≥ 0.14 | Manipulação de GeoDataFrames e arquivos GPKG |
| Driver GIS | `fiona` | ≥ 1.9 | Backend de I/O para geopandas |
| Cliente HTTP | `httpx` | ≥ 0.27 | Chamadas síncronas à API OpenRouter com timeout configurável |
| CLI | `typer` | ≥ 0.12 | Interface de linha de comando tipada e help automático |
| Variáveis de ambiente | `python-dotenv` | ≥ 1.0 | Carregamento de `.env` |
| Busca fuzzy | `rapidfuzz` | ≥ 3.0 | Correspondência nome científico ↔ registro GPKG |
| Gerenciador de pacotes | `uv` | — | Instalação e execução reprodutível |
| Testes | `pytest` | ≥ 8.0 | Framework de testes |
| Mocking HTTP | `pytest-httpx` | ≥ 0.30 | Mock de chamadas httpx nos testes unitários |
| Knowledge Graph | `graphifyy` | ≥ 0.4.23 | Opicional: integração com graphify |

### Suporte de Python
- **Versão mínima:** Python 3.12+

---

## 4. Padrões de Desenvolvimento

### 4.1. Injeção de Dependência Simples

O `ContextoExecucao` (Pydantic model imutável `frozen=True`) é criado pelo CLI e passado para o `Orchestrator`, que o repassa para todos os módulos. **Não há globals nem singletons.**

### 4.2. Funções Puras por Padrão

Os módulos `pdf_extractor`, `species_segmenter` e `reporter` exportam **funções puras** (entrada → saída, sem efeitos colaterais). `gpkg_writer` mantém o GeoDataFrame como estado local dentro da execução.

### 4.3. Erros Tipados

O módulo `exceptions.py` define 8 exceções customizadas:
- `ErroExtracaoPDF` — PDF não encontrado ou corrompido
- `ErroCarregamentoGPKG` — GeoPackage não pode ser carregado
- `ErroExportacaoGPKG` — Falha ao exportar GPKG enriquecido
- `ErroConfiguracaoLLM` — API key ausente/inválida (HTTP 401)
- `ErroLimiteLLM` — **Catastrófico**: HTTP 429 (rate limit)
- `ErroRespostaLLM` — Resposta da LLM inválida (JSON malformado)
- `ErroConfiguracaoLog` — Diretório de log sem permissão

### 4.4. Sem Globals de Configuração

Toda configuração é derivada do `ContextoExecucao` ou das variáveis de ambiente lidas no boot. Nenhum módulo lê variáveis de ambiente diretamente (exceto o Orchestrator no boot).

### 4.5. Schema Pydantic Aninhado

O modelo `AtributosEspecie` usa uma **estrutura aninhada** (não flat) para melhor organização semântica:

```python
AtributosEspecie
├── identificacao: Identificacao (obrigatório)
│   ├── id: int | None
│   ├── especie_cientifica: str
│   ├── nome_popular: str
│   └── familia_botanica: str | None
├── localizacao: Localizacao | None
│   ├── latitude: float | None
│   └── longitude: float | None
├── dimensoes: Dimensoes | None
│   ├── altura_minima_comum_m: float | None
│   ├── altura_maxima_comum_m: float | None
│   ├── altura_maxima_potencial_m: float | None
│   ├── dap_minimo_cm: float | None
│   ├── dap_maximo_cm: float | None
│   └── dap_maximo_potencial_cm: float | None
├── morfologia: Morfologia | None
│   ├── tipo_folhagem: str | None
│   ├── formato_copa: str | None
│   └── densidade_copa: str | None
├── fenologia: Fenologia | None
│   ├── cor_flor: str | None
│   ├── tamanho_flor: str | None
│   └── floracao: FloracaoRegioes | None
│       ├── sul: str | None
│       ├── sudeste: str | None
│       ├── centro_oeste: str | None
│       ├── nordeste: str | None
│       └── norte: str | None
├── fruto: Fruto | None
│   ├── tipo_fruto: str | None
│   ├── forma_fruto: str | None
│   ├── comprimento_mm: str | None
│   └── largura_mm: str | None
├── infraestrutura: Infraestrutura | None
│   ├── largura_minima_calcada_m: float | None
│   ├── tipo_raiz: str | None
│   ├── distancia_minima_tubulacao_m: float | None
│   ├── altura_primeira_bifurcacao_m: float | str | None
│   └── conflito_fiacao_aerea: str | None
├── manejo_urbano: ManejoUrbano | None
│   ├── ritmo_crescimento: str | None
│   ├── tolerancia_poda: int | None
│   ├── resistencia_quebra: str | None
│   ├── residuos_frutos_sujeira: str | None
│   ├── residuos_folhas_sujeira: str | None
│   └── longevidade_media: float | None
├── seguranca: Seguranca | None
│   ├── possui_espinhos: bool | None
│   ├── alergenicidade_toxicidade: str | None
│   └── estabilidade_copa: str | None
├── ecologia_local: EcologiaLocal | None
│   ├── biomas_ocorrencia: list[str] | None
│   ├── exigencia_luminosa: str | None
│   └── atracao_fauna: list[str] | None
├── estetica: Estetica | None
│   ├── cor_folhagem: str | None
│   └── valor_ornamental: str | None
├── metadados_ia: MetadadosIA | None
│   ├── fonte_dados: str | None
│   ├── confianca_geral: float | None
│   └── observacoes: str | None
└── species_database_source: str (chave de controle, flat)
```

**Método `flatten()`:** Converte a estrutura aninhada para flat para compatibilidade com GPKG:
```python
atributos.flatten() → {
    "identificacao_id_do_registro": 123,
    "identificacao_especie_cientifico": "Luehea divaricata",
    "dimensoes_altura_minima_comum_m": 3.5,
    "ecologia_local_bioma_de_ocorrencia": "Mata Atlantica, Cerrado",  # lista → string
    ...
}
```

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
                AtributosEspecie (aninhado)
                     │
                atributos.flatten() → dict flat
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

### 5.1. Subcomando `segment`

Para debugging da segmentação sem LLM/GPKG:
```bash
python -m pipeline segment --pdf livro.pdf --output ./segments/
```

- Extrai texto do PDF
- Segmenta por espécie
- Exporta cada espécie em arquivo `.txt` separado
- Exibe resumo com nomes científicos + populares + páginas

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

## 7. Schema JSON Oficial

O arquivo `docs/knowledge/schema/especie-arborea.json` define o schema oficial usado para:
- Validação da resposta da LLM via `response_format: {type: "json_schema", ...}`
- Documentação dos valores permitidos (enums)
- Referência para desenvolvimento de features

**Principais características:**
- Estrutura aninhada idêntica aos modelos Pydantic
- `additionalProperties: false` — campos extras são rejeitados
- Enumeradores (enums) para campos categóricos:
  - `tipo_folhagem`: Caducifolia, Semicaducifolia, Perenifolia, Semiperenifolia
  - `formato_copa`: Colunar, Arredondada, Oval, Larga, Achatada, Piramidal, Irregular, Umbeliforme
  - `tipo_raiz`: Agressiva, Pivotante, Profunda, Superficial, Mista
  - `biomas_ocorrencia`: Mata Atlantica, Cerrado, Caatinga, Amazonia, Pantanal, Pampa
  - `atracao_fauna`: Passaros, Insetos, Mamiferos, Polinizadores, Morcegos

**Compatibilidade com GPKG:**
- Schema JSON define estrutura aninhada
- GPKG usa formato flat via método `flatten()`
- Colunas GPKG seguem padrão: `{categoria}_{campo}`
- Ex: `morfologia_formato_da_copa` (flat) ← `morfologia.formato_copa` (aninhado)

---

## 8. CLI e Comandos

### 8.1. Subcomando `run`

Pipeline completo com extração, segmentação, LLM e GPKG:

```bash
python -m pipeline run \
  --pdf caminho/para/livro.pdf \
  --gpkg caminho/para/vol_1_consolidated.gpkg \
  [--dry-run] \
  [--output-dir ./output/] \
  [--log-dir ./logs/] \
  [--verbose] \
  [--debug]
```

**Argumentos:**
- `--pdf` (obrigatório): Caminho para o PDF do livro
- `--gpkg` (obrigatório): Caminho para o GeoPackage do volume
- `--dry-run`: Executa sem escrever no GPKG (modo teste)
- `--output-dir`: Diretório de saída (padrão: mesmo diretório do GPKG)
- `--log-dir`: Diretório de log (padrão: `./logs/`)
- `--verbose`: Exibe campos preenchidos/nulos por espécie
- `--debug`: Ativa logs detalhados (DEBUG)

**Códigos de saída:**
- `0`: Sucesso total
- `1`: Sucesso parcial (≥1 falha em espécie individual)
- `2`: Falha crítica de boot (PDF/GPKG não encontrado, API key ausente, HTTP 429/401)

### 8.2. Subcomando `segment`

Extração e segmentação apenas (sem LLM, sem GPKG):

```bash
python -m pipeline segment \
  --pdf caminho/para/livro.pdf \
  [--output ./segments/] \
  [--verbose] \
  [--debug]
```

**Saídas:**
- Terminal: Resumo com espécies identificadas
- `segments/*.txt`: Um arquivo por espécie com conteúdo normalizado

### 8.3. Help

```bash
python -m pipeline --help          # Comandos disponíveis
python -m pipeline run --help      # Opções do comando run
python -m pipeline segment --help  # Opções do comando segment
```

---

## 9. Decisões Arquiteturais Relevantes

| Decisão | Alternativa Rejeitada | Motivo |
|---|---|---|
| Pipeline linear síncrona | Async / multiprocessing | Volume de espécies previsível; overhead de paralelismo desnecessário na v1 |
| `httpx` síncrono | `aiohttp` async | Simplicidade; sem ganho real de async para pipeline sequencial |
| `geopandas` em memória | `fiona` direto com cursors | API mais expressiva; GPKG com 7365 features cabe confortavelmente em RAM |
| JSON Lines (JSONL) para log | SQLite / JSON array | Resistente a crashes; append incremental; fácil de processar com `jq` |
| `rapidfuzz` para busca fuzzy | `difflib` stdlib | Até 100x mais rápido; API mais ergonômica |
| Prompt em arquivo externo | Hardcoded em código | Permite ajuste sem re-deploy; facilita iteração no prompt |
| **Schema Pydantic aninhado** | Schema flat | Melhor organização semântica; método `flatten()` converte para GPKG |
| **Método `flatten()`** | Campos flat diretos | Separa modelo de domínio de formato de armazenamento (GPKG) |
| **HTTP 429 = erro catastrófico** (sem retry) | Retry com backoff | ✅ *Aprovado pelo stakeholder*: rate limit indica problema de cota — retries apenas pioram. Salvar log parcial e encerrar com exit(2) e mensagem explícita. |
| **Subcomando `segment`** | Apenas `run` completo | Permite depurar segmentação sem custo de LLM |

---

## 10. Histórico de Mudanças

### v1.1 (2026-04-19)
- ✅ Correção completa de testes: 115/115 passando
- 📝 Documentação atualizada para refletir schema Pydantic aninhado
- ➕ Documentado módulo `exceptions.py` com 8 tipos de exceções
- ➕ Documentado subcomando `segment` e CLI completa
- ➕ Documentado método `flatten()` e conversão aninhado ↔ flat
- ➕ Adicionada seção sobre schema JSON oficial
- 🐛 Corrigido: testes que usavam schema flat antigo

### v1.0 (2026-04-14)
- 🎉 Versão inicial do documento
- 📐 Arquitetura de pipeline linear definida
- 🧪 Stack tecnológica estabelecida
- 📚 Padrões de desenvolvimento documentados

---

## Core Principles

- **Simplicity First**: Make every change as simple as possible. Minimal code impact.
- **No Laziness**: Find root causes. No temporary workarounds. Senior developer standards.
- **Minimal Impact**: Changes should only touch what's necessary. Avoid introducing bugs.

---

## Others

### Plan Mode Default

- Enter plan mode for ANY non-trivial task (3+ steps or architectural decisions)
- If something goes sideways, STOP and re-plan immediately — don't keep pushing
- Use plan mode for verification steps, not just building
- Write detailed specs upfront to reduce ambiguity

### Subagent Strategy

- Use subagents liberally to keep main context window clean
- Offload research, exploration, and parallel analysis to subagents
- For complex problems, throw more compute at it via subagents
- One task per subagent for focused execution

### Verification Before Done

- Never mark a task complete without proving it works
- Run the full test suite before considering work done
- Verify your changes against the existing behavior
- Ask yourself: "Would a staff engineer approve this?"

### Demand Elegance (Balanced)

- For nontrivial changes: pause and ask "is there a more elegant way?"
- If a fix feels hacky: "Knowing everything I know now, implement the elegant solution"
- Skip this for simple, obvious fixes — don't over-engineer
- Challenge your own work before presenting it

### Autonomous Bug Fixing

- When given a bug report: just fix it. Don't ask for hand-holding
- Run tests to identify the root cause
- Zero context switching required from the user
- Go fix failing tests without being told how

### graphify

- **graphify** (`~/agents/skills/graphify/SKILL.md`) - any input to knowledge graph. Trigger: `/graphify`
When the user types `/graphify`, invoke the Skill tool with `skill: "graphify"` before doing anything else.
