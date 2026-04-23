# Descrição de Alto Nível do Produto

> **Documento gerado pela IA na Etapa 1 do SDD Workflow.**
> Revisado e aprovado pelo stakeholder em: 2026-04-14
> Data: 2026-04-14

---

## Visão Sistêmica Geral

O produto é um **pipeline de extração e enriquecimento de dados botânicos** que automatiza a leitura de livros técnicos em formato PDF sobre espécies arbóreas. O sistema identifica e segmenta automaticamente cada seção de espécie, extrai suas características textuais (descritores morfológicos, ecológicos e de uso), e escreve essas informações diretamente nos atributos de um arquivo GeoPackage (`.gpkg`) — possibilitando a visualização geoespacial das espécies em sistemas de informação geográfica (GIS).

Em síntese: **Livro PDF → Extração por Espécie → Parsing de Atributos (via LLM) → GeoPackage enriquecido**.

---

## Público-Alvo

| Perfil | Necessidade |
|---|---|
| **Pesquisadores de Botânica / Ecologia** | Agilizar a digitalização de informações de campo e científicas contidas em obras físicas/digitais |
| **Planejadores Urbanos** | Obter dados GIS prontos para uso em análise de arborização urbana e seleção de espécies |
| **Técnicos de GIS / Geoprocessamento** | Automatizar o enriquecimento semântico de camadas espaciais com dados descritivos de espécies |
| **Gestores de Dados Ambientais** | Garantir padronização e rastreabilidade entre fontes bibliográficas e bases de dados espaciais |

---

## Pilares do Produto

### 1. Segmentação Inteligente de PDF
O sistema identifica o início de cada espécie (página com **nome popular + nome científico**) e delimita seu término pela presença do marcador textual **"espécies afim"** ou pelo início da próxima espécie. Cada trecho é exportado como um PDF individual.

### 2. Extração Estruturada de Texto
O PDF segmentado é processado com `pdfplumber` / `PyPDF2` para extrair o conteúdo bruto. O texto é então estruturado em JSON, mapeando campos como nome, características morfológicas, habitat, uso e outros subtítulos da obra.

### 3. Parsing Semântico via LLM (OpenRouter)
Para lidar com a variabilidade de linguagem natural dos livros técnicos, um modelo de linguagem (LLM via OpenRouter) interpreta e preenche um schema Pydantic padronizado de atributos da espécie — garantindo consistência entre volumes.

### 4. Enriquecimento de GeoPackage
O sistema carrega o `.gpkg` do volume correspondente, localiza o registro da espécie e escreve os atributos extraídos nas colunas adequadas. O resultado é salvo como um novo `.gpkg` versionado.

### 5. Interface CLI
Todo o fluxo é acionado por linha de comando, recebendo como entrada o arquivo PDF do livro e o `.gpkg` correspondente. Projetado para execução em lote (batch) e integração futura com pipelines de CI/CD.

---

## Perguntas Fundamentais

1. **Como o sistema sabe qual volume do `.gpkg` corresponde ao livro?** O usuário passa ambos via CLI, ou existe uma convenção de nomenclatura?
2. **O schema de atributos do `.gpkg` é fixo ou evolui por volumes?** Novos campos (altura, tipo de copa, sistema radicular, fenologia) já precisam estar no schema inicial ou são adicionados incrementalmente?
3. **Como o sistema lida com livros cujo layout de páginas de espécie varia?** Existe uma regra de fallback se o marcador de início/fim não for encontrado com precisão?
4. **A integração com LLM (OpenRouter) é mandatória em todos os casos?** Ou existe um fallback determinístico (regex/NLP local) quando a LLM não está disponível?
5. **Qual é o critério de sucesso de uma extração?** Integridade mínima de campos preenchidos? Ausência de erros de parsing?

---

## Respostas do Stakeholder ✅

| # | Questão | Resposta |
|---|---|---|
| Q1 | Formato do PDF | **Nativo** — sem necessidade de OCR |
| Q2 | Início da espécie | **Duas linhas em branco** seguidas do nome científico (linha 1) e nome popular (linha 2). Ex: `\n\nLuehea divaricata\nAçoita-Cavalo` |
| Q3 | Fim da espécie | A seção **"Espécies Afins"** encerra o bloco; o próximo bloco começa com **duas linhas em branco** + nome científico + nome popular da espécie seguinte. Números de página isolados (ex: `58`, `59`) estão presentes ao longo do texto e podem servir de âncora adicional. |
| Q4 | GeoPackage | **O `.gpkg` já tem todos os registros e colunas criados** — só precisa preencher os atributos. Schema confirmado (11 colunas de atributos): `porte_e_altura`, `formato_da_copa`, `sistema_radicular`, `permanencia_das_folhas`, `ritmo_de_desenvolvimento`, `contem_bifurcacao_altura`, `floracao_periodo_e_cor`, `frutificacao_tamanho`, `toxicidade_periculosidade`, `species_database_source`. |
| Q6 | FastAPI | **Fora do escopo** — stack foi reduzida |
| Q7 | PostgreSQL | **Fora do escopo** — stack foi reduzida |

---

## Stack Definitiva (Reduzida)

| Camada | Solução |
|---|---|
| Linguagem | Python 3.12+ |
| Leitura de PDF | `pdfplumber` |
| Schema e validação | `Pydantic` |
| Leitura/escrita GeoPackage | `geopandas` + `fiona` |
| Parsing semântico | LLM via `openrouter` (API) |
| Interface | CLI (`argparse` / `typer`) |

> FastAPI, PostgreSQL, SQLAlchemy e Alembic foram **removidos** do escopo por estarem superdimensionados para o objetivo principal.

## Próximo Passo

✅ Stakeholder validou todas as questões. Prosseguindo para o **Passo 2: Geração do PRD**.
