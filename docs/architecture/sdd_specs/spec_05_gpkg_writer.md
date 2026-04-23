# SPEC-05 — Módulo de Correspondência e Escrita no GeoPackage

> **FRs Cobertos:** FR-06, FR-07, FR-08  
> **Módulo:** `pipeline.gpkg_writer`

---

## 1. Responsabilidade

Este módulo é responsável por:
1. **Localizar** o registro correspondente no GeoPackage com base no nome científico da espécie (FR-06).
2. **Atualizar** os atributos do registro com os valores extraídos pela LLM (FR-07).
3. **Exportar** o GeoPackage modificado como um novo arquivo com sufixo `_enriched` (FR-08).

---

## 2. Entidades

### `RegistroGPKG`

| Campo | Tipo | Descrição |
|---|---|---|
| `fid` | inteiro | Identificador único do feature no GeoPackage |
| `geom` | geometria | Ponto geográfico (WGS84 / EPSG:4326) |
| `id` | inteiro | ID da espécie no banco legado |
| `species_database_source` | string | Nome científico + nome popular (chave de busca) |
| + 9 colunas de atributos | string ou nulo | Os campos a serem preenchidos |

---

## 3. Algoritmo de Correspondência (FR-06)

O sistema deve localizar o registro no GPKG pelo campo `species_database_source` ou por busca direta no texto do campo.

### Estratégia de Busca (em ordem de prioridade)

```
1. Busca exata no campo `species_database_source`:
   - Normalizar ambos os lados: lowercase, remover espaços duplos.
   - Verificar se o nome científico da espécie está contido no valor do campo.

2. Se não encontrado: busca por similaridade de nome científico:
   - Comparar nome_cientifico do BlocoEspecie com o início do campo species_database_source.
   - Aceitar correspondência se o score de similaridade for ≥ 0.90 (distância de Levenshtein normalizada).

3. Se ainda não encontrado: registrar ESPECIE_NAO_ENCONTRADA_NO_GPKG no log.
   - Não lançar exceção — continuar para a próxima espécie.
```

### Normalização do Nome Científico (para busca)

- Converter para lowercase.
- Remover acentos (normalizar Unicode para ASCII).
- Remover tokens de autoria (ex: `Mart.`, `Zucc.`, `Willd.`) para a busca, mantendo-os no valor escrito.

---

## 4. Algoritmo de Atualização (FR-07)

Após localizar o registro correspondente:

```
PARA CADA campo em AtributosEspecie:
  SE valor não é nulo:
    Atualizar campo correspondente no RegistroGPKG.
  SENÃO:
    Manter o valor existente no campo (não sobrescrever com NULL valores já preenchidos).
```

**Regra de não-regressão:** Se um campo já possui valor no GPKG e a LLM retorna `null`, o valor existente é preservado. Somente valores retornados pela LLM sobrescrevem os existentes.

---

## 5. Algoritmo de Exportação (FR-08)

```
NOME DO ARQUIVO DE SAÍDA:
  <nome_original>_enriched.<extensão>
  Ex: vol_1_consolidated_enriched.gpkg

LOCALIZAÇÃO:
  Mesmo diretório do arquivo original, OU
  Diretório especificado via --output-dir na CLI.

PROCESSO:
  1. Criar cópia completa do GeoPackage original em memória.
  2. Aplicar todas as atualizações dos registros processados.
  3. Salvar o arquivo resultante no caminho de saída.
  4. O arquivo original NUNCA é modificado.
```

---

## 6. Contrato da Interface

### Funções Públicas

```
CarregarGPKG(gpkg_path: caminho) → ConjuntoRegistros

LocalizarRegistro(
  conjunto: ConjuntoRegistros,
  nome_cientifico: string
) → RegistroGPKG ou null

AtualizarRegistro(
  registro: RegistroGPKG,
  atributos: AtributosEspecie
) → RegistroGPKG (atualizado em memória)

ExportarGPKG(
  conjunto: ConjuntoRegistros,
  output_path: caminho
) → void
```

### Comportamento em Modo Dry-Run

- `CarregarGPKG` e `LocalizarRegistro` são executados normalmente.
- `AtualizarRegistro` é simulado (log apenas, sem modificação).
- `ExportarGPKG` **não é chamado**.

---

## 7. Invariantes

- O arquivo `.gpkg` original nunca é sobrescrito.
- O módulo carrega o GeoPackage **uma única vez** no início da execução e mantém em memória durante todo o processamento.
- O GeoPackage exportado contém **todos os registros originais**, incluindo os não processados (sem modificação nos não processados).
- A geometria (coluna `geom`) nunca é modificada por este módulo.
- O CRS do GeoPackage de saída é idêntico ao do arquivo original (EPSG:4326).
