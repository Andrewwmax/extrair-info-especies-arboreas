# ISSUE-002 — Modelos Pydantic de Domínio

> **Spec:** SPEC-02, SPEC-03, SPEC-04, SPEC-05, SPEC-06  
> **Dependências:** ISSUE-001  
> **Prioridade:** 🔴 Crítica (bloqueante para implementação de todos os módulos)

---

## Do que se trata

Definição de todos os modelos de dados (schemas Pydantic) que circulam entre os módulos da pipeline. Esses modelos são o "contrato" compartilhado — todos os módulos dependem deles.

---

## Modelos a Implementar

### `PaginaBruta`
```
numero_pagina: int
numero_pagina_livro: int | None
conteudo: str
```

### `TextoBruto`
```
paginas: list[PaginaBruta]
total_paginas: int
pdf_path: Path
```

### `BlocoEspecie`
```
nome_cientifico: str
nome_popular: str
pagina_inicio: int | None
pagina_fim: int | None
conteudo_bruto: str
conteudo_normalizado: str
indice_na_lista: int
```

### `AtributosEspecie`
```
porte_e_altura: str | None
formato_da_copa: str | None
sistema_radicular: str | None
permanencia_das_folhas: str | None
ritmo_de_desenvolvimento: str | None
contem_bifurcacao_altura: str | None
floracao_periodo_e_cor: str | None
frutificacao_tamanho: str | None
toxicidade_periculosidade: str | None
species_database_source: str  # sempre preenchido pelo sistema
```

### `StatusExecucao` (Enum)
```
SUCESSO
ESPECIE_NAO_ENCONTRADA_NO_GPKG
ERRO_LLM
ERRO_PARSING
```

### `ResultadoExecucao`
```
run_id: str
nome_cientifico: str
nome_popular: str
indice: int
total: int
status: StatusExecucao
campos_preenchidos: int
campos_nulos: list[str]
timestamp: datetime
detalhes: str | None
```

### `ContextoExecucao`
```
pdf_path: Path
gpkg_path: Path
output_dir: Path
log_dir: Path
dry_run: bool
verbose: bool
run_id: str
```

---

## Cenários de Falha a Mitigar

- Campo obrigatório ausente na resposta da LLM → `AtributosEspecie` com `None` nos campos opcionais (nunca lançar exceção de validação para campos nulos)
- `species_database_source` deve ter validador que garante formato `"<cientifico> (<popular>)"`

---

## Critérios de Aceite

- ✅ Todos os modelos importáveis de `pipeline.models`
- ✅ `AtributosEspecie.model_validate({"porte_e_altura": None, ...})` não levanta erro
- ✅ `StatusExecucao` é um `StrEnum` com os 4 valores definidos
- ✅ `ContextoExecucao` é imutável (`model_config = ConfigDict(frozen=True)`)
