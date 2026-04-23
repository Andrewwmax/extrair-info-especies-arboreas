# ISSUE-006 — Módulo de Correspondência e Escrita no GeoPackage

> **Spec:** SPEC-05  
> **Dependências:** ISSUE-002, ISSUE-005  
> **Prioridade:** 🟠 Alta

---

## Do que se trata

Implementação do módulo `pipeline.gpkg_writer` com três responsabilidades: carregar o GeoPackage em memória, localizar registros por nome científico (com busca fuzzy), atualizar os atributos extraídos e exportar o arquivo enriquecido.

---

## Tarefas

### Carregamento
- [ ] Implementar `carregar_gpkg(gpkg_path: Path) -> GeoDataFrame`
- [ ] Validar que o arquivo `.gpkg` contém a layer esperada e as colunas necessárias
- [ ] Manter o `GeoDataFrame` em memória durante toda a execução (carregar uma única vez)

### Correspondência (FR-06)
- [ ] Implementar `localizar_registro(gdf: GeoDataFrame, nome_cientifico: str) -> int | None`
  - Retorna o índice (posição no DataFrame) do registro correspondente, ou `None`
- [ ] Estratégia 1 — busca por substring normalizada no campo `species_database_source`
  - Normalizar: lowercase + remover acentos + remover tokens de autoria (ex: `Mart.`)
- [ ] Estratégia 2 — se não encontrado: `rapidfuzz.process.extractOne` contra todos os valores de `species_database_source`
  - Aceitar se `score >= 90`
- [ ] Se nenhuma estratégia encontrar: retornar `None`

### Atualização (FR-07)
- [ ] Implementar `atualizar_registro(gdf: GeoDataFrame, idx: int, atributos: AtributosEspecie) -> None`
- [ ] Sobrescrever apenas campos com valor não-nulo no `AtributosEspecie`
- [ ] Preservar valores existentes no GPKG para campos onde LLM retornou `None`

### Exportação (FR-08)
- [ ] Implementar `exportar_gpkg(gdf: GeoDataFrame, output_path: Path) -> None`
- [ ] Salvar usando `geopandas.to_file(driver="GPKG")`
- [ ] Nunca sobrescrever o arquivo original
- [ ] Garantir que CRS de saída = CRS de entrada (EPSG:4326)

---

## Cenários de Falha a Mitigar

| Falha | Comportamento |
|---|---|
| GPKG corrompido / sem layer | Lançar `ErroCarregamentoGPKG` no boot |
| Coluna esperada ausente no GPKG | Log de aviso; pular coluna (não falhar) |
| Dois registros com mesmo nome científico | Usar o primeiro encontrado; log de aviso `DUPLICATA_GPKG` |
| Escrita falha por permissão no disco | Lançar `ErroExportacaoGPKG` com caminho e motivo |
| Modo dry-run ativo | `atualizar_registro` e `exportar_gpkg` não são chamados |

---

## Critérios de Aceite

- ✅ `localizar_registro(gdf, "Luehea divaricata")` retorna índice válido (não `None`)
- ✅ `localizar_registro(gdf, "luehea divaricata")` (lowercase) também retorna o mesmo índice
- ✅ `localizar_registro(gdf, "Especie Inexistente")` retorna `None`
- ✅ Após `atualizar_registro`, campo `porte_e_altura` no GDF contém o valor da LLM
- ✅ Campo já preenchido no GPKG não é sobrescrito quando LLM retorna `None`
- ✅ `exportar_gpkg` cria arquivo `*_enriched.gpkg` sem modificar o original
- ✅ CRS do arquivo exportado é EPSG:4326
