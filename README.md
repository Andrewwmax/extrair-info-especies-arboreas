# Extrator de Informações de Espécies Arbóreas

Pipeline CLI para extração automatizada de atributos botânicos de livros técnicos em PDF e enriquecimento de camadas GeoPackage (`.gpkg`) para uso em GIS.

---

## Visão Geral

```
PDF do livro → segmentação por espécie → extração via LLM → GeoPackage enriquecido
```

O sistema lê um livro técnico em PDF (formato nativo), identifica automaticamente cada espécie arbórea pelo padrão textual do livro, envia o conteúdo para um modelo de linguagem (via [OpenRouter](https://openrouter.ai)) e persiste os atributos extraídos nas colunas do GeoPackage correspondente ao volume.

---

## Pré-requisitos

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/) (gerenciador de pacotes)
- Conta no [OpenRouter](https://openrouter.ai) com API key válida

---

## Instalação

```bash
# Clone o repositório
git clone <repo-url>
cd extrair-info-especies-arboreas

# Instale as dependências
uv sync

# Configure as variáveis de ambiente
cp .env.example .env
# Edite .env e preencha OPENROUTER_API_KEY e LLM_MODEL_ID
```

---

## Uso

### Execução normal

```bash
uv run python -m pipeline \
  --pdf caminho/para/livro.pdf \
  --gpkg caminho/para/vol_1_consolidated.gpkg
```

### Modo dry-run (sem escrever no GPKG)

```bash
uv run python -m pipeline \
  --pdf caminho/para/livro.pdf \
  --gpkg caminho/para/vol_1_consolidated.gpkg \
  --dry-run
```

### Com diretório de saída personalizado

```bash
uv run python -m pipeline \
  --pdf livro.pdf \
  --gpkg vol.gpkg \
  --output-dir ./output/ \
  --log-dir ./logs/ \
  --verbose
```

### Todos os argumentos

```
Options:
  --pdf           PATH    Caminho para o PDF do livro [obrigatório]
  --gpkg          PATH    Caminho para o GeoPackage do volume [obrigatório]
  --dry-run               Executa sem escrever no GPKG
  --output-dir    PATH    Diretório de saída (padrão: mesmo diretório do GPKG)
  --log-dir       PATH    Diretório de log (padrão: ./logs/)
  --verbose               Exibe campos preenchidos/nulos por espécie
  --help                  Exibe esta ajuda
```

---

## Saídas

| Arquivo | Descrição |
|---|---|
| `<nome>_enriched.gpkg` | GeoPackage com atributos botânicos preenchidos |
| `logs/run_<data>-<id>.jsonl` | Log de execução linha por linha (JSON Lines) |

---

## Variáveis de Ambiente

| Variável | Obrigatória | Descrição |
|---|---|---|
| `OPENROUTER_API_KEY` | ✅ Sim | Chave de API do OpenRouter |
| `LLM_MODEL_ID` | Não | Modelo a usar (padrão: `openai/gpt-4o-mini`) |

---

## Atributos Extraídos

O sistema extrai um conjunto abrangente de atributos botânicos e de manejo, estruturados conforme o [schema oficial](docs/knowledge/especie-arborea-schema.json):

### 1. Identificação e Dimensões
| Campo | Descrição |
|---|---|
| `especie_cientifica` | Nome científico (Ex: *Lamanonia ternata*) |
| `nome_popular` | Nome popular principal |
| `familia_botanica` | Família botânica da espécie |
| `altura_comum_m` | Faixa de altura média (mínima e máxima) |
| `dap_comum_cm` | Diâmetro à Altura do Peito médio |

### 2. Morfologia e Fenologia
| Campo | Descrição |
|---|---|
| `tipo_folhagem` | Caducifólia, Semicaducifólia, Perenifólia, etc. |
| `formato_copa` | Arredondada, Oval, Piramidal, Umbeliforme, etc. |
| `densidade_copa` | Pouco densa, Média ou Densa |
| `floracao` | Período de floração (por região: Sul, Sudeste, etc.) |
| `cor_flor` | Cor predominante das flores |
| `fruto` | Tipo, forma e dimensões (mm) do fruto |

### 3. Infraestrutura e Manejo Urbano
| Campo | Descrição |
|---|---|
| `tipo_raiz` | Agressiva, Pivotante, Profunda, Superficial ou Mista |
| `altura_1a_bifurcacao` | Altura média da primeira bifurcação (fuste) |
| `ritmo_crescimento` | Lento, Médio ou Rápido |
| `tolerancia_poda` | Nível de tolerância a intervenções (1 a 5) |
| `conflito_fiacao` | Potencial de conflito com rede aérea (Baixo/Médio/Alto) |
| `resistencia_quebra` | Resistência mecânica a ventos fortes |

### 4. Segurança e Ecologia
| Campo | Descrição |
|---|---|
| `alergenicidade_toxicidade`| Potencial tóxico ou alergênico para humanos/animais |
| `possui_espinhos` | Presença ou ausência de estruturas perfurantes |
| `exigencia_luminosa` | Sol pleno, Meia sombra ou Sombra |
| `biomas_ocorrencia` | Biomas de ocorrência (Cerrado, Mata Atlântica, etc.) |
| `atracao_fauna` | Grupos de animais atraídos (Pássaros, Polinizadores, etc.) |

---

## Tratamento de Erros

| Situação | Comportamento |
|---|---|
| PDF não encontrado | Encerra com código 2 + mensagem clara |
| GPKG não encontrado | Encerra com código 2 + mensagem clara |
| `OPENROUTER_API_KEY` ausente | Encerra com código 2 + mensagem clara |
| HTTP 429 (rate limit da API) | **Erro catastrófico** — salva log parcial + encerra com código 2 |
| HTTP 401 (API key inválida) | **Erro catastrófico** — encerra com código 2 |
| Falha em espécie individual (LLM/JSON) | Registra como `ERRO_LLM` no log e **continua** para a próxima |
| Espécie não encontrada no GPKG | Registra como `ESPECIE_NAO_ENCONTRADA_NO_GPKG` e continua |

**Códigos de saída:** `0` = sucesso total | `1` = sucesso parcial (≥1 falha) | `2` = falha crítica de boot

---

## Rodando os Testes

```bash
# Testes unitários
uv run pytest tests/unit/ -v

# Com cobertura
uv run pytest tests/unit/ --cov=src/pipeline --cov-report=term-missing
```

---

## Estrutura do Projeto

```
src/pipeline/
  __main__.py         # Entry point CLI
  models.py           # Modelos Pydantic (contratos entre módulos)
  exceptions.py       # Exceções customizadas
  pdf_extractor.py    # Extração de texto do PDF
  species_segmenter.py# Segmentação e normalização por espécie
  llm_extractor.py    # Chamada à API LLM e parsing da resposta
  gpkg_writer.py      # Leitura, correspondência e escrita no GeoPackage
  reporter.py         # Logging JSONL incremental e output no terminal

tests/unit/           # Testes unitários (51 passando)
prompts/              # Templates de prompt (editáveis sem alterar código)
docs/                 # Documentação SDD completa
```

---

## Personalização do Prompt

O prompt enviado à LLM é carregado de `prompts/extraction_prompt.txt` e pode ser editado sem alterar o código. O arquivo usa o separador `---USER---` entre o system prompt e o user template.

---

## Documentação Técnica

- [Descrição do Problema](docs/product/problem_description.md)
- [High Level Description](docs/product/high_level_description.md)
- [PRD](docs/product/prd.md)
- [Arquitetura](docs/architecture/overview.md)
- [Specs SDD](docs/architecture/sdd_specs/)
- [Issues](docs/architecture/issues/)
