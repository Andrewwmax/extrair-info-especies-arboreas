# ISSUE-008 — Orquestrador de Pipeline e Entry Point CLI

> **Spec:** SPEC-01  
> **Dependências:** ISSUE-003, ISSUE-004, ISSUE-005, ISSUE-006, ISSUE-007  
> **Prioridade:** 🟡 Média (integração final)

---

## Do que se trata

Implementação do `pipeline.orchestrator` e do entry point CLI (`__main__.py`). Este módulo conecta todos os módulos implementados nas issues anteriores, seguindo o fluxo definido na SPEC-01.

---

## Tarefas

### CLI (`__main__.py` ou `cli.py`)
- [ ] Implementar interface com `typer`:
  - `--pdf PATH` (obrigatório)
  - `--gpkg PATH` (obrigatório)
  - `--dry-run` (flag, padrão False)
  - `--output-dir PATH` (opcional)
  - `--log-dir PATH` (opcional, padrão `./logs/`)
  - `--verbose` (flag, padrão False)
- [ ] Gerar `run_id` = `f"{datetime.now():%Y%m%d}-{uuid4().hex[:6]}"`

### Validações de Boot
- [ ] Verificar existência dos arquivos `--pdf` e `--gpkg`
- [ ] Verificar variável `OPENROUTER_API_KEY` no ambiente (via `python-dotenv`)
- [ ] Verificar permissão de escrita em `--output-dir` e `--log-dir`
- [ ] Em qualquer falha de validação: exibir mensagem clara + `sys.exit(2)`

### Orquestração
- [ ] Instanciar e chamar módulos na ordem:
  1. `pdf_extractor.extrair_texto()` → `TextoBruto`
  2. `pdf_extractor.concatenar_com_marcadores()` → `str`
  3. `species_segmenter.segmentar()` → `list[BlocoEspecie]`
  4. `gpkg_writer.carregar_gpkg()` → `GeoDataFrame`
  5. `reporter.Reporter(contexto, total)` → inicializar logger
  6. `PARA CADA bloco`:
     - `species_segmenter.normalizar(bloco)`
     - `llm_extractor.extrair_atributos(bloco)`
     - SE NÃO dry-run: `gpkg_writer.localizar_registro()` + `gpkg_writer.atualizar_registro()`
     - `reporter.registrar(resultado)`
  7. SE NÃO dry-run: `gpkg_writer.exportar_gpkg()`
  8. `reporter.gerar_resumo()` + `reporter.salvar_log()`
- [ ] Tratar `KeyboardInterrupt` graciosamente: salvar log parcial + exibir mensagem

### Códigos de Saída
- `0` = todos os registros com SUCESSO
- `1` = execução concluída com ≥ 1 falha parcial
- `2` = falha na validação de boot (abortado antes de processar)

---

## Cenários de Falha a Mitigar

- `ErroExtracaoPDF` no boot → exibir erro + exit(2)
- `ErroCarregamentoGPKG` no boot → exibir erro + exit(2)
- **`ErroLimiteLLM` (HTTP 429)** → 🔴 erro catastrófico em qualquer ponto da pipeline:
  1. Salvar log parcial com os resultados já processados
  2. Exibir: `"ERRO CATASTRÓFICO: Limite de requisições da API atingido (HTTP 429). Aguarde antes de reexecutar."`
  3. Encerrar com exit(2) — **não continuar para a próxima espécie**
- Falha em espécie individual (`ERRO_LLM` comum) → `ResultadoExecucao(status=ERRO_LLM)` + continuar
- `KeyboardInterrupt` → log parcial salvo + exit(1)

---

## Critérios de Aceite

- ✅ `python -m pipeline --pdf livro.pdf --gpkg vol.gpkg --dry-run` imprime prévia sem criar arquivos
- ✅ Sem `OPENROUTER_API_KEY`, exibe mensagem clara e encerra com código 2
- ✅ `--pdf` ou `--gpkg` inexistente encerra com código 2 e mensagem descritiva
- ✅ Falha em 1 espécie não interrompe as demais; código de saída = 1
- ✅ Ao final, arquivo `*_enriched.gpkg` existe (modo normal) ou não existe (dry-run)
