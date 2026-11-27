# Fake Jus Data Scraping

Este repositório reúne scripts e datasets usados para coletar, filtrar e consolidar notícias reais e falsas relacionadas ao âmbito judiciário brasileiro. O fluxo foi pensado para montar um dataset binário e balanceado, em que:

- `classification = 0`: notícia real;
- `classification = 1`: notícia falsa.

As notícias reais são coletadas do G1 e as notícias falsas são coletadas do Boatos.org. Depois da coleta, os dados passam por uma filtragem automática por termos ligados ao Judiciário, por uma revisão manual e, por fim, por um merge com undersampling das notícias reais.

## Fluxo

```text
scraping  ->  filtering (automático)  ->  revisão manual  ->  merging (limpeza + undersampling)
```

## Estrutura do projeto

```text
fake-jus-data-scraping/
|-- scraping/
|   |-- reais-g1/
|   |   |-- g1-scraper.py
|   |   `-- clean/
|   `-- fakes-boatos.org/
|       |-- boatos-scraper.py
|       |-- raw/
|       `-- clean/
|-- filtering/
|   |-- data_filtering.py
|   `-- filtered_datasets/
`-- merging/
    |-- data_merging.py
    `-- merged_data/
```

## Scripts

### `scraping/reais-g1/g1-scraper.py`

Coleta notícias reais usando a API de busca da Globo. O script consulta uma lista de termos relacionados ao Judiciário, como tribunais, ramos da Justiça, órgãos, cargos e nomes de ministros.

Principais etapas:

- envia requisições para `https://busca.globo.com/v1/search`, em páginas de 20 resultados, até 300 resultados por termo;
- mantém apenas resultados cujo `publisher` é `G1`;
- ignora resultados classificados como vídeo;
- extrai `link`, `date`, `title`, `subtitle`, `body` e `section`;
- define `classification = 0`;
- remove duplicatas por link e depois por título + corpo;
- remove registros sem corpo textual;
- salva um CSV com o padrão `g1_judiciario_<data>_clean_fullterms.csv`.

Observação: este script salva o CSV no diretório atual de execução. Para manter o padrão do repositório, execute a partir de `scraping/reais-g1/clean` ou mova o arquivo gerado para essa pasta.

### `scraping/fakes-boatos.org/boatos-scraper.py`

Coleta notícias falsas a partir das páginas de busca do Boatos.org. O script usa os mesmos termos relacionados ao Judiciário e percorre as páginas de resultados para encontrar links de artigos.

Principais etapas:

- busca links no Boatos.org para cada termo pesquisado;
- acessa cada artigo encontrado;
- identifica se o título indica boato por padrões como `#boato`, `é falso`, `é falsa`, `é mentira`, `não é verdade` e `não é real`;
- extrai os trechos da mensagem falsa a partir de spans destacados em vermelho, `blockquote` e marcadores de versão (`Versão 1:`, `Versão 2:` etc.); se nada for encontrado, usa a descrição do artigo;
- separa transcrições quando aparecem marcadores como `Transcrição:`, `Texto:` ou `Texto no site:`;
- define `classification = 1` para textos classificados como boato;
- salva a versão bruta em `scraping/fakes-boatos.org/raw` (`boatos_raw_<data>_fullterms.csv`);
- salva a versão limpa em `scraping/fakes-boatos.org/clean` (`boatos_clean_<data>_fullterms.csv`): troca `timestamp` por `date`, mantém só fakes com texto e remove textos duplicados;
- salva também `not_fake_review_<data>_fullterms.csv`, com os artigos que não foram classificados automaticamente como fake, para revisão manual.

Observações:

- o script usa caminhos relativos, então deve ser executado a partir da raiz `fake-jus-data-scraping`;
- um mesmo artigo pode gerar várias linhas, uma para cada versão da mensagem falsa. Por isso, várias linhas podem compartilhar o mesmo `link`.

### `filtering/data_filtering.py`

Filtra os datasets coletados para manter somente linhas que tenham relação com o Judiciário. O script normaliza os textos antes da busca, removendo acentos, convertendo para letras minúsculas e padronizando espaços e hífens.

Principais etapas:

