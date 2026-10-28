# Extrator de Informações de Espécies Arbóreas (`extrair-info-especies-arboreas`)

Pipeline de Processamento de Linguagem Natural (PLN), Modelos de Linguagem de Grande Escala (LLM via OpenRouter) e Enriquecimento Geoespacial em Python (`Pydantic V2` + `Typer` + `pdfplumber` + `GeoPandas` + `RapidFuzz`) projetado para extrair atributos silviculturais botânicos de livros técnicos em PDF nativo e enriquecer camadas espaciais GeoPackage (`.gpkg`).

---

## 🎯 Papel no Ecossistema e Complementaridade

Este projeto atua como o **Subsistema 2** da cadeia de dados de silvicultura urbana:

* **Entradas:**
  1. O arquivo PDF nativo do livro técnico (*"Espécies Arbóreas Brasileiras"*, Carvalho);
  2. O arquivo espacial consolidado (`vol_X_consolidated.gpkg`) gerado pelo projeto irmão [`extrair-especies-arboreas`](../extrair-especies-arboreas), que já contém as geometrias de ocorrência (pontos no WGS84) e a chave canônica `species_database_source`.
* **Processamento:** Segmenta o texto por espécie, submete o conteúdo normalizado a uma LLM parametrizada com temperatura zero sob um JSON Schema estrito (12 sub-modelos Pydantic), localiza o registro correspondente no GeoPackage e persiste mais de 40 atributos dendrológicos, de manejo e segurança urbana.
* **Saída:** O arquivo `<volume>_enriched.gpkg` (ou `<volume>_enriched_processed.gpkg` com pós-processamento de Chaikin)

```
┌────────────────────────────────────────────────────────────────────────┐
│ PROJETO 2: extrair-info-especies-arboreas (PLN & LLM Pydantic)         │
│ PDFs nativos dos livros (5 volumes) + vol_X_consolidated.gpkg          │
│   ↓                                                                    │
│ Extração Textual Estruturada (pdfplumber com marcadores <PAGINA:N>)     │
│   ↓                                                                    │
│ Segmentação e Normalização por Regex (Popular + Científico Binomial)   │
│   ↓                                                                    │
│ Extração Estruturada via LLM (OpenRouter / 12 Sub-modelos Pydantic)    │
│   ↓                                                                    │
│ Correspondência Multinível no GPKG (Exata → Substring → RapidFuzz)     │
│   ↓                                                                    │
│ Pós-processamento Opcional (EPSG:5880 + Buffer + Dissolve + Chaikin)   │
│   ↓                                                                    │
│ PRODUTO FINAL: vol_X_enriched.gpkg (Geometria + 40+ Atributos)         │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
       Alimenta a Matriz de Decisão Espacial (arbo-process: Etapas 4 e 5)
```

---

## 🧩 Arquitetura Modular e Componentes do Sistema

O sistema segue uma arquitetura linear e determinística com separação estrita de responsabilidades:

### 1. Extração Textual de PDFs (`pdf_extractor.py`)

* Ingestão direta dos arquivos digitais em PDF nativo via `pdfplumber`;
* Captura do texto página por página preservando quebras de linha e estrutura posicional;
* Injeção dinâmica de marcadores de controle estruturados `<PAGINA:N>`, permitindo rastreabilidade exata da fonte de cada atributo.

### 2. Segmentação e Normalização de Espécies (`species_segmenter.py`)

* Varredura do texto contínuo identificando o par editorial de cabeçalho:
  * `_RE_NOME_POPULAR`: Expressão regular para nomes populares compostos e acentuados;
  * `_RE_NOME_CIENTIFICO`: Expressão regular para nomenclatura binomial em latim (*Gênero* + *espécie*);
* **Lista de Bloqueio (`_TITULOS_IGNORAR`):** Mais de 50 títulos botânicos ignorados para evitar falsos positivos (ex: *"Crescimento e Produção"*, *"Características da Madeira"*, *"Biologia Reprodutiva"*);
* **Deduplicação Inteligente:** Mescla blocos de espécies com páginas fotográficas intermediárias;
* **Normalização (`normalizar`):** Expurga números de página avulsos, marcadores `<PAGINA:N>`, legendas iniciadas por `Foto:` e colapsa linhas em branco consecutivas.

### 3. Extração Estruturada via LLM (`llm_extractor.py`)

* Envio do texto da espécie para a API do **OpenRouter** com `temperature: 0` e `max_tokens: 4096`;
* **Structured Outputs com JSON Schema Estrito:** Utiliza o schema derivado dos modelos Pydantic (`strict: True`), garantindo respostas tipadas em conformidade com o modelo sem alucinações sintáticas;
* **Resiliência e Políticas de Falha:**
  * Falhas transitórias (5xx, timeouts): Retentativas com *exponential backoff* (até 3 tentativas);
  * Erros catastróficos (HTTP 429 - *rate limit*, HTTP 401 - *unauthorized*): Interrupção segura do pipeline com salvamento do log incremental;
  * Falha em espécie pontual: Registrada no relatório e o fluxo prossegue para a próxima espécie.

### 4. Correspondência e Escrita no GeoPackage (`gpkg_writer.py`)

* Localiza os registros correspondentes no `GeoDataFrame` por estratégia multinível:
  1. **Nível 1 (Chave Canônica Exata):** `para_chave_gpkg(nome_popular, nome_cientifico) == species_database_source`;
  2. **Nível 2 (Substring):** Nome científico normalizado contido no campo de origem;
  3. **Nível 3 (Fuzzy Matching):** `rapidfuzz.process.extractOne` com score de corte $\ge 75\%$;
