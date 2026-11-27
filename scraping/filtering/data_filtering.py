"""
DATA FILTERING

Filtra os datasets coletados, mantendo apenas as notícias
relacionadas ao Judiciário.

Uma linha é mantida quando contém algum termo de
SEARCH_TERMS ou de JUDGE_TERMS. Colunas adicionadas:
    - curadoria_manual: só tem termo de juiz (revisar à mão);
    - menciona_juiz_de_fora: cita a cidade de Juiz de Fora;
    - termos_encontrados: termos achados na linha.

Colunas pesquisadas:
    - notícias falsas: title + text;
    - notícias reais: somente subtitle.

Saída (em filtered_datasets/):
    - fakes_filtradas.csv;
    - reais_filtradas.csv.
"""

import re
import unicodedata
from pathlib import Path

import pandas as pd


# =========================================================
# CAMINHOS
# =========================================================

# Raiz do projeto (pibic-2025): scraping/filtering/ -> pibic-2025/
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Dataset de notícias falsas
FAKE_INPUT_CSV = (
    PROJECT_ROOT
    / "scraping"
    / "scraping"
    / "fakes-boatos.org"
    / "clean"
    / "boatos_clean_2026-08-06_fullterms.csv"
)

# Dataset de notícias reais
REAL_INPUT_CSV = (
    PROJECT_ROOT
    / "scraping"
    / "scraping"
    / "reais-g1"
    / "clean"
    / "g1_judiciario_2026-08-06_clean_fullterms.csv"
)

# Pasta onde os datasets filtrados serão salvos
OUTPUT_DIR = PROJECT_ROOT / "scraping" / "filtering" / "filtered_datasets"

FAKE_OUTPUT_CSV = OUTPUT_DIR / "fakes_filtradas.csv"
REAL_OUTPUT_CSV = OUTPUT_DIR / "reais_filtradas.csv"


# =========================================================
# TERMOS DE JUIZ
# =========================================================
#
# Fazem a linha passar pelo filtro. Se a linha tiver um
# destes termos e nenhum termo de SEARCH_TERMS, ela recebe
# curadoria_manual = True.
# =========================================================

JUDGE_TERMS = [
    "juiz",
    "juíza",
    "juízes",
    "juízas",
]


# =========================================================
# MARCADOR DE JUIZ DE FORA
# =========================================================
#
# Não fazem a linha passar pelo filtro. Servem só para
# marcar possíveis falsos positivos causados pela cidade
# de Juiz de Fora.
# =========================================================

JUIZ_DE_FORA_TERMS = [
    "juiz de fora",
    "jf",
]


# =========================================================
# DEMAIS TERMOS DO FILTRO
# =========================================================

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

# Todos os termos que podem fazer uma linha passar pelo filtro
ALL_TERMS = SEARCH_TERMS + JUDGE_TERMS


# =========================================================
# NORMALIZAÇÃO
# =========================================================

def normalize_text(text: object) -> str:
    """
    Normaliza um texto para facilitar a busca: remove
    acentos, converte para minúsculas, troca hífens e
    travessões por espaços e junta espaços repetidos.
    """
    text = str(text)

    # Remove acentos
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("utf-8")

    text = text.lower()

    # Hífens e travessões viram espaços
    text = re.sub(r"[-–—]", " ", text)

    # Vários espaços viram um só
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# =========================================================
# EXPRESSÕES REGULARES
# =========================================================

def build_regex(terms: list[str]) -> re.Pattern:
    """
    Monta uma regex que encontra qualquer um dos termos.

    Os limites (?<!\\w) e (?!\\w) impedem que siglas curtas
    sejam encontradas dentro de outras palavras
    (ex.: "tre" dentro de "entre").
    """
    normalized_terms = [normalize_text(term) for term in terms]

    # Remove repetidos e ordena do maior para o menor
    normalized_terms = sorted(
        set(normalized_terms),
        key=len,
        reverse=True,
    )

    regex = "|".join(
        rf"(?<!\w){re.escape(term)}(?!\w)"
        for term in normalized_terms
    )

    # O texto já chega em minúsculas (normalize_text)
    return re.compile(regex)


def find_terms(normalized_text: str, terms: list[str]) -> list[str]:
    """
    Retorna os termos encontrados em um texto normalizado,
    com a grafia original das listas de termos.
    """
    found_terms = []

    for term in terms:
        normalized_term = normalize_text(term)

        pattern = (
            rf"(?<!\w)"
            rf"{re.escape(normalized_term)}"
            rf"(?!\w)"
        )

        if re.search(pattern, normalized_text):
            found_terms.append(term)

    return found_terms


# =========================================================
# VALIDAÇÃO E PREPARAÇÃO
# =========================================================

def validate_columns(
    df: pd.DataFrame,
    required_columns: list[str],
    dataset_name: str,
) -> None:
    """Verifica se o dataset possui todas as colunas necessárias."""
    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"O dataset '{dataset_name}' não possui as colunas "
            f"necessárias: {missing_columns}.\n"
            f"Colunas encontradas: {list(df.columns)}"
        )


def create_search_content(
    df: pd.DataFrame,
    search_columns: list[str],
) -> pd.Series:
    """Junta e normaliza as colunas pesquisadas de cada linha."""
    return (
        df[search_columns]
        .fillna("")
        .astype(str)
        .agg(" ".join, axis=1)
        .apply(normalize_text)
    )


# =========================================================
# FILTRAGEM
# =========================================================

