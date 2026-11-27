# Modelos para classificação automática de desinformação no âmbito do Judiciário

Estes são os scripts da pesquisa **"Modelos para classificação automática de desinformação no âmbito do Judiciário"**.

| | |
|---|---|
| **Autora** | Bárbara Rocha de Albuquerque |
| **Projeto** | Sistemas Inteligentes para Rastreio e Verificação de Conteúdos Falsos no Judiciário |
| **Orientador** | Prof. André Luiz Lins de Aquino |
| **Programa** | PIBIC, ciclo 2025–2026 |
| **Instituição** | Universidade Federal de Alagoas (UFAL) |

## Objetivo

Estudar modelos para a melhor classificação de desinformação no âmbito do Judiciário, considerando três fatores:

- o **modelo de classificação**;
- a **representação textual**;
- o **cenário**, com ou sem pré-processamento do texto.

O repositório cobre todo o fluxo da pesquisa, da coleta das notícias na web até os experimentos de classificação.

O problema é tratado como uma **classificação binária**:

| `classification` | Significado | Fonte |
|:---:|---|---|
| `0` | notícia **real** | [G1](https://g1.globo.com/) |
| `1` | notícia **falsa** | [Boatos.org](https://www.boatos.org/) |

Ao final do fluxo, o **dataset final** tem **1.468 notícias balanceadas** (734 reais e 734 falsas), todas de temática judiciária. Sobre esse dataset, comparamos três formas de representar o texto (**CountVectorizer**, **BERTimbau** e **NorBERTo**) combinadas com quatro classificadores (**SVM**, **Random Forest**, **Gradient Boosting** e **Naive Bayes**), com e sem pré-processamento do texto.

---

## Sumário

- [Visão geral do fluxo](#visão-geral-do-fluxo)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Requisitos e instalação](#requisitos-e-instalação)
- [Etapa 1: Scraping](#etapa-1-scraping)
- [Etapa 2: Filtragem e curadoria manual](#etapa-2-filtragem-e-curadoria-manual)
- [Etapa 3: Merging (dataset final)](#etapa-3-merging-dataset-final)
- [Etapa 4: Experimentos de classificação](#etapa-4-experimentos-de-classificação)
- [Como rodar](#como-rodar)
- [Rodando no Google Colab (recomendado para os experimentos)](#rodando-no-google-colab-recomendado-para-os-experimentos)
- [Saídas de cada etapa](#saídas-de-cada-etapa)
- [Reprodutibilidade](#reprodutibilidade)
- [Observações e cuidados](#observações-e-cuidados)

---

## Visão geral do fluxo

```text
┌──────────────┐    ┌──────────────────────┐    ┌──────────────┐    ┌─────────────┐    ┌──────────────────┐
│  1. Scraping │ -> │ 2. Filtragem         │ -> │ 2b. Curadoria│ -> │ 3. Merging  │ -> │ 4. Experimentos  │
│  G1 (reais)  │    │    automática por    │    │     manual   │    │  limpeza +  │    │  CountVectorizer │
│  Boatos.org  │    │    termos do         │    │  (colunas de │    │  balancea-  │    │  BERTimbau       │
│  (falsas)    │    │    Judiciário        │    │   auxílio)   │    │  mento      │    │  NorBERTo        │
└──────────────┘    └──────────────────────┘    └──────────────┘    └─────────────┘    └──────────────────┘
   scraping/           scraping/filtering/        (manual)           scraping/merging/    classification/
   scraping/
```

| Etapa | Script | Entrada | Saída |
|---|---|---|---|
| 1. Scraping (reais) | `scraping/scraping/reais-g1/g1-scraper.py` | API de busca da Globo | `reais-g1/clean/g1_judiciario_<data>_clean_fullterms.csv` |
| 1. Scraping (falsas) | `scraping/scraping/fakes-boatos.org/boatos-scraper.py` | site Boatos.org | `fakes-boatos.org/raw/` e `fakes-boatos.org/clean/` |
| 2. Filtragem | `scraping/filtering/data_filtering.py` | CSVs limpos do scraping | `filtered_datasets/fakes_filtradas.csv`, `reais_filtradas.csv` |
| 2b. Curadoria manual | (feita à mão) | CSVs filtrados | `filtered_datasets/*_filtradas_manual.csv` |
| 3. Merging | `scraping/merging/data_merging.py` | CSVs com curadoria manual | `merged_data/dataset_final_judiciario.csv` |
| 4. Classificação | `classification/classification_experiments.ipynb` | dataset final | `classification/results/<representação>/` |

---

## Estrutura do repositório

```text
pibic-2025/
├── README.md
├── requirements.txt
│
├── scraping/
│   ├── scraping/                              # Etapa 1: coleta
│   │   ├── fakes-boatos.org/
│   │   │   ├── boatos-scraper.py
│   │   │   ├── raw/                           # coleta bruta
│   │   │   │   └── boatos_raw_<data>_fullterms.csv
│   │   │   └── clean/                         # coleta limpa + revisão
│   │   │       ├── boatos_clean_<data>_fullterms.csv
│   │   │       └── not_fake_review_<data>_fullterms.csv
│   │   └── reais-g1/
│   │       ├── g1-scraper.py
│   │       └── clean/
│   │           └── g1_judiciario_<data>_clean_fullterms.csv
│   │
│   ├── filtering/                             # Etapa 2: filtragem + curadoria
│   │   ├── data_filtering.py
│   │   └── filtered_datasets/
│   │       ├── fakes_filtradas.csv            # saída automática
│   │       ├── reais_filtradas.csv            # saída automática
│   │       ├── fakes_filtradas_manual.csv     # após curadoria manual
│   │       └── reais_filtradas_manual.csv     # após curadoria manual
│   │
│   └── merging/                               # Etapa 3: dataset final
│       ├── data_merging.py
│       └── merged_data/
│           ├── dataset_final_judiciario.csv   # <- usado nos experimentos
│           └── noticias_reais_usadas.csv
│
└── classification/                            # Etapa 4: experimentos
    ├── classification_experiments.ipynb
    └── results/
        ├── countvectorizer/                   # 5 CSVs de métricas
        ├── bertimbau/                         # 5 CSVs + 2 embeddings (.npy)
        └── norberto/                          # 5 CSVs + 2 embeddings (.npy)
```

> **Todos os caminhos partem da raiz `pibic-2025`.** Os scripts calculam a raiz a partir da própria localização (`Path(__file__)`), então podem ser executados de qualquer diretório. O notebook detecta a raiz se for aberto de dentro de `classification/` ou da própria raiz.

---

## Requisitos e instalação

- **Python 3.10 ou superior**
- **GPU (opcional, mas fortemente recomendada)** para gerar os embeddings do BERTimbau e do NorBERTo (veja a seção sobre o [Colab](#rodando-no-google-colab-recomendado-para-os-experimentos))
- Conexão com a internet: os scrapers acessam o G1 e o Boatos.org, e o notebook baixa os modelos do Hugging Face e as *stopwords* do NLTK

### Dependências

Ficam em [`requirements.txt`](requirements.txt):

| Pacote | Usado em | Para quê |
|---|---|---|
| `pandas` | todas as etapas | leitura e escrita dos CSVs, manipulação dos dados |
| `requests` | scraping | requisições HTTP ao G1 e ao Boatos.org |
| `beautifulsoup4` | scraping (Boatos.org) | parsing do HTML dos artigos |
| `numpy` | classificação | matrizes de embeddings (`.npy`) |
| `scikit-learn` | classificação | CountVectorizer, classificadores, GridSearchCV, métricas |
| `nltk` | classificação | lista de *stopwords* em português |
| `torch` | classificação | execução dos modelos BERT (CPU ou GPU) |
| `transformers` | classificação | download e uso do BERTimbau e do NorBERTo |
| `accelerate` | classificação | suporte do `transformers` ao uso de GPU |
| `tqdm` | classificação | barra de progresso na geração de embeddings |
| `matplotlib` | classificação | gráficos de F1-score |
| `jupyter` | classificação | rodar o notebook localmente |

### Instalação

```bash
git clone https://github.com/Barbara-Albuquerque/pibic-2025.git
cd pibic-2025

# (opcional) ambiente virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

> **PyTorch com GPU local:** o `pip install torch` padrão pode instalar a versão só para CPU, dependendo do sistema. Para usar uma GPU NVIDIA na sua máquina, instale o PyTorch com o comando indicado em <https://pytorch.org/get-started/locally/> para a sua versão de CUDA. No Google Colab isso já vem configurado.

---

## Etapa 1: Scraping

As notícias foram coletadas com uma **mesma lista de termos ligados ao Judiciário**, usada tanto na busca quanto na filtragem posterior. A lista inclui:

- **Tribunais superiores:** STF, STJ, TSE, TST, STM (siglas e nomes por extenso)
- **Tribunais regionais:** TRF, TRT, TRE, TJ
- **Ramos da Justiça:** Justiça Federal, Eleitoral, do Trabalho, Militar
- **Órgãos:** CNJ / Conselho Nacional de Justiça
- **Cargos:** desembargador(a)(es)(as), promotor(a)(es)(as) de justiça, procurador(a)(es)(as) de justiça
- **Ministros do STF:** Alexandre de Moraes, Gilmar Mendes, Luís Roberto Barroso, Dias Toffoli, Cármen Lúcia, Edson Fachin, André Mendonça, Kassio Nunes, Luiz Fux, Flávio Dino, Cristiano Zanin

### 1.1 Notícias reais: `g1-scraper.py`

Caminho: `scraping/scraping/reais-g1/g1-scraper.py`

Coleta notícias reais pela **API de busca da Globo** (`https://busca.globo.com/v1/search`).

O que o script faz:

1. para cada termo de busca, consulta a API em páginas de 20 resultados, até **300 resultados por termo** (`MAX_RESULTS`), com pausa de 1 s entre requisições;
2. mantém apenas resultados com `publisher == "G1"` e **descarta vídeos**;
3. extrai `link`, `date`, `title`, `subtitle`, `body` e `section`;
4. define `classification = 0`;
5. remove duplicatas (primeiro por `link`, depois por `title` + `body`) e registros sem corpo;
6. salva em `scraping/scraping/reais-g1/clean/g1_judiciario_<AAAA-MM-DD>_clean_fullterms.csv`.

### 1.2 Notícias falsas: `boatos-scraper.py`

Caminho: `scraping/scraping/fakes-boatos.org/boatos-scraper.py`

Coleta notícias falsas das páginas de busca do **Boatos.org**, um site brasileiro de checagem de fatos.

O que o script faz:

1. busca os links dos artigos para cada termo de busca, percorrendo as páginas de resultado;
2. acessa cada artigo e verifica se o título indica boato (padrões como `#boato`, `é falso`, `é falsa`, `é mentira`, `não é verdade`, `não é real`);
3. extrai **o texto da mensagem falsa em si**, e não a checagem do site. Para isso usa trechos destacados em vermelho, `blockquote` e marcadores de versão (`Versão 1:`, `Versão 2:`…), e recorre à descrição do artigo se nada disso for encontrado;
4. separa transcrições quando aparecem marcadores como `Transcrição:`, `Texto:` ou `Texto no site:`;
5. salva a coleta **bruta** em `raw/boatos_raw_<data>_fullterms.csv` (com `timestamp`);
6. **limpa** os dados (troca `timestamp` por `date`, mantém só textos não nulos classificados como fake e remove textos duplicados) e salva em `clean/boatos_clean_<data>_fullterms.csv`;
7. salva em `clean/not_fake_review_<data>_fullterms.csv` os artigos que **não** foram reconhecidos automaticamente como boato, para revisão manual.

> Um mesmo artigo do Boatos.org pode gerar **várias linhas**, uma para cada versão da mensagem falsa. Por isso, várias linhas podem ter o mesmo `link`.

### Coleta presente no repositório

A coleta usada no restante do fluxo foi feita em **2026-08-06**:

| Arquivo | Linhas |
|---|---:|
| `fakes-boatos.org/raw/boatos_raw_2026-08-06_fullterms.csv` | 5.794 |
| `fakes-boatos.org/clean/boatos_clean_2026-08-06_fullterms.csv` | 2.557 |
| `reais-g1/clean/g1_judiciario_2026-08-06_clean_fullterms.csv` | 6.621 |

---

## Etapa 2: Filtragem e curadoria manual

### 2.1 Filtragem automática: `data_filtering.py`

Caminho: `scraping/filtering/data_filtering.py`

A busca dos sites retorna muitas notícias que só tangenciam o tema. Por isso, esta etapa mantém **apenas as linhas que realmente mencionam termos do Judiciário**.

Como funciona:

- **Normalização do texto** antes da busca: remove acentos, converte para minúsculas e padroniza espaços e hífens;
- **Busca por palavra inteira**, com regex e limites de palavra (por exemplo, `tre` **não** é encontrado dentro de `entre`);
- **Colunas pesquisadas:**
  - notícias falsas: `title` + `text`;
  - notícias reais: somente `subtitle`, que é o texto usado como conteúdo das reais no dataset final;
- Uma linha é **mantida** se contém pelo menos um termo da lista principal (`SEARCH_TERMS`) **ou** um termo de juiz (`JUDGE_TERMS`: juiz, juíza, juízes, juízas).

#### Colunas de auxílio à curadoria

O script adiciona três colunas que **não decidem nada sozinhas**: elas servem para orientar a revisão manual.

| Coluna | Tipo | Quando é `True` / o que contém | Por que existe |
|---|---|---|---|
| `curadoria_manual` | bool | a linha passou no filtro **apenas** por um termo de juiz, sem nenhum outro termo do Judiciário | "juiz" sozinho é ambíguo (juiz de futebol, juiz de concurso, expressões figuradas…) |
| `menciona_juiz_de_fora` | bool | aparece `juiz de fora` ou `jf` | a cidade de **Juiz de Fora (MG)** gera falsos positivos para o termo "juiz" |
| `termos_encontrados` | texto | lista dos termos encontrados na linha | permite ver rapidamente por que a linha foi mantida |

Saídas:

| Arquivo | Linhas |
|---|---:|
| `filtered_datasets/fakes_filtradas.csv` | 976 |
| `filtered_datasets/reais_filtradas.csv` | 1.864 |

> Os nomes dos arquivos de entrada (com data) estão fixos no início do script (`FAKE_INPUT_CSV` e `REAL_INPUT_CSV`). Ao fazer uma nova coleta, atualize esses caminhos.

### 2.2 Curadoria manual

Depois da filtragem automática, **os dois arquivos foram revisados manualmente**, com atenção especial às linhas marcadas em `curadoria_manual` e `menciona_juiz_de_fora`.

Critério: manter só as notícias **realmente temáticas do âmbito judiciário**, ou em que o Judiciário tem **papel relevante** no contexto. Foram removidas as notícias com apenas uma menção casual a algum termo jurídico ou institucional, sem relação real com o tema.

| Arquivo | Linhas antes | Linhas depois |
|---|---:|---:|
| `filtered_datasets/fakes_filtradas_manual.csv` | 976 | 812 |
| `filtered_datasets/reais_filtradas_manual.csv` | 1.864 | 1.806 |

> Esta etapa **não é automatizada**. Para refazê-la, abra os CSVs filtrados (no Excel, LibreOffice ou pandas), revise as linhas e salve os resultados com os nomes `fakes_filtradas_manual.csv` e `reais_filtradas_manual.csv` na mesma pasta. São esses os nomes que o script de merging espera.

---

## Etapa 3: Merging (dataset final)

Caminho: `scraping/merging/data_merging.py`

Une as notícias falsas e reais da curadoria manual, limpa os textos e **balanceia as classes**.

O que o script faz:

1. lê `fakes_filtradas_manual.csv` e `reais_filtradas_manual.csv` e valida as colunas obrigatórias;
2. define o **texto** de cada notícia:
   - falsas: coluna `text` (a mensagem falsa);
   - reais: coluna `subtitle`, copiada para `text`;
3. concatena os dois conjuntos e valida que `classification` só contém `0` e `1`;
4. **limpeza:** remove textos nulos, vazios, com menos de **15 palavras** (`MIN_WORDS`) e duplicados;
5. **balanceamento por *random undersampling*:** sorteia, sem reposição, a mesma quantidade de notícias reais que de falsas (`random_state = 42`);
6. embaralha o dataset final (`random_state = 42`) e mantém só as colunas comuns às duas classes;
7. salva os resultados.

### Dataset final: `merged_data/dataset_final_judiciario.csv`

| Propriedade | Valor |
|---|---|
| Linhas | **1.468** |
| Notícias reais (`0`) | 734 |
| Notícias falsas (`1`) | 734 |
| Colunas | `link`, `date`, `title`, `text`, `classification` |

As colunas usadas nos experimentos são **`text`** (entrada dos modelos) e **`classification`** (rótulo).

Também é salvo `merged_data/noticias_reais_usadas.csv` com as **734 notícias reais sorteadas**, mantendo `title`, `subtitle` e `body` completos. Ele serve para consultar e auditar exatamente quais reais entraram no dataset.

---

## Etapa 4: Experimentos de classificação

Caminho: `classification/classification_experiments.ipynb`

O notebook roda, **em sequência e com o mesmo protocolo**, três abordagens de representação de texto:

| # | Representação | Descrição | Dimensão |
|---|---|---|---|
| 1 | **CountVectorizer** | *Bag-of-Words* (contagem de termos) do scikit-learn | tamanho do vocabulário |
| 2 | **BERTimbau** | embeddings do [`neuralmind/bert-base-portuguese-cased`](https://huggingface.co/neuralmind/bert-base-portuguese-cased) | 768 |
| 3 | **NorBERTo** | embeddings do [`Itau-Unibanco/NorBERTo-base`](https://huggingface.co/Itau-Unibanco/NorBERTo-base) | 768 |

### Dois cenários de texto

Cada representação é avaliada em dois cenários:

| Experimento | Texto de entrada |
|---|---|
| **Experimento 1: Texto bruto** | coluna `text` sem alterações |
| **Experimento 2: Lowercase + stopwords removidas** | texto em minúsculas, sem as *stopwords* do NLTK (português) e com espaços normalizados |

### Classificadores e grade de hiperparâmetros

| Modelo | Hiperparâmetros testados |
|---|---|
| **SVM** (`SVC`) | `kernel` ∈ {linear, rbf, sigmoid}; `C` ∈ {1, 2, 3, 4} |
| **Random Forest** | `n_estimators` ∈ {100, 200, 300, 400}; `max_features` ∈ {sqrt, log2} |
| **Gradient Boosting** | `n_estimators` ∈ {100, 500, 1000}; `learning_rate` ∈ {0.1, 0.2, 0.3, 0.4} |
| **Naive Bayes** | CountVectorizer: `MultinomialNB`, `alpha` ∈ {1, 5, 10}<br>Embeddings: `GaussianNB`, `var_smoothing` ∈ {1e-11, 1e-10, 1e-9, 1e-8, 1e-7} |

> O Naive Bayes muda conforme a representação: o `MultinomialNB` é adequado para contagens (BoW), e o `GaussianNB` para vetores contínuos (embeddings).

### Protocolo experimental

Para cada combinação **representação × experimento × modelo**:

1. **Busca de hiperparâmetros**
   - divisão estratificada 80/20 (`random_state = 42`);
   - `GridSearchCV` no conjunto de treino com **validação cruzada estratificada de 5 folds** (`StratifiedKFold`, `shuffle=True`, `random_state = 42`);
   - métrica de otimização: **F1-score**.
2. **Avaliação final com 10 execuções**
   - os melhores hiperparâmetros são fixados;
   - o modelo é treinado e avaliado **10 vezes**, cada uma com uma divisão estratificada 80/20 diferente (`random_state = 0…9`);
   - são reportadas a **média** e o **desvio padrão** das métricas.

No CountVectorizer, a vetorização fica **dentro de um `Pipeline`**. Assim, o vocabulário é aprendido apenas com os dados de treino de cada divisão ou fold, o que evita vazamento de informação do teste.

### Geração dos embeddings (BERTimbau e NorBERTo)

- Tokenização com `max_length = 256` (textos mais longos são truncados), em lotes de 16 (`BATCH_SIZE`);
- vetor da sentença obtido por ***mean pooling*** da última camada oculta, ponderado pela máscara de atenção (ignora o *padding*);
- usa GPU automaticamente se disponível (`cuda`), e CPU caso contrário;
- **cache em disco:** os embeddings são salvos em `.npy`. Se o arquivo já existir **e** tiver o mesmo número de linhas do dataset, ele é carregado em vez de recalculado.

### Métricas

A classe positiva é **`1` (notícia falsa)**.

| Métrica | Interpretação |
|---|---|
| **Accuracy** | proporção total de acertos |
| **Precision** | das notícias classificadas como falsas, quantas realmente são falsas |
| **Recall** (sensibilidade) | das notícias falsas, quantas o modelo detectou |
| **Specificity** | das notícias reais, quantas o modelo classificou corretamente como reais |
| **F1-score** | média harmônica entre precision e recall (métrica principal) |

---

## Como rodar

Rode os passos **na ordem** abaixo. Como todos os scripts usam a raiz do projeto como referência, os comandos podem ser executados a partir de `pibic-2025/` (ou de qualquer outro diretório, ajustando o caminho do script).

> **Não precisa rodar tudo.** Todos os arquivos intermediários e o dataset final já estão no repositório. Para **apenas reproduzir os experimentos**, vá direto ao [passo 5](#passo-5-experimentos).

### Passo 1: coletar notícias falsas

```bash
python scraping/scraping/fakes-boatos.org/boatos-scraper.py
```

### Passo 2: coletar notícias reais

```bash
python scraping/scraping/reais-g1/g1-scraper.py
```

> Os scrapers dependem da estrutura atual dos sites e da API da Globo. Se esses serviços mudarem, os resultados podem ser diferentes ou os scripts podem precisar de ajustes. As coletas são salvas com a data do dia no nome, então nunca sobrescrevem as anteriores.

### Passo 3: filtrar

Antes, atualize `FAKE_INPUT_CSV` e `REAL_INPUT_CSV` no topo de `data_filtering.py` com as datas da nova coleta. Depois:

```bash
python scraping/filtering/data_filtering.py
```

### Passo 4: curadoria manual e merging

1. Revise `fakes_filtradas.csv` e `reais_filtradas.csv` (veja a [seção 2.2](#22-curadoria-manual));
2. salve como `fakes_filtradas_manual.csv` e `reais_filtradas_manual.csv` em `scraping/filtering/filtered_datasets/`;
3. gere o dataset final:

```bash
python scraping/merging/data_merging.py
```

### Passo 5: experimentos

```bash
cd classification
jupyter notebook classification_experiments.ipynb
```

No Jupyter, use **Run All** (Executar tudo). O notebook roda nesta ordem:

1. configuração, leitura do dataset e pré-processamento;
2. **CountVectorizer**: grid search + 10 execuções + salvamento dos resultados;
3. funções compartilhadas de embeddings;
4. **BERTimbau**: geração ou carregamento dos embeddings + grid search + 10 execuções + salvamento;
5. **NorBERTo**: idem.

> **Tempo de execução:** o *grid search* (especialmente o Gradient Boosting com até 1000 estimadores sobre vetores de 768 dimensões) é a parte mais demorada e roda **na CPU**, pois o scikit-learn não usa GPU. A GPU acelera apenas a **geração dos embeddings**. Se os `.npy` já estiverem em `results/`, essa geração é pulada.

---

## Rodando no Google Colab (recomendado para os experimentos)

Gerar embeddings com modelos BERT na CPU é **bem lento**. Se você não tem uma GPU NVIDIA, a forma mais prática é usar o **Google Colab** com GPU gratuita.

1. Acesse <https://colab.research.google.com/> e abra o notebook: **Arquivo → Abrir notebook → GitHub**, cole a URL do repositório e selecione `classification/classification_experiments.ipynb`.
2. Ative a GPU: **Ambiente de execução → Alterar o tipo de ambiente de execução → Acelerador de hardware: GPU (T4)**.
3. Na **primeira célula**, clone o repositório e entre na pasta `classification/`. É isso que permite ao notebook encontrar o dataset e a pasta `results/`:

   ```python
   !git clone https://github.com/Barbara-Albuquerque/pibic-2025.git
   %cd /content/pibic-2025/classification
   ```

4. *(Opcional)* Instale as dependências. O Colab já traz quase tudo, mas a célula de `pip install` do notebook pode ser descomentada se faltar algo:

   ```python
   !pip install -U transformers torch accelerate tqdm scikit-learn pandas numpy nltk matplotlib
   ```

5. **Executar tudo** (Ctrl+F9). A saída `Usando dispositivo: cuda` confirma que a GPU está em uso.
6. **Baixe ou salve os resultados antes de fechar a sessão.** Tudo o que fica em `/content` é apagado quando o ambiente do Colab é encerrado. Algumas opções:
   - baixar a pasta `classification/results/` pelo painel de arquivos (à esquerda);
   - montar o Google Drive e copiar os resultados:

     ```python
     from google.colab import drive
     drive.mount("/content/drive")
     !cp -r /content/pibic-2025/classification/results /content/drive/MyDrive/pibic-2025-results
     ```

> **Alternativa com o Drive:** se o projeto já estiver no seu Google Drive, monte o Drive e use `%cd /content/drive/MyDrive/<caminho>/pibic-2025/classification`. Assim os resultados são gravados direto no Drive.

---

## Saídas de cada etapa

### Scraping

| Arquivo | Colunas | Descrição |
|---|---|---|
| `fakes-boatos.org/raw/boatos_raw_<data>_fullterms.csv` | `link`, `timestamp`, `title`, `text`, `classification` | coleta bruta do Boatos.org |
| `fakes-boatos.org/clean/boatos_clean_<data>_fullterms.csv` | `link`, `date`, `title`, `text`, `classification` | só fakes, com texto e sem duplicatas |
| `fakes-boatos.org/clean/not_fake_review_<data>_fullterms.csv` | `title`, `link` | artigos não reconhecidos como boato (revisão) |
| `reais-g1/clean/g1_judiciario_<data>_clean_fullterms.csv` | `link`, `date`, `title`, `subtitle`, `body`, `section`, `classification` | notícias reais do G1 |

### Filtragem

| Arquivo | Descrição |
|---|---|
| `filtered_datasets/fakes_filtradas.csv` | colunas originais + `curadoria_manual`, `menciona_juiz_de_fora`, `termos_encontrados` |
| `filtered_datasets/reais_filtradas.csv` | idem |
| `filtered_datasets/*_filtradas_manual.csv` | mesmas colunas, após curadoria manual |

### Merging

| Arquivo | Descrição |
|---|---|
| `merged_data/dataset_final_judiciario.csv` | dataset final balanceado (1.468 linhas), **entrada dos experimentos** |
| `merged_data/noticias_reais_usadas.csv` | as 734 reais sorteadas, com `title`, `subtitle`, `body` e `text` |

### Classificação: `classification/results/<representação>/`

Cada uma das três pastas (`countvectorizer/`, `bertimbau/`, `norberto/`) recebe os mesmos **5 CSVs**, com o prefixo `ml_models_<representação>_`:

| Arquivo | Conteúdo |
|---|---|
| `*_metricas_execucoes.csv` | uma linha por execução: `experimento`, `modelo`, `execucao` (1–10), `accuracy`, `precision`, `recall`, `specificity`, `f1_score`. São 80 linhas (2 experimentos × 4 modelos × 10 execuções). |
| `*_media_desvio.csv` | média e desvio padrão de cada métrica por experimento × modelo (cabeçalho em dois níveis) |
| `*_resumo_compacto.csv` | mesma informação em formato de leitura, `média ± desvio` (pronto para tabelas do relatório) |
| `*_best_params.csv` | melhores hiperparâmetros do grid search (JSON) e o F1 médio da validação cruzada (`best_cv_f1`) |
| `*_melhores_modelos.csv` | o melhor modelo (maior F1 médio) de cada experimento, com a média de todas as métricas |

As pastas `bertimbau/` e `norberto/` também guardam os **embeddings** (matrizes `1468 × 768`):

| Arquivo | Conteúdo |
|---|---|
| `<modelo>_embeddings_raw_jus.npy` | embeddings do texto bruto (Experimento 1) |
| `<modelo>_embeddings_preprocessed_jus.npy` | embeddings do texto pré-processado (Experimento 2) |

---

## Reprodutibilidade

Todas as etapas aleatórias usam sementes fixas:

| Onde | Semente |
|---|---|
| Undersampling e embaralhamento no merging | `random_state = 42` |
| Embaralhamento do dataset no notebook | `random_state = 13` |
| Divisão treino/teste do grid search e folds da validação cruzada | `random_state = 42` |
| 10 execuções finais (divisão e estado dos modelos) | `random_state = 0, 1, …, 9` |

Com o mesmo dataset final e os mesmos embeddings, os resultados do notebook são reproduzíveis. Pode haver pequenas variações numéricas na geração dos embeddings entre CPU e GPU ou entre versões diferentes do `torch` e do `transformers`.

---

## Observações e cuidados

- **Cache de embeddings:** o notebook só verifica se o `.npy` tem **o mesmo número de linhas** do dataset, não se as linhas estão na mesma ordem. Se o dataset final mudar mantendo 1.468 linhas, ou se o embaralhamento do notebook for alterado, **apague os `.npy` em `results/bertimbau/` e `results/norberto/`** antes de rodar. Caso contrário, os embeddings ficam desalinhados com os rótulos, sem nenhum erro visível.
- **Sobrescrita de resultados:** rodar o notebook de novo **sobrescreve** os CSVs em `classification/results/`. Se quiser manter uma rodada anterior, copie a pasta antes.
- **Datas fixas na filtragem:** `data_filtering.py` aponta para os arquivos de coleta de 2026-08-06. Atualize os caminhos ao usar uma coleta nova.
- **Uso responsável do scraping:** os scrapers fazem muitas requisições. O G1 tem pausa de 1 s entre requisições. Evite rodá-los repetidamente sem necessidade e respeite os termos de uso dos sites.
- **Notícias reais usam o `subtitle`:** o conteúdo textual das notícias reais no dataset final é o *subtítulo* (linha fina) da notícia do G1, e não o corpo completo. O corpo continua disponível em `noticias_reais_usadas.csv`.
