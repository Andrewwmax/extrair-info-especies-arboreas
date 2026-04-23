# SPEC-01 — Orquestrador de Pipeline e Interface CLI

> **FRs Cobertos:** FR-01  
> **Módulo:** `pipeline.orchestrator` + ponto de entrada CLI

---

## 1. Responsabilidade

Este módulo é o **ponto de entrada único** do sistema. Ele:
- Recebe e valida os argumentos de linha de comando.
- Instancia e coordena a execução sequencial de todos os módulos da pipeline.
- Propaga o contexto de execução (modo dry-run, caminhos de arquivo) para todos os submódulos.
- Coleta e agrega os `ResultadoExecucao` de cada espécie.
- Finaliza o processo com código de saída adequado (0 = sucesso, 1 = falha parcial, 2 = falha total).

---

## 2. Interface de Entrada (CLI)

### Argumentos Obrigatórios

| Argumento | Tipo | Descrição |
|---|---|---|
| `--pdf` | caminho de arquivo | Caminho absoluto ou relativo para o arquivo `.pdf` do livro |
| `--gpkg` | caminho de arquivo | Caminho absoluto ou relativo para o arquivo `.gpkg` do volume |

### Argumentos Opcionais

| Argumento | Tipo | Padrão | Descrição |
|---|---|---|---|
| `--dry-run` | flag booleana | `false` | Executa a pipeline sem escrever no `.gpkg` |
| `--output-dir` | caminho de diretório | mesmo diretório do `--gpkg` | Diretório onde o GPKG enriquecido será salvo |
| `--log-dir` | caminho de diretório | `./logs/` | Diretório onde o arquivo de log será salvo |
| `--verbose` | flag booleana | `false` | Exibe progresso detalhado no terminal |

---

## 3. Validações de Entrada

Antes de iniciar a pipeline, o orquestrador deve verificar:

1. O arquivo `--pdf` existe e tem extensão `.pdf`.
2. O arquivo `--gpkg` existe e tem extensão `.gpkg`.
3. O diretório de saída (se informado) existe e tem permissão de escrita.
4. A chave de API da LLM está disponível como variável de ambiente (`OPENROUTER_API_KEY`).

Em caso de falha em qualquer validação, o sistema deve exibir mensagem de erro descritiva e encerrar com código 2 (sem iniciar processamento).

---

## 4. Fluxo de Orquestração

```
INÍCIO
  ├── Validar argumentos e ambiente
  ├── Inicializar Logger (SPEC-06)
  ├── Extrair texto do PDF → TextoBruto (SPEC-02)
  ├── Segmentar texto em blocos → Lista<BlocoEspecie> (SPEC-03)
  ├── PARA CADA BlocoEspecie:
  │     ├── Extrair atributos via LLM → AtributosEspecie (SPEC-04)
  │     ├── SE NÃO dry-run:
  │     │     └── Escrever no GPKG (SPEC-05)
  │     └── Registrar ResultadoExecucao no Logger (SPEC-06)
  ├── SE NÃO dry-run:
  │     └── Exportar GPKG enriquecido (SPEC-05)
  ├── Gerar relatório final (SPEC-06)
  └── Encerrar com código de saída
FIM
```

---

## 5. Contexto de Execução

O orquestrador deve criar e distribuir um objeto imutável de **contexto** contendo:

| Campo | Tipo | Descrição |
|---|---|---|
| `pdf_path` | caminho | Caminho do PDF de entrada |
| `gpkg_path` | caminho | Caminho do GPKG de entrada |
| `output_dir` | caminho | Diretório de saída |
| `log_dir` | caminho | Diretório de log |
| `dry_run` | booleano | Indica modo dry-run |
| `verbose` | booleano | Indica modo verbose |
| `run_id` | string | Identificador único da execução (timestamp + UUID curto) |

---

## 6. Contrato de Saída

```
Saída normal (stdout):
  [INFO] Iniciando pipeline: run_id=20260414-abc123
  [INFO] PDF carregado: /caminho/livro.pdf
  [INFO] GPKG carregado: /caminho/vol_1.gpkg
  [INFO] Espécies identificadas: 47
  [PROGRESSO] Processando 1/47: Luehea divaricata...
  [OK] 1/47: Luehea divaricata — 9/10 campos preenchidos
  ...
  [RESUMO] 45 sucesso | 2 falha | GPKG salvo em /caminho/vol_1_enriched.gpkg

Saída dry-run (stdout):
  [DRY-RUN] Nenhum arquivo foi modificado.
  [DRY-RUN] Prévia dos atributos extraídos exibida no terminal.
```

---

## 7. Invariantes

- A pipeline **nunca** sobrescreve o arquivo `.gpkg` original.
- Uma falha em uma espécie não interrompe o processamento das demais.
- O `run_id` é único por execução e aparece no nome do arquivo de log.