def filter_dataset(
    input_path: Path,
    output_path: Path,
    search_columns: list[str],
    dataset_name: str,
    search_regex: re.Pattern,
    judge_regex: re.Pattern,
    juiz_de_fora_regex: re.Pattern,
) -> None:
    """
    Filtra um dataset e salva o resultado.

    Mantém as linhas com algum termo de SEARCH_TERMS ou de
    JUDGE_TERMS, preservando todas as colunas originais e
    adicionando curadoria_manual, menciona_juiz_de_fora e
    termos_encontrados.
    """
    if not input_path.exists():
        raise FileNotFoundError(
            f"O arquivo do dataset '{dataset_name}' "
            f"não foi encontrado:\n{input_path}"
        )

    print("\n" + "=" * 70)
    print(f"PROCESSANDO: {dataset_name}")
    print("=" * 70)

    df = pd.read_csv(input_path, encoding="utf-8")

    validate_columns(
        df=df,
        required_columns=search_columns,
        dataset_name=dataset_name,
    )

    # Texto normalizado usado na busca
    search_content = create_search_content(
        df=df,
        search_columns=search_columns,
    )

    # -----------------------------------------------------
    # Máscaras
    # -----------------------------------------------------

    # Linhas com algum termo principal
    mask_search_terms = search_content.str.contains(
        search_regex,
        regex=True,
        na=False,
    )

    # Linhas com juiz, juíza, juízes ou juízas
    mask_judge_terms = search_content.str.contains(
        judge_regex,
        regex=True,
        na=False,
    )

    # Linhas que citam Juiz de Fora (por extenso ou "JF")
    mask_juiz_de_fora = search_content.str.contains(
        juiz_de_fora_regex,
        regex=True,
        na=False,
    )

    # Mantém linhas com termo principal ou termo de juiz
    mask_keep = mask_search_terms | mask_judge_terms

    df_filtered = df.loc[mask_keep].copy()

    # Linhas só com termo de juiz, sem outro termo
    judge_only_mask = mask_judge_terms & ~mask_search_terms

    # -----------------------------------------------------
    # Colunas novas
    # -----------------------------------------------------

    df_filtered["curadoria_manual"] = (
        judge_only_mask
        .loc[df_filtered.index]
        .astype(bool)
    )

    df_filtered["menciona_juiz_de_fora"] = (
        mask_juiz_de_fora
        .loc[df_filtered.index]
        .astype(bool)
    )

    df_filtered["termos_encontrados"] = (
        search_content
        .loc[df_filtered.index]
        .apply(
            lambda text: "; ".join(
                find_terms(
                    normalized_text=text,
                    terms=ALL_TERMS,
                )
            )
        )
    )

    # -----------------------------------------------------
    # Salvar
    # -----------------------------------------------------

    output_path.parent.mkdir(parents=True, exist_ok=True)

    df_filtered.to_csv(output_path, index=False, encoding="utf-8")

    # -----------------------------------------------------
    # Estatísticas
    # -----------------------------------------------------

    total_rows = len(df)
    filtered_rows = len(df_filtered)
    manual_review_rows = int(df_filtered["curadoria_manual"].sum())
    automatic_rows = filtered_rows - manual_review_rows
    removed_rows = total_rows - filtered_rows

    print(f"Arquivo de entrada: {input_path}")
    print(f"Arquivo de saída:   {output_path}")

    print("\nRESULTADO:")
    print(f"Linhas originais:                {total_rows}")
    print(f"Linhas mantidas automaticamente: {automatic_rows}")
    print(f"Linhas para curadoria manual:    {manual_review_rows}")
    print(f"Total de linhas mantidas:        {filtered_rows}")
    print(f"Linhas removidas:                {removed_rows}")

    print("\nTERMOS MAIS ENCONTRADOS:")

    term_counts = (
        df_filtered["termos_encontrados"]
        .str.split("; ")
        .explode()
    )

    # Ignora valores vazios
    term_counts = term_counts[
        term_counts.fillna("").str.strip() != ""
    ]

    print(term_counts.value_counts().head(30))

    # Exemplos de linhas que precisam de revisão manual
    if manual_review_rows > 0:
        print("\nEXEMPLOS PARA CURADORIA MANUAL:")

        display_columns = [
            column
            for column in search_columns
            if column in df_filtered.columns
        ]

        display_columns += [
            "termos_encontrados",
            "curadoria_manual",
        ]

        print(
            df_filtered.loc[
                df_filtered["curadoria_manual"],
                display_columns,
            ].head(10)
        )


# =========================================================
# EXECUÇÃO
# =========================================================

def main() -> None:
    """Filtra os datasets de notícias falsas e reais."""
    # Compila as expressões regulares uma única vez
    search_regex = build_regex(SEARCH_TERMS)
    judge_regex = build_regex(JUDGE_TERMS)
    juiz_de_fora_regex = build_regex(JUIZ_DE_FORA_TERMS)

    # Notícias falsas: busca em title + text
    filter_dataset(
        input_path=FAKE_INPUT_CSV,
        output_path=FAKE_OUTPUT_CSV,
        search_columns=["text", "title"],
        dataset_name="notícias falsas",
        search_regex=search_regex,
        judge_regex=judge_regex,
        juiz_de_fora_regex=juiz_de_fora_regex,
    )

    # Notícias reais: busca somente em subtitle
    filter_dataset(
        input_path=REAL_INPUT_CSV,
        output_path=REAL_OUTPUT_CSV,
        search_columns=["subtitle"],
        dataset_name="notícias reais",
        search_regex=search_regex,
        judge_regex=judge_regex,
        juiz_de_fora_regex=juiz_de_fora_regex,
    )

    print("\n" + "=" * 70)
    print("FILTRAGEM CONCLUÍDA")
    print("=" * 70)

    print(f"Fakes filtradas: {FAKE_OUTPUT_CSV}")
    print(f"Reais filtradas: {REAL_OUTPUT_CSV}")


if __name__ == "__main__":
    main()
