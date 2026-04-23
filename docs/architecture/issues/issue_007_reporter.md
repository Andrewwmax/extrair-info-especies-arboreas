# ISSUE-007 — Módulo de Logging e Reportagem

> **Spec:** SPEC-06  
> **Dependências:** ISSUE-002  
> **Prioridade:** 🟡 Média

---

## Do que se trata

Implementação do módulo `pipeline.reporter` responsável por exibir progresso em tempo real no terminal e persistir o log de execução como arquivo JSONL incremental em disco.

---

## Tarefas

- [ ] Implementar classe `Reporter` com:
  - `__init__(self, contexto: ContextoExecucao, total_especies: int)`
  - `registrar(self, resultado: ResultadoExecucao) -> None` — grava linha JSONL + exibe no terminal
  - `gerar_resumo(self) -> None` — exibe bloco de resumo final no terminal
  - `salvar_log(self) -> Path` — flush final + retorna caminho do arquivo de log
- [ ] Inicializar arquivo JSONL com linha de metadados da execução (run_id, paths, modelo, timestamp de início)
- [ ] Gravar cada `ResultadoExecucao` como linha JSON imediatamente após o processamento (não em batch)
- [ ] Exibir progresso formatado no terminal com ícones (`✅`, `⚠️`, `❌`)
- [ ] Implementar modo verbose: exibe campos preenchidos/nulos de cada espécie

### Modo Dry-Run
- [ ] Em `dry_run=True`: após extração LLM, imprimir no terminal os atributos em formato YAML legível
- [ ] Gravar log com sufixo `_dry_run` no nome do arquivo
- [ ] Resumo final exibe `[DRY-RUN] Nenhum arquivo modificado`

---

## Cenários de Falha a Mitigar

| Falha | Comportamento |
|---|---|
| Diretório de log sem permissão de escrita | Lançar `ErroConfiguracaoLog` no boot |
| Falha ao gravar linha individual | Log no stderr; continuar execução (não interromper pipeline) |
| Interrupção por Ctrl+C | Log parcial já gravado é válido; não corromper JSONL |

---

## Critérios de Aceite

- ✅ Após processar 2 espécies, arquivo JSONL contém 3 linhas (1 metadata + 2 resultados)
- ✅ `registrar()` grava linha JSONL antes de retornar (não em batch)
- ✅ Cada linha do JSONL é um JSON válido e independente
- ✅ Em `dry_run=True`, nenhum arquivo `.gpkg` é criado; log tem sufixo `_dry_run`
- ✅ `gerar_resumo()` exibe contagens corretas de sucesso/falha
