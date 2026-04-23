# ISSUE-004 — Módulo de Segmentação por Espécie

> **Spec:** SPEC-03  
> **Dependências:** ISSUE-002, ISSUE-003  
> **Prioridade:** 🔴 Alta

---

## Do que se trata

Implementação do módulo `pipeline.species_segmenter` com as duas responsabilidades definidas na SPEC-03: (1) **segmentar** o texto contínuo em blocos por espécie usando o padrão `\n\n + nome científico + nome popular`, e (2) **normalizar** cada bloco removendo ruído de extração.

---

## Tarefas

### Segmentação
- [ ] Implementar `segmentar(texto_continuo: str) -> list[BlocoEspecie]`
- [ ] Compilar regex de detecção de delimitador de espécie:
  - Duas ou mais linhas em branco consecutivas
  - Linha com padrão binomial: `^[A-ZÁÀÂÃÉÈÊÍÏÓÔÕÚÇÑ][a-záàâãéèêíïóôõúçñ]+ [a-záàâãéèêíïóôõúçñ]+`
  - Linha seguinte com nome popular (não numérica, não termina com `:`)
- [ ] Extrair `pagina_inicio` e `pagina_fim` via marcadores `<PAGINA:N>` no trecho
- [ ] Descartar silenciosamente texto anterior ao primeiro delimitador válido
- [ ] Atribuir `indice_na_lista` incremental (0-based)

### Normalização
- [ ] Implementar `normalizar(bloco: BlocoEspecie) -> BlocoEspecie`
- [ ] Remover linhas que são inteiros isolados (marcadores de página do livro)
- [ ] Remover linhas `<PAGINA:N>`
- [ ] Remover linhas começando com `"Foto:"`
- [ ] Remover linha imediatamente anterior a uma linha `"Foto:"` (descrição de imagem)
- [ ] Remover repetições do par `NomeCientifico\nNomePopular` dentro do bloco
- [ ] Recolher múltiplos `\n\n\n+` para `\n\n`
- [ ] Strip de espaços em cada linha

---

## Cenários de Falha a Mitigar

- Nenhum delimitador encontrado no texto → retornar lista vazia + log `AVISO_SEM_ESPECIES`
- Nome científico com três tokens (ex: `Luehea divaricata Mart.`) → aceitar se terceiro token é abreviatura com ponto ou nome próprio capitalizado
- Linha de descrição de foto sem linha `"Foto:"` subsequente → não remover (preservar texto válido)
- Nome popular com hífen ou acento (ex: `Açoita-Cavalo`) → regex deve aceitar `[\w\-\s]` com Unicode

---

## Critérios de Aceite

- ✅ `segmentar(texto)` retorna ≥ 1 bloco para o arquivo `exemplo_texto_extraido.txt`
- ✅ `BlocoEspecie` de `Luehea divaricata` tem `nome_cientifico == "Luehea divaricata"` e `nome_popular == "Açoita-Cavalo"`
- ✅ `conteudo_normalizado` não contém linhas como `"58"`, `"Foto: Paulo Ernani R. Carvalho"`, `"Árvore (Teixeira Soares, PR)"`
- ✅ `conteudo_normalizado` não contém o cabeçalho `"Luehea divaricata\nAçoita-Cavalo"` repetido
- ✅ Texto anterior ao primeiro delimitador é descartado (ex: seção de índice/legendas)
