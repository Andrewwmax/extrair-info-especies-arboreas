# SPEC-04 — Módulo de Extração de Atributos via LLM

> **FRs Cobertos:** FR-05  
> **Módulo:** `pipeline.llm_extractor`

---

## 1. Responsabilidade

Este módulo recebe um `BlocoEspecie` (com `conteudo_normalizado` preenchido) e utiliza um modelo de linguagem (via API externa) para extrair e estruturar os **10 atributos botânicos** definidos no schema do GeoPackage, retornando um objeto `AtributosEspecie`.

---

## 2. Entidades

### `AtributosEspecie`

| Campo | Tipo | Mapeamento GPKG | Descrição Solicitada à LLM |
|---|---|---|---|
| `porte_e_altura` | string ou nulo | `porte_e_altura` | Altura típica/máxima e descrição do porte (ex: "árvore de 3,5 a 15m, podendo atingir 30m") |
| `formato_da_copa` | string ou nulo | `formato_da_copa` | Forma da copa (ex: "larga e densa", "globosa", "aparasolada") |
| `sistema_radicular` | string ou nulo | `sistema_radicular` | Tipo de sistema radicular (ex: "base alargada com sapopemas") |
| `permanencia_das_folhas` | string ou nulo | `permanencia_das_folhas` | "caducifólia", "perenifólia" ou "semicaducifólia" |
| `ritmo_de_desenvolvimento` | string ou nulo | `ritmo_de_desenvolvimento` | "lento", "moderado" ou "rápido", com base no texto |
| `contem_bifurcacao_altura` | string ou nulo | `contem_bifurcacao_altura` | Altura da primeira bifurcação ou descrição do fuste |
| `floracao_periodo_e_cor` | string ou nulo | `floracao_periodo_e_cor` | Período de floração e cor predominante das flores |
| `frutificacao_tamanho` | string ou nulo | `frutificacao_tamanho` | Período de frutificação e dimensões/tipo do fruto |
| `toxicidade_periculosidade` | string ou nulo | `toxicidade_periculosidade` | Informações de toxicidade ou risco. Nulo se não mencionado. |
| `species_database_source` | string | `species_database_source` | Sempre: `"<nome_cientifico> (<nome_popular>)"` — preenchido diretamente pelo sistema, sem LLM |

---

## 3. Protocolo de Comunicação com a LLM

### 3.1. Estrutura da Requisição

```
SISTEMA (system prompt):
  "Você é um especialista em botânica. Analise o texto técnico de uma espécie
   arbórea fornecido e extraia as informações solicitadas em formato JSON estrito.
   Responda APENAS com o objeto JSON, sem explicações adicionais.
   Se uma informação não estiver presente no texto, retorne null para o campo."

USUÁRIO (user prompt):
  "Extraia os seguintes atributos do texto abaixo e retorne como JSON:
   {
     \"porte_e_altura\": ...,
     \"formato_da_copa\": ...,
     \"sistema_radicular\": ...,
     \"permanencia_das_folhas\": ...,
     \"ritmo_de_desenvolvimento\": ...,
     \"contem_bifurcacao_altura\": ...,
     \"floracao_periodo_e_cor\": ...,
     \"frutificacao_tamanho\": ...,
     \"toxicidade_periculosidade\": ...
   }

   TEXTO DA ESPÉCIE:
   ---
   <conteudo_normalizado do BlocoEspecie>
   ---"
```

### 3.2. Parâmetros da Requisição

| Parâmetro | Valor |
|---|---|
| `temperature` | `0` (determinístico) |
| `max_tokens` | `1024` |
| `response_format` | `json_object` (se suportado pelo modelo) |

### 3.3. Configuração do Modelo

O modelo utilizado deve ser configurável via variável de ambiente `LLM_MODEL_ID` (ex: `openai/gpt-4o-mini`, `google/gemini-flash-1.5`). O padrão pode ser definido no arquivo de configuração do projeto.

---

## 4. Validação da Resposta

Após receber a resposta da LLM:

1. Verificar se a resposta é um JSON válido.
2. Verificar se todos os 9 campos extraíveis estão presentes (valor pode ser `null`).
3. Rejeitar campos com valor diferente de `string` ou `null`.
4. Adicionar o campo `species_database_source` diretamente (sem LLM):
   - Valor: `"<nome_cientifico> (<nome_popular>)"`.

Se a resposta for inválida (JSON malformado ou campos ausentes), o módulo deve:
- Registrar erro `ERRO_LLM` no log.
- Retornar `AtributosEspecie` com todos os campos como `null` (exceto `species_database_source`).
- **Não** lançar exceção — falha controlada por log.

---

## 5. Contrato da Interface

### Entrada
```
ExtrairAtributos(bloco: BlocoEspecie) → AtributosEspecie
```

### Comportamento de Retry

Em caso de erro de rede (timeout, 5xx), o módulo deve realizar até **2 tentativas adicionais** (total de 3) com backoff exponencial de 2 segundos entre tentativas. Após 3 falhas, retorna atributos nulos e registra `ERRO_LLM`.

---

## 6. Invariantes

- `species_database_source` é **sempre** preenchido pelo sistema, nunca pela LLM.
- A LLM nunca altera o texto original — apenas interpreta.
- Valores `null` são legítimos e representam ausência de informação no texto da espécie.
- O prompt é carregado de arquivo de configuração externo (não hardcoded), exceto a estrutura JSON dos campos.
- O módulo não persiste nenhum dado — apenas retorna `AtributosEspecie`.