- lê os CSVs limpos gerados na etapa de scraping;
- nas fakes, procura nas colunas `title` + `text`; nas reais, somente em `subtitle`;
- procura termos de tribunais, órgãos, ramos da Justiça, cargos e nomes de ministros, sempre como palavra inteira (por exemplo, `tre` não é encontrado dentro de `entre`);
- trata separadamente os termos `juiz`, `juíza`, `juízes` e `juízas`;
- marca `curadoria_manual = True` quando a linha contém apenas termo de juiz, sem outro termo principal do Judiciário;
- marca `menciona_juiz_de_fora = True` quando há possível menção à cidade de Juiz de Fora (`juiz de fora` ou `jf`);
- adiciona a coluna `termos_encontrados`;
- salva os resultados em `filtering/filtered_datasets` (`fakes_filtradas.csv` e `reais_filtradas.csv`).

### Revisão manual

Após a filtragem automática, foi feita uma revisão manual dos arquivos filtrados, com atenção especial às linhas marcadas em `curadoria_manual` e `menciona_juiz_de_fora`. Essa revisão gerou os arquivos:

- `filtering/filtered_datasets/fakes_filtradas_manually.csv`;
- `filtering/filtered_datasets/reais_filtradas_manually.csv`.

Essa etapa garante que as linhas mantidas sejam realmente temáticas do âmbito judiciário ou que o Judiciário tenha papel relevante no contexto da notícia. Foram removidos casos com apenas uma menção aleatória a algum termo jurídico ou institucional, sem relevância real para o tema investigado.

### `merging/data_merging.py`

Une os datasets de notícias falsas e reais após a revisão manual e balanceia as classes.

Principais etapas:

- lê `fakes_filtradas_manually.csv` e `reais_filtradas_manually.csv`;
- valida se as colunas obrigatórias existem;
- usa a coluna `text` nas fakes;
- usa a coluna `subtitle` nas notícias reais, copiada para `text`;
- concatena os dois datasets;
- valida se as classes são somente `0` e `1`;
- remove textos nulos, vazios, duplicados e com menos de 15 palavras (`MIN_WORDS`);
- balanceia o dataset por undersampling aleatório das notícias reais (sem reposição, `random_state = 42`), sorteando a mesma quantidade de reais que de fakes;
- embaralha os registros com `random_state = 42`;
- salva o dataset final em `merging/merged_data/dataset_final_judiciario.csv`;
- salva só as notícias reais sorteadas em `merging/merged_data/noticias_reais_usadas.csv`.

O dataset final presente no repositório contém 1.468 linhas, sendo 734 notícias falsas e 734 notícias reais.

## Dependências

Os scripts usam Python e as seguintes bibliotecas principais:

```bash
pip install pandas requests beautifulsoup4
```

## Ordem geral de execução

Uma execução completa segue esta lógica, a partir da raiz `fake-jus-data-scraping`:

```bash
# 1. Coletar notícias falsas (executar da raiz)
python scraping/fakes-boatos.org/boatos-scraper.py

# 2. Coletar notícias reais
# Execute a partir da pasta clean para o CSV sair no local esperado:
cd scraping/reais-g1/clean
python ../g1-scraper.py

# 3. Voltar para a raiz e filtrar os dados
cd ../../..
python filtering/data_filtering.py

# 4. Fazer a revisão manual e salvar os arquivos *_filtradas_manually.csv

# 5. Gerar o dataset final balanceado
python merging/data_merging.py
```

`data_filtering.py` e `data_merging.py` montam os caminhos a partir da própria pasta do script, então podem ser executados de qualquer diretório. Como `data_filtering.py` usa nomes de arquivos com datas específicas, confira os caminhos definidos no início do script antes de executar novamente com arquivos mais recentes.

## Arquivos principais

- `scraping/fakes-boatos.org/raw/`: arquivos brutos coletados do Boatos.org;
- `scraping/fakes-boatos.org/clean/`: arquivos limpos de notícias falsas e arquivos `not_fake_review_*` para revisão;
- `scraping/reais-g1/clean/`: arquivos limpos de notícias reais do G1;
- `filtering/filtered_datasets/fakes_filtradas.csv`: fakes após filtragem automática;
- `filtering/filtered_datasets/reais_filtradas.csv`: reais após filtragem automática;
- `filtering/filtered_datasets/fakes_filtradas_manually.csv`: fakes após revisão manual;
- `filtering/filtered_datasets/reais_filtradas_manually.csv`: reais após revisão manual;
- `merging/merged_data/dataset_final_judiciario.csv`: dataset final balanceado;
- `merging/merged_data/noticias_reais_usadas.csv`: notícias reais selecionadas pelo undersampling.
