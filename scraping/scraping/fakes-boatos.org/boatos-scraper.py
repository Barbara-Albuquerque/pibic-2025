"""
BOATOS.ORG SCRAPER

Coleta notícias falsas (classification = 1) do Boatos.org
relacionadas ao Judiciário.

Etapas:
    1. busca links de artigos para cada termo de SEARCH_TERMS;
    2. acessa cada artigo e extrai os trechos da mensagem falsa;
    3. salva o resultado bruto em RAW_DIR;
    4. limpa o resultado e salva em CLEAN_DIR;
    5. salva em CLEAN_DIR os artigos não classificados como
       fake, para revisão manual.
"""

import os
import re
import unicodedata
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup
from bs4.element import NavigableString


# =========================================================
# CONFIGURAÇÃO
# =========================================================

SITE = "boatos.org"

# Termos buscados no site (os mesmos do data_filtering.py)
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

# Raiz do projeto (pibic-2025): scraping/scraping/fakes-boatos.org/ -> pibic-2025/
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Pastas de saída (funciona de qualquer diretório de execução)
BOATOS_DIR = PROJECT_ROOT / "scraping" / "scraping" / "fakes-boatos.org"
RAW_DIR = BOATOS_DIR / "raw"
CLEAN_DIR = BOATOS_DIR / "clean"

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(CLEAN_DIR, exist_ok=True)

# Colunas do CSV bruto
RAW_COLUMNS = [
    "link",
    "timestamp",
    "title",
    "text",
    "classification",
]

# Artigos que não foram classificados como fake
# (salvos no final para revisão manual)
not_fake_articles = []


# =========================================================
# UTILITÁRIOS
# =========================================================

def get_soup(url):
    """Baixa a página e retorna o HTML parseado."""
    page = requests.get(url)
    return BeautifulSoup(page.text, "html.parser")


def normalize_text(text):
    """Remove acentos, converte para minúsculas e junta espaços."""
    text = str(text)
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("utf-8")
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def classify_title(title):
    """Retorna 1 se o título indica boato; caso contrário, None."""
    normalized_title = normalize_text(title)

    fake_patterns = [
        "#boato",
        "e falso",
        "e falsa",
        "e mentira",
        "nao e verdade",
        "nao e real",
    ]

    if any(pattern in normalized_title for pattern in fake_patterns):
        return 1

    return None


# =========================================================
# EXTRAÇÃO DE VERSÕES DO BOATO
# =========================================================
#
# Alguns artigos trazem várias versões da mesma mensagem
# falsa, marcadas como "Versão 1:", "Versão 2:" etc.
# =========================================================

def split_internal_versions(text):
    """Separa um texto com vários "Versão N:" em uma lista."""
    matches = re.findall(
        r"(?:[Vv]ers[aã]o\s*\d+\s*:)(.*?)(?=(?:[Vv]ers[aã]o\s*\d+\s*:)|$)",
        text,
        flags=re.DOTALL,
    )

    cleaned = []

    for m in matches:
        part = m.replace("[…]", "").strip()

        if part:
            cleaned.append(part)

    return cleaned


def extract_versions_from_article(soup):
    """
    Extrai os trechos da mensagem falsa do artigo.

    Os trechos ficam em spans vermelhos (#ff0000) ou em
    blockquotes. Se o artigo tiver marcadores de versão,
    cada versão vira um item da lista; senão, todos os
    trechos são juntados em um único item.
    """
    content = soup.select_one("#content")

    if not content:
        return []

    versions = []
    current_version_text = ""
    single_fake_text = ""
    has_versions = False

    # Percorre todos os elementos do conteúdo, em ordem
    for element in content.descendants:

        # ---------------------------------------------
        # Texto puro: procura marcador de versão
        # ---------------------------------------------
        if isinstance(element, NavigableString):
            text = str(element).strip()

            if not text:
                continue

            match = re.search(r"[Vv]ers[aã]o\s*\d+\s*:", text)

            if match:
                has_versions = True

                # Salva a versão anterior e reinicia o acumulador
                if current_version_text.strip():
                    versions.append(current_version_text.strip())

                current_version_text = ""

        # ---------------------------------------------
        # Span vermelho
        # ---------------------------------------------
        elif element.name == "span":
            style = element.get("style", "").lower()

            if "#ff0000" in style:
                fake_text = element.get_text(" ", strip=True)
                fake_text = fake_text.replace("[…]", "").strip()

                if fake_text:
                    # Versões dentro do próprio span
                    if re.search(r"[Vv]ers[aã]o\s*\d+\s*:", fake_text):
                        internal_versions = split_internal_versions(fake_text)
                        versions.extend(internal_versions)

                    elif has_versions:
                        current_version_text += " " + fake_text

                    else:
                        single_fake_text += " " + fake_text

        # ---------------------------------------------
        # Blockquote
        # ---------------------------------------------
        elif element.name == "blockquote":
            fake_text = element.get_text(" ", strip=True)
            fake_text = fake_text.replace("[…]", "").strip()

            if fake_text:
                if has_versions:
                    current_version_text += " " + fake_text
                else:
                    single_fake_text += " " + fake_text

    # Salva a última versão
    if current_version_text.strip():
        versions.append(current_version_text.strip())

    # Fake única, sem versões
    if not has_versions and single_fake_text.strip():
        versions.append(single_fake_text.strip())

    return versions


