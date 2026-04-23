# ISSUE-001 — Scaffold do Projeto e Configuração de Ambiente

> **Spec:** SPEC-01 (Orquestrador)  
> **Dependências:** nenhuma  
> **Prioridade:** 🔴 Crítica (bloqueante para todas as demais)

---

## Do que se trata

Criação da estrutura de pastas do projeto, arquivos de configuração (`pyproject.toml`), variáveis de ambiente e scaffolding dos módulos Python vazios (com `__init__.py`) para que as demais issues possam ser desenvolvidas de forma independente.

---

## Tarefas

- [ ] Criar estrutura de diretórios:
  ```
  extrair-info-especies-arboreas/
  ├── src/
  │   └── pipeline/
  │       ├── __init__.py
  │       ├── orchestrator.py
  │       ├── pdf_extractor.py
  │       ├── species_segmenter.py
  │       ├── llm_extractor.py
  │       ├── gpkg_writer.py
  │       └── reporter.py
  ├── tests/
  │   ├── unit/
  │   └── integration/
  ├── prompts/
  │   └── extraction_prompt.txt
  ├── logs/
  ├── pyproject.toml
  ├── .env.example
  └── README.md
  ```
- [ ] Criar `pyproject.toml` com dependências: `pdfplumber`, `pydantic>=2`, `geopandas`, `fiona`, `httpx`, `typer`, `python-dotenv`, `rapidfuzz`
- [ ] Criar `.env.example` com `OPENROUTER_API_KEY=` e `LLM_MODEL_ID=openai/gpt-4o-mini`
- [ ] Criar `prompts/extraction_prompt.txt` com o template do system prompt (parametrizável)

---

## Cenários de Falha a Mitigar

- Falta de variável `OPENROUTER_API_KEY` no ambiente → validar no boot do orquestrador com mensagem clara
- Conflito de versões entre `geopandas` e `fiona` → fixar versões compatíveis no `pyproject.toml`

---

## Critérios de Aceite

- ✅ `python -m pipeline --help` exibe os argumentos esperados sem erro
- ✅ `pytest tests/` roda sem erros (mesmo sem testes ainda — estrutura válida)
- ✅ `.env.example` documenta todas as variáveis de ambiente necessárias
