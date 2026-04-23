# ISSUE-005 — Módulo de Extração de Atributos via LLM

> **Decisão Arquitetural (aprovada em 2026-04-14):** HTTP 429 (rate limit) do OpenRouter é **erro catastrófico** — encerra imediatamente toda a execução com mensagem explícita. Não há retry para este caso.

> **Spec:** SPEC-04  
> **Dependências:** ISSUE-002, ISSUE-004  
> **Prioridade:** 🟠 Alta

---

## Do que se trata

Implementação do módulo `pipeline.llm_extractor` responsável por enviar o `conteudo_normalizado` de cada `BlocoEspecie` a um modelo de linguagem via API (OpenRouter) e parsear a resposta JSON nos campos de `AtributosEspecie`.

---

## Tarefas

- [ ] Implementar `extrair_atributos(bloco: BlocoEspecie, contexto: ContextoExecucao) -> AtributosEspecie`
- [ ] Carregar system prompt e template de user prompt de `prompts/extraction_prompt.txt`
- [ ] Montar requisição HTTP para `https://openrouter.ai/api/v1/chat/completions` via `httpx`
  - Headers: `Authorization: Bearer {OPENROUTER_API_KEY}`
  - Body: `model`, `temperature: 0`, `max_tokens: 1024`, `messages: [system, user]`
- [ ] Parsear resposta: extrair JSON do campo `choices[0].message.content`
- [ ] Validar JSON: todos os 9 campos presentes (valores `null` são aceitos)
- [ ] Preencher `species_database_source` = `"{nome_cientifico} ({nome_popular})"` **sem** enviar à LLM
- [ ] Implementar retry: até 3 tentativas com backoff exponencial de 2s (usando `httpx` + loop manual)
- [ ] Em falha após 3 tentativas: retornar `AtributosEspecie` com todos os campos `None` (exceto `species_database_source`)
- [ ] Implementar exceção interna `ErroRespostaLLM` para casos de JSON malformado

---

## Cenários de Falha a Mitigar

| Falha | Comportamento |
|---|---|
| API key ausente/inválida → 401 | Lançar `ErroConfiguracaoLLM` no boot — não tentar processar |
| **Rate limit → 429** | 🔴 Lançar `ErroLimiteLLM` **imediatamente** — encerrar toda a pipeline com código de saída 2 e mensagem: `"ERRO CATASTRÓFICO: Limite de requisições da API atingido (HTTP 429). Aguarde antes de reexecutar."` **Não há retry.** |
| Timeout de rede | Retry com backoff; após 3x → `ERRO_LLM` no log (erro isolado, não catastrófico) |
| JSON malformado na resposta | Tentar extrair JSON via regex antes de desistir; registrar `ERRO_LLM` |
| Campo extra inesperado na resposta | Ignorar silenciosamente (Pydantic `extra="ignore"`) |
| Resposta em texto livre (sem JSON) | Registrar `ERRO_LLM`; retornar atributos nulos |

---

## Critérios de Aceite

- ✅ `extrair_atributos(bloco_luehea)` retorna `AtributosEspecie` com `porte_e_altura` não nulo
- ✅ `species_database_source == "Luehea divaricata (Açoita-Cavalo)"` sem interação com LLM
- ✅ Com API key inválida simulada, levanta `ErroConfiguracaoLLM` antes de processar qualquer bloco
- ✅ Com resposta JSON malformada mockada, retorna atributos nulos e não lança exceção não tratada
- ✅ Prompt é carregado de arquivo externo — alterar `prompts/extraction_prompt.txt` muda o comportamento sem alterar código