def get_description_article(soup):
    """Fallback: usa o primeiro trecho em negrito do artigo."""
    text = soup.select(
        '#content div[class="entry-content clearfix"] p strong'
    )

    if text == []:
        text = soup.select(
            '#content div[class="entry-content clearfix"] p b'
        )

    if text == []:
        return ""

    text = text[0].get_text()
    text = text.replace("Boato – ", "")

    return text


# =========================================================
# SCRAPING DE UM ARTIGO
# =========================================================

def scrape_hoax(link):
    """
    Raspa um artigo do Boatos.org.

    Retorna um DataFrame com uma linha por trecho falso
    extraído. Se o título não indicar boato, o artigo vai
    para not_fake_articles e o DataFrame volta vazio.
    """
    print("> Raspando", link)
    soup = get_soup(link)

    paragraphs = extract_versions_from_article(soup)

    # Título: h1 do artigo ou, na falta dele, a tag <title>
    h1 = soup.select_one("h1.title.entry-title")

    if h1:
        title = h1.get_text(strip=True)
    else:
        title_tag = soup.find("title")
        if title_tag:
            title = title_tag.get_text()
        else:
            title = ""

    classification = classify_title(title)

    print("Título:", title)
    print("Classificação:", classification)

    df2 = pd.DataFrame(columns=RAW_COLUMNS)

    # -----------------------------------------------------
    # Separa transcrições ("Transcrição:", "Texto:" etc.)
    # em trechos independentes
    # -----------------------------------------------------
    new_paragraphs = []

    split_markers = [
        "Transcrição:",
        "Texto:",
        "Texto no site:",
    ]

    for p in paragraphs:
        current_parts = [p]

        for marker in split_markers:
            temp_parts = []

            for part in current_parts:
                if marker in part:
                    split_parts = part.split(marker, 1)

                    # Parte antes do marcador
                    if split_parts[0].strip():
                        cleaned = split_parts[0].replace("[…]", "").strip()
                        temp_parts.append(cleaned)

                    # Parte depois do marcador
                    if len(split_parts) > 1 and split_parts[1].strip():
                        cleaned = split_parts[1].replace("[…]", "").strip()
                        temp_parts.append(cleaned)

                else:
                    cleaned = part.replace("[…]", "").strip()

                    if cleaned:
                        temp_parts.append(cleaned)

            current_parts = temp_parts

        new_paragraphs.extend(current_parts)

    paragraphs = new_paragraphs

    # -----------------------------------------------------
    # Monta as linhas (somente se for boato)
    # -----------------------------------------------------
    if classification == 1:
        title = title.replace("#boato", "").replace("#Boato", "").strip()

        time_tag = soup.select_one("time[datetime]")
        if time_tag and time_tag.has_attr("datetime"):
            timestamp = pd.to_datetime(time_tag["datetime"])
        else:
            timestamp = None

        # Uma linha por trecho, ignorando textos do próprio site
        i = -1
        for idx, paragraph in enumerate(paragraphs):
            if (
                paragraph != "Se inscreva no nosso canal no Youtube"
                and paragraph != "[…]"
            ):
                df2.loc[idx] = [link] + [timestamp] + [title] + [paragraph] + [classification]
                i += 1

        # Nenhum trecho extraído: usa a descrição do artigo
        if i == -1:
            p = get_description_article(soup)

            if p:
                df2.loc[0] = [link] + [timestamp] + [title] + [p] + [classification]
            else:
                print("Nenhum texto fake extraído neste link.")

    else:
        print("Não é fake: vai para revisão manual")
        not_fake_articles.append({
            "title": title,
            "link": link,
        })

    return df2


# =========================================================
# BUSCA DE LINKS
# =========================================================

def find_links_from_search_page(url):
    """Retorna os links dos artigos de uma página de busca."""
    soup = get_soup(url)

    links = []
    articles = soup.select("h2.entry-title a")

    print(f"Encontrados {len(articles)} elementos")

    for article in articles:
        href = article.get("href")

        if href:
            links.append(href)

    return links