* **Regra de Não-Regressão:** Valores já preenchidos no GPKG nunca são sobrescritos por valores `None` retornados pela LLM;
* O método `.flatten()` converte a estrutura aninhada do Pydantic em dicionário plano compatível com o formato relacional do GeoPackage.

### 5. Pós-Processamento Geoespacial Opcional (`postprocessing.py`)

Cadeia encadeada de operações espaciais via `--postprocess`:

1. **Reprojeção:** Converte para projeção métrica oficial do Brasil SIRGAS 2000 (EPSG:5880);
2. **Buffer Geodésico:** Infla cada nó pontual por um raio configurável (padrão: 50.000 m / 50 km);
3. **Dissolve Espacial:** Funde polígonos sobrepostos agrupando por `species_database_source`;
4. **Suavização de Chaikin (`_suavizar_geometria`):** Aplica algoritmo recursivo de corte de cantos (5 iterações, offset $0{,}25$), transformando polígonos com vértices angulares em curvas naturais representativas da área biogeográfica contínua.

### 6. Relatórios e Auditoria (`reporter.py`)

* Registro incremental em formato JSON Lines (`logs/run_<timestamp>-<uuid>.jsonl`);
* Rastreia métricas por espécie: campos preenchidos, total de campos, lista de campos nulos e payload de requisição;
* Exibição de sumário estatístico no terminal ao final do processamento.

---

## 🧬 Estrutura do Schema Pydantic (`AtributosEspecie`)

O modelo de domínio organiza mais de 40 atributos botânicos em 12 submodelos temáticos:

| Submodelo | Campos Principais | Uso no Planejamento Urbano |
| --- | --- | --- |
| `Identificacao` | `especie_cientifica`, `nome_popular`, `familia_botanica` | Chaves taxonômicas e catalogação |
| `Localizacao` | `latitude`, `longitude` | Coordenadas de amostragem |
| `Dimensoes` | `altura_minima_comum_m`, `altura_maxima_comum_m`, `dap_maximo_cm` | Compatibilidade de porte com calçada |
| `Morfologia` | `tipo_folhagem` (caduca/perene), `formato_copa`, `densidade_copa` | Sombreamento e retenção solar |
| `Fenologia` | `cor_flor`, `tamanho_flor`, floração por região (`sul`, `sudeste`, etc.) | Paisagismo e fenologia regional |
| `Fruto` | `tipo_fruto`, `forma_fruto`, dimensões (`mm`) | Risco de queda e entupimento de bueiros |
| `Infraestrutura` | `largura_minima_calcada_m`, `tipo_raiz`, `distancia_minima_tubulacao_m`, `altura_primeira_bifurcacao_m`, `conflito_fiacao_aerea` | **Filtros rígidos da Matriz de Decisão 2D/3D** |
| `ManejoUrbano` | `ritmo_crescimento`, `tolerancia_poda`, `resistencia_quebra`, `longevidade_media` | Custos de poda e risco de queda por vento |
| `Seguranca` | `possui_espinhos`, `alergenicidade_toxicidade`, `estabilidade_copa` | Segurança física de pedestres |
| `EcologiaLocal` | `biomas_ocorrencia`, `exigencia_luminosa`, `atracao_fauna` | Serviços ecossistêmicos e biodiversidade |
| `Estetica` | `cor_folhagem`, `valor_ornamental` | Qualificação estética urbana |
| `MetadadosIA` | `confianca_geral`, `observacoes` | Auditoria de IA |

---

## 🛠️ Instalação e Configuração

### Pré-requisitos

* Python 3.12+
* Gerenciador de pacotes [`uv`](https://docs.astral.sh/uv/)
* Chave de API do [OpenRouter](https://openrouter.ai)

```bash
# Clone e entre no diretório
cd extrair-info-especies-arboreas

# Sincronize as dependências com uv
uv sync

# Configure as variáveis de ambiente
cp .env.example .env
```

Edite `.env` e configure:

```ini
OPENROUTER_API_KEY="sk-or-v1-..."
LLM_MODEL_ID="openai/gpt-6-luna" # ou anthropic/claude-3.5-sonnet, etc.
```

---

## 🚀 Guia de Uso da CLI

### 1. Execução do Pipeline Completo

```bash
uv run python -m pipeline run \
  --pdf "caminho/para/livro_vol_1.pdf" \
  --gpkg "caminho/para/vol_1_consolidated.gpkg"
```

### 2. Modo Dry-Run (Pré-visualização sem escrita no disco)

```bash
uv run python -m pipeline run \
  --pdf "caminho/para/livro_vol_1.pdf" \
  --gpkg "caminho/para/vol_1_consolidated.gpkg" \
  --dry-run --verbose
```

### 3. Pipeline com Pós-Processamento Geoespacial (Chaikin Smoothing)

```bash
uv run python -m pipeline run \
  --pdf "livro.pdf" \
  --gpkg "vol_1_consolidated.gpkg" \
  --postprocess \
  --buffer-m 50000 \
  --target-crs "EPSG:5880"
```

### 4. Subcomando `segment` (Depuração de Regex sem custos de API)

Para inspecionar como as espécies e páginas estão sendo identificadas sem acionar a LLM:

```bash
uv run python -m pipeline segment --pdf "livro.pdf" --verbose
```

---

## 🧪 Testes Automatizados

O projeto conta com mais de 115 testes unitários e de integração:

```bash
# Executa todos os testes unitários
uv run pytest tests/unit/ -v

# Cobertura de código
uv run pytest tests/unit/ --cov=src/pipeline --cov-report=term-missing
```
