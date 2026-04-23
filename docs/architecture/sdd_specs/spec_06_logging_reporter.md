# SPEC-06 — Módulo de Logging e Relatório de Execução

> **FRs Cobertos:** FR-09, FR-10  
> **Módulo:** `pipeline.reporter`

---

## 1. Responsabilidade

Este módulo é responsável por:
1. **Registrar** em tempo real o status de processamento de cada espécie.
2. **Exibir progresso** no terminal durante a execução.
3. **Gerar arquivo de log** persistido em disco ao final da execução.
4. **Suportar o modo dry-run** exibindo a prévia dos atributos extraídos no terminal sem escrita no GPKG.

---

## 2. Entidades

### `ResultadoExecucao`

| Campo | Tipo | Descrição |
|---|---|---|
| `run_id` | string | Identificador único da execução (ex: `20260414-abc123`) |
| `nome_cientifico` | string | Nome científico da espécie processada |
| `nome_popular` | string | Nome popular da espécie |
| `indice` | inteiro | Posição na sequência de espécies (1-indexed) |
| `total` | inteiro | Total de espécies identificadas no PDF |
| `status` | enum | Um de: `SUCESSO`, `ESPECIE_NAO_ENCONTRADA_NO_GPKG`, `ERRO_LLM`, `ERRO_PARSING` |
| `campos_preenchidos` | inteiro | Número de campos com valor não-nulo no `AtributosEspecie` |
| `campos_nulos` | lista de strings | Nomes dos campos que retornaram nulo |
| `timestamp` | datetime | Momento exato do processamento |
| `detalhes` | string ou nulo | Mensagem de erro detalhada, se aplicável |

---

## 3. Níveis de Status (Enum)

| Status | Quando Ocorre |
|---|---|
| `SUCESSO` | Espécie segmentada, atributos extraídos e registro atualizado no GPKG |
| `ESPECIE_NAO_ENCONTRADA_NO_GPKG` | Nome científico não localizou registro correspondente (FR-06) |
| `ERRO_LLM` | A LLM retornou resposta inválida após 3 tentativas (FR-05) |
| `ERRO_PARSING` | Falha na segmentação ou normalização do bloco de texto (FR-03/04) |

---

## 4. Saída no Terminal (Progresso em Tempo Real)

```
[INFO] Pipeline iniciada | run_id=20260414-abc123
[INFO] PDF: /caminho/livro.pdf | GPKG: /caminho/vol_1.gpkg
[INFO] Espécies identificadas: 47

[1/47] Processando: Luehea divaricata (Açoita-Cavalo)...
  ✅ SUCESSO — 9/10 campos preenchidos | campos nulos: [toxicidade_periculosidade]

[2/47] Processando: Holocalyx balansae (Alecrim)...
  ✅ SUCESSO — 10/10 campos preenchidos

...

[47/47] Processando: Mimosa scabrella (Bracatinga)...
  ⚠️  ESPECIE_NAO_ENCONTRADA_NO_GPKG — Registro não localizado. Pulando.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
RESUMO FINAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total de espécies: 47
  ✅ Sucesso:                    44 (93.6%)
  ⚠️  Não encontradas no GPKG:   2  (4.3%)
  ❌ Erros LLM:                  1  (2.1%)
  ❌ Erros de parsing:           0  (0.0%)

GPKG salvo em: /caminho/vol_1_consolidated_enriched.gpkg
Log salvo em:  /logs/run_20260414-abc123.json
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## 5. Formato do Arquivo de Log

O log deve ser persistido como **JSON Lines** (`.jsonl`) — uma entrada JSON por linha — para facilitar processamento programático posterior.

### Nome do arquivo
```
run_<YYYYMMDD>-<run_id_curto>.jsonl
Exemplo: run_20260414-abc123.jsonl
```

### Estrutura de cada linha
```json
{
  "run_id": "20260414-abc123",
  "timestamp": "2026-04-14T23:35:00-03:00",
  "indice": 1,
  "total": 47,
  "nome_cientifico": "Luehea divaricata",
  "nome_popular": "Açoita-Cavalo",
  "status": "SUCESSO",
  "campos_preenchidos": 9,
  "campos_nulos": ["toxicidade_periculosidade"],
  "detalhes": null
}
```

### Linha de metadados da execução (primeira linha do arquivo)
```json
{
  "tipo": "METADATA",
  "run_id": "20260414-abc123",
  "inicio": "2026-04-14T23:30:00-03:00",
  "pdf_path": "/caminho/livro.pdf",
  "gpkg_path": "/caminho/vol_1.gpkg",
  "dry_run": false,
  "modelo_llm": "openai/gpt-4o-mini"
}
```

---

## 6. Modo Dry-Run (FR-10)

Quando `--dry-run` está ativo:

- O bloco de atributos extraídos de cada espécie é **exibido no terminal** em formato YAML legível.
- Nenhum arquivo `.gpkg` é criado ou modificado.
- O arquivo de log ainda é gerado (com sufixo `_dry_run`).
- O resumo final indica claramente `[DRY-RUN] — Nenhum arquivo modificado`.

### Exemplo de saída dry-run por espécie
```
[DRY-RUN] 1/47: Luehea divaricata (Açoita-Cavalo)
  porte_e_altura:          "árvore de 3,5 a 15m; pode atingir 30m"
  formato_da_copa:         "larga e densa"
  sistema_radicular:       "base alargada com sapopemas"
  permanencia_das_folhas:  "caducifólia"
  ritmo_de_desenvolvimento: "lento"
  contem_bifurcacao_altura: "fuste geralmente curto, até 10m"
  floracao_periodo_e_cor:  "dezembro a julho; pétalas róseas a roxas"
  frutificacao_tamanho:    "abril a outubro; cápsula de 2 a 3 cm"
  toxicidade_periculosidade: null
  species_database_source: "Luehea divaricata (Açoita-Cavalo)"
```

---

## 7. Contrato da Interface

```
InicializarLogger(contexto: ContextoExecucao) → Logger

RegistrarResultado(logger: Logger, resultado: ResultadoExecucao) → void

ExibirProgresso(logger: Logger, resultado: ResultadoExecucao) → void

GerarRelatorioFinal(logger: Logger) → void

SalvarLog(logger: Logger, log_dir: caminho) → caminho_do_arquivo
```

---

## 8. Invariantes

- O log é escrito **incrementalmente** — cada resultado é persistido imediatamente após o processamento da espécie, não apenas ao final.
- Em caso de interrupção abrupta (Ctrl+C, crash), o log parcial já gravado permite retomar a análise.
- O `run_id` é único por execução e aparece em todas as linhas do log.
- O módulo não acessa PDF, GPKG ou LLM — apenas recebe e persiste `ResultadoExecucao`.