def scrape_search_for_links(search_term, page_index):
    """Busca um termo no site e retorna os links da página."""
    print(f'\nBuscando "{search_term}" | Página {page_index}')

    term = search_term.replace(" ", "+")
    url = f"https://www.{SITE}/?paged={page_index}&s={term}"

    print("URL:", url)

    links = find_links_from_search_page(url)

    print("> Encontrados", len(links), "links")

    return links


def get_struct_boatos(row):
    """Converte uma linha do CSV bruto para o formato limpo."""
    return {
        "link": row["link"],
        "date": str(row["timestamp"]).replace("-03:00", ""),
        "title": row["title"],
        "text": row["text"],
        "classification": row["classification"],
    }


# =========================================================
# EXECUÇÃO
# =========================================================

if __name__ == "__main__":
    # Páginas de busca percorridas por termo (final_page não
    # entra: range(initial_page, final_page))
    initial_page = 1
    final_page = 10

    print("Iniciando scraping de", SITE, "| páginas", initial_page, "a", final_page - 1)

    # -----------------------------------------------------
    # 1. Coleta os links de todos os termos
    # -----------------------------------------------------
    all_links = []

    for term in SEARCH_TERMS:
        for number_page in range(initial_page, final_page):
            links = scrape_search_for_links(term, number_page)
            all_links.extend(links)

    # -----------------------------------------------------
    # 2. Raspa cada artigo
    # -----------------------------------------------------
    df = pd.DataFrame(columns=RAW_COLUMNS)
    t = 1

    cont_links = len(all_links)

    for link in all_links:
        print(f"\n> Link {t} de {cont_links}")

        df2 = scrape_hoax(link)

        if df2.shape[0] > 0:
            df = pd.concat([df, df2], ignore_index=True)

        t += 1

    print("\n=== LINKS ENCONTRADOS ===\n")

    for link in all_links:
        print(link)

    # -----------------------------------------------------
    # 3. Salva o CSV bruto
    # -----------------------------------------------------
    today = date.today()

    name = f"boatos_raw_{today}_fullterms.csv"
    raw_path = os.path.join(RAW_DIR, name)

    df.to_csv(raw_path, encoding="utf-8", index=False)

    # -----------------------------------------------------
    # 4. Limpeza
    # -----------------------------------------------------
    dataset1 = pd.read_csv(raw_path, encoding="utf-8")

    columns = [
        "link",
        "date",
        "title",
        "text",
        "classification",
    ]

    df = pd.DataFrame(columns=columns)

    print("\nINICIANDO LIMPEZA")

    print("\nFORMATO DO CSV BRUTO:")
    print(dataset1.shape)

    print("\nVALORES DE CLASSIFICATION:")
    print(dataset1["classification"].value_counts(dropna=False))

    print("\nTEXTOS NULOS:")
    print(dataset1["text"].isnull().sum())

    # Converte timestamp -> date (sem o fuso -03:00)
    for _, row in dataset1.iterrows():
        new_row = pd.DataFrame([get_struct_boatos(row)])
        df = pd.concat([df, new_row], ignore_index=True)

    # Mantém só textos não nulos e classificados como fake
    df = df[df["text"].notnull()]
    df["classification"] = pd.to_numeric(df["classification"], errors="coerce")
    df = df[df["classification"] == 1]

    print("\nDEPOIS DO FILTRO DE CLASSIFICAÇÃO:")
    print(df.shape)

    # Remove textos duplicados
    df.drop_duplicates(subset=["text"], keep="first", inplace=True)

    # -----------------------------------------------------
    # 5. Salva o CSV limpo
    # -----------------------------------------------------
    clean_name = f"boatos_clean_{today}_fullterms.csv"
    clean_path = os.path.join(CLEAN_DIR, clean_name)

    df.to_csv(clean_path, encoding="utf-8", index=False)

    # -----------------------------------------------------
    # 6. Salva os artigos não fake (revisão manual)
    # -----------------------------------------------------
    not_fake_df = pd.DataFrame(not_fake_articles)

    not_fake_path = os.path.join(
        CLEAN_DIR,
        f"not_fake_review_{today}_fullterms.csv",
    )

    not_fake_df.to_csv(not_fake_path, encoding="utf-8", index=False)

    print("\nCSV bruto salvo em:")
    print(raw_path)

    print("\nCSV limpo salvo em:")
    print(clean_path)

    print("\nCSV de revisão salvo em:")
    print(not_fake_path)

    print("\nSCRAPING FINALIZADO")
