"""
G1 SCRAPER (API)

Coleta notícias reais (classification = 0) do G1
relacionadas ao Judiciário, usando a API de busca da Globo.

Etapas:
    1. busca cada termo de SEARCH_TERMS na API, em páginas
       de 20 resultados, até MAX_RESULTS por termo;
    2. mantém só notícias do G1 (sem vídeos) com corpo;
    3. remove duplicatas e textos vazios;
    4. salva g1_judiciario_<data>_clean_fullterms.csv em
       scraping/scraping/reais-g1/clean/.
"""

import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests


# =========================================================
# CONFIGURAÇÃO
# =========================================================

# Máximo de resultados buscados por termo
MAX_RESULTS = 300

API_URL = "https://busca.globo.com/v1/search"

HEADERS = {
    "Accept": "*/*",
    "Content-Type": "application/json",
    "Origin": "https://g1.globo.com",
    "Referer": "https://g1.globo.com/",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/147.0.0.0 Safari/537.36"
    ),
    "X-Tenant-Id": "g1",
    "X-Must-Thumborize": "true",
    "X-Track-Urls": "true",
}


# =========================================================
# BUSCA NA API
# =========================================================

def search_g1(term, offset=0, size=10):
    """
    Busca um termo na API do G1 (mais recentes primeiro).

    Retorna a lista de resultados ("hits") ou uma lista
    vazia em caso de erro.
    """
    payload = [
        {
            "search_profile": "sp_g1_globo_com",
            "query": "g1.info_query_recency",
            "params": {
                "q": term,
                "from": offset,
                "size": size,
            },
        }
    ]

    try:
        response = requests.post(
            API_URL,
            json=payload,
            headers=HEADERS,
        )

        if response.status_code != 200:
            print(f"Erro HTTP: {response.status_code}")
            return []

        data = response.json()
        hits = data[0]["result"]["hits"]["hits"]

        return hits

    except Exception as e:
        print("Erro na busca:", e)
        return []


# =========================================================
# EXTRAÇÃO DOS DADOS
# =========================================================

def extract_news_data(hit):
    """
    Converte um resultado da API em uma linha do dataset.

    Retorna None para resultados que não são do G1 ou que
    são vídeos.
    """
    source = hit.get("_source", {})

    # Apenas notícias do G1
    if source.get("publisher") != "G1":
        return None

    # Ignora vídeos
    if source.get("species") == "Vídeo On Demand":
        return None

    title = source.get("title", "")
    body = source.get("body", "")
    caption = source.get("caption", "")
    url = source.get("url", "")
    issued = source.get("issued", "")
    section = " | ".join(source.get("section", []))

    return {
        "link": url,
        "date": issued,
        "title": title,
        "subtitle": caption,
        "body": body,
        "section": section,
        "classification": 0,
    }


# =========================================================
# TERMOS DE BUSCA
# =========================================================

# Os mesmos termos do boatos-scraper.py e do data_filtering.py
SEARCH_TERMS = [
    # Tribunais
    "stf",
    "supremo tribunal federal",
    "stj",
    "superior tribunal de justiça",
    "tse",
    "tribunal superior eleitoral",
    "tst",
    "tribunal superior do trabalho",
    "stm",
    "superior tribunal militar",

    # Tribunais regionais
    "trf",
    "tribunal regional federal",
    "trt",
    "tribunal regional do trabalho",
    "tre",
    "tribunal regional eleitoral",
    "tj",
    "tribunal de justiça",

    # Ramos da Justiça
    "justiça federal",
    "justiça eleitoral",
    "justiça do trabalho",
    "justiça militar",

    # Órgãos
    "cnj",
    "conselho nacional de justiça",

    # Cargos
    "desembargador",
    "desembargadora",
    "desembargadores",
    "desembargadoras",

    # Ministros / nomes
    "alexandre de moraes",
    "gilmar mendes",
    "luís roberto barroso",
    "dias toffoli",
    "cármen lúcia",
    "edson fachin",
    "andré mendonça",
    "kassio nunes",
    "luiz fux",
    "flávio dino",
    "cristiano zanin",

    # Promotores e procuradores
    "promotor de justiça",
    "promotora de justiça",
    "promotores de justiça",
    "promotoras de justiça",

    "procurador de justiça",
    "procuradora de justiça",
    "procuradores de justiça",
    "procuradoras de justiça",
]


# =========================================================
# COLETA
# =========================================================

# Notícias coletadas de todos os termos
all_rows = []

for term in SEARCH_TERMS:
    print("\n==============================")
    print(f"TERMO: {term}")
    print("==============================")

    offset = 0
    size = 20  # resultados por página

    # Pagina os resultados até MAX_RESULTS
    while offset < MAX_RESULTS:
        print(f"\nOffset: {offset}")

        hits = search_g1(
            term=term,
            offset=offset,
            size=size,
        )

        print(f"Resultados encontrados: {len(hits)}")

        if len(hits) == 0:
            break

        for hit in hits:
            row = extract_news_data(hit)

            # Ignora resultados descartados ou sem corpo
            if row and row["body"]:
                all_rows.append(row)
                print(">", row["title"])

        offset += size

        # Pausa entre requisições para evitar bloqueio da API
        time.sleep(1)


# =========================================================
# LIMPEZA
# =========================================================

df = pd.DataFrame(all_rows)

# Remove duplicados pelo link
# (a mesma notícia aparece em vários termos)
df.drop_duplicates(
    subset=["link"],
    inplace=True,
)

print("\n==============================")
print("LIMPEZA")
print("==============================")

print("\nFORMATO SEM DUPLICADOS DE LINK:")
print(df.shape)

print("\nVALORES DE CLASSIFICATION:")
print(df["classification"].value_counts(dropna=False))

print("\nCORPOS NULOS:")
print(df["body"].isnull().sum())

print("\nTÍTULOS NULOS:")
print(df["title"].isnull().sum())

# Remove corpos nulos ou só com espaços
df = df[df["body"].notnull()]
df = df[df["body"].str.strip() != ""]

# Remove duplicados pelo par título + corpo
df.drop_duplicates(
    subset=["title", "body"],
    keep="first",
    inplace=True,
)

print("\nDEPOIS DA LIMPEZA:")
print(df.shape)


# =========================================================
# SALVAR CSV
# =========================================================

# Raiz do projeto (pibic-2025): scraping/scraping/reais-g1/ -> pibic-2025/
PROJECT_ROOT = Path(__file__).resolve().parents[3]
CLEAN_DIR = PROJECT_ROOT / "scraping" / "scraping" / "reais-g1" / "clean"
CLEAN_DIR.mkdir(parents=True, exist_ok=True)

today = date.today()
output_path = CLEAN_DIR / f"g1_judiciario_{today}_clean_fullterms.csv"

df.to_csv(
    output_path,
    encoding="utf-8",
    index=False,
)


# =========================================================
# FINAL
# =========================================================

print("\n==============================")
print("SCRAPING FINALIZADO")
print("==============================")

print("\nTOTAL DE NOTÍCIAS:")
print(df.shape[0])

print("\nCSV SALVO:")
print(name_file)
