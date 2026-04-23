# Descrição do Problema

Este documento é preenchido no INÍCIO absoluto do projeto pela equipe de produto (ou stakeholder). É o principal input para que a IA dispare a esteira SDD (Spec Driven Design).

---

## Título do Produto / Projeto

- Extrair Informações das Espécies Arbóreas

## Como o Sistema funciona atualmente? Dores (Pain Points)

- Atualmente precisamos procurar manualmente por cada espécie em seu texto para encontrar uma determinada caracteristica, sendo um trabalho lento e massante
- Precisamos automatizar a leitura de cada artefato (seção da espécie), e preencher arquivos gpkg (geopackage) para obter essas informações de modo a serem usadas em sistemas de posicionamento para visualização de espécies arbóreas.

## Visão da Solução que Queremos Criar

A partir de um livro, devemos ler o conteúdo, quebrar em espécies e definir marcadores, encontrar no texto subtitulos e palavras chave para definir o que deve ser armazenado.

## Casos de Uso Críticos

1. O usuário ao executar o código, deve passar via cmdline, um arquivo com o livro.
2. O sistema deve encontrar e separar em pdf's, cada trecho, com as caracteristicas da espécie, que começa com uma página que contém apenas o nome popular e o nome cientifico da espécie, marcar o inicio do trecho da espécie e prosseguir até encontrar o marcador "espécies afim", verificando se a próxima espécie já está como próximo texto.
3. O sistema exporta esse pdf com apenas o trecho da espécie.
4. O sistema extrai o texto em formato json.
5. O sistema carrega o gpkg do volume do livro.
6. O sistema parsea as informações extraidas do livro, e escreve nas propriedades referentes a ela no gpkg. (aqui pode haver uma necessidade de usar uma llm integrada do openrouter.)
7. o sistema salva um novo gpkg com as novas informações.

### Novas features

1. Processamento para o arquivo de saída enriquecido, fazendo o uma reprojeção, bufferização, dissolver e suavizar. (Arquivo com processamento em python no qgis para servir de base em `docs/base_feat/point_converter_ocurrency_area_reproj_5880.py`)

## Restrições ou Contextos Extras

- verifique o arquivo `stack.md`
