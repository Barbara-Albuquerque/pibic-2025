"""
DATA MERGING

Une as notícias falsas e reais revisadas manualmente em um
único dataset balanceado.

Etapas:
    1. lê os CSVs *_filtradas_manually.csv;
    2. padroniza as colunas (o texto das reais é o subtitle);
    3. remove textos nulos, vazios, curtos (< MIN_WORDS
       palavras) e duplicados;
    4. faz undersampling aleatório das reais até igualar
       a quantidade de fakes;
    5. salva o dataset final balanceado e um CSV só com as
       notícias reais usadas.
"""

from pathlib import Path

import pandas as pd


# Textos com menos palavras que isso são descartados
MIN_WORDS = 15

# Semente do sorteio (undersampling e embaralhamento)
RANDOM_STATE = 42


# =========================================================
# CAMINHOS
# =========================================================

# Pasta onde este script está
SCRIPT_DIR = Path(__file__).resolve().parent

# Raiz do projeto (fake-jus-data-scraping)
PROJECT_DIR = SCRIPT_DIR.parent

# Pasta dos CSVs filtrados (saída do data_filtering.py,
# depois da revisão manual)
INPUT_DIR = PROJECT_DIR / "filtering" / "filtered_datasets"

# Arquivos de entrada
FAKE_CSV = INPUT_DIR / "fakes_filtradas_manually.csv"
TRUE_CSV = INPUT_DIR / "reais_filtradas_manually.csv"

# Pasta de saída
OUTPUT_DIR = SCRIPT_DIR / "merged_data"

# Dataset final balanceado (fakes + reais)
OUTPUT_CSV = OUTPUT_DIR / "dataset_final_judiciario.csv"

# Somente as notícias reais selecionadas para o merge
OUTPUT_TRUE_CSV = OUTPUT_DIR / "noticias_reais_usadas.csv"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# CONFERIR CAMINHOS
# =========================================================

print("\nPASTA DO SCRIPT:")
print(SCRIPT_DIR)

print("\nRAIZ DO PROJETO:")
print(PROJECT_DIR)

print("\nCSV DE FAKES:")
print(FAKE_CSV)

print("\nCSV DE REAIS:")
print(TRUE_CSV)

print("\nDATASET FINAL BALANCEADO:")
print(OUTPUT_CSV)

print("\nDATASET SOMENTE COM REAIS USADAS:")
print(OUTPUT_TRUE_CSV)

if not FAKE_CSV.is_file():
    raise FileNotFoundError(
        "O CSV de fakes não foi encontrado em:\n"
        f"{FAKE_CSV}"
    )

if not TRUE_CSV.is_file():
    raise FileNotFoundError(
        "O CSV de reais não foi encontrado em:\n"
        f"{TRUE_CSV}"
    )


# =========================================================
# LER DATASETS
# =========================================================

fake_df = pd.read_csv(FAKE_CSV, encoding="utf-8")
true_df = pd.read_csv(TRUE_CSV, encoding="utf-8")


# =========================================================
# VERIFICAR COLUNAS OBRIGATÓRIAS
# =========================================================

fake_required_columns = {
    "link",
    "date",
    "title",
    "text",
    "classification",
}

true_required_columns = {
    "link",
    "date",
    "title",
    "subtitle",
    "body",
    "classification",
}

missing_fake_columns = fake_required_columns - set(fake_df.columns)
missing_true_columns = true_required_columns - set(true_df.columns)

if missing_fake_columns:
    raise ValueError(
        "Colunas ausentes no dataset de fakes: "
        f"{sorted(missing_fake_columns)}"
    )

if missing_true_columns:
    raise ValueError(
        "Colunas ausentes no dataset de reais: "
        f"{sorted(missing_true_columns)}"
    )


# =========================================================
# PREPARAR FAKES
# =========================================================

# Nas fakes, o conteúdo textual já está na coluna "text"
fake_final = fake_df[
    [
        "link",
        "date",
        "title",
        "text",
        "classification",
    ]
].copy()

# As fakes não têm subtitle e body; as colunas são criadas
# vazias só para permitir a concatenação com as reais
fake_final["subtitle"] = pd.NA
fake_final["body"] = pd.NA


# =========================================================
# PREPARAR REAIS
# =========================================================

true_final = true_df[
    [
        "link",
        "date",
        "title",
        "subtitle",
        "body",
        "classification",
    ]
].copy()

# Nas reais, o conteúdo textual usado é o subtitle
# (a coluna subtitle original é preservada)
true_final["text"] = true_final["subtitle"]


# =========================================================
# PADRONIZAR ORDEM DAS COLUNAS
# =========================================================

common_columns = [
    "link",
    "date",
    "title",
    "subtitle",
    "body",
    "text",
    "classification",
]

fake_final = fake_final[common_columns]
true_final = true_final[common_columns]


# =========================================================
# CONCATENAR
# =========================================================

merged_df = pd.concat(
    [fake_final, true_final],
    ignore_index=True,
)


# =========================================================
# LIMPEZA
# =========================================================

print("\nDATASET ANTES DA LIMPEZA:")
print(merged_df.shape)

print("\nDISTRIBUIÇÃO ORIGINAL:")
print(merged_df["classification"].value_counts(dropna=False))

# Converte classification para número
merged_df["classification"] = pd.to_numeric(
    merged_df["classification"],
    errors="raise",
)

# Garante que existam somente as classes 0 e 1
classes_encontradas = set(merged_df["classification"].dropna().unique())
classes_invalidas = classes_encontradas - {0, 1}

if classes_invalidas:
    raise ValueError(
        "Foram encontradas classificações diferentes "
        f"de 0 e 1: {sorted(classes_invalidas)}"
    )

merged_df["classification"] = merged_df["classification"].astype(int)

# Padroniza as colunas textuais (string + strip)
text_columns = [
    "link",
    "date",
    "title",
    "subtitle",
    "body",
    "text",
]

for column in text_columns:
    merged_df[column] = (
        merged_df[column]
        .astype("string")
        .str.strip()
    )

# Remove textos nulos
merged_df = merged_df[merged_df["text"].notna()].copy()

# Remove textos vazios
merged_df = merged_df[merged_df["text"].ne("")].copy()

# Remove textos com menos de MIN_WORDS palavras
merged_df = merged_df[merged_df["text"].str.count(r"\S+") >= MIN_WORDS].copy()

# Remove textos duplicados
merged_df.drop_duplicates(
    subset=["text"],
    keep="first",
    inplace=True,
)

merged_df.reset_index(drop=True, inplace=True)

print("\nDATASET DEPOIS DA LIMPEZA:")
print(merged_df.shape)

print("\nDISTRIBUIÇÃO DEPOIS DA LIMPEZA:")
print(merged_df["classification"].value_counts().sort_index())


# =========================================================
# SEPARAR CLASSES
# =========================================================

# classification == 1: fake
fake_df_bal = merged_df[merged_df["classification"] == 1].copy()

# classification == 0: real
true_df_disponivel = merged_df[merged_df["classification"] == 0].copy()

qtd_fake = len(fake_df_bal)
qtd_true = len(true_df_disponivel)

print("\nREGISTROS DISPONÍVEIS:")
print(f"Fakes: {qtd_fake}")
print(f"Reais: {qtd_true}")


# =========================================================
# VALIDAR ANTES DO BALANCEAMENTO
# =========================================================

if qtd_fake == 0:
    raise ValueError("Nenhuma fake permaneceu após a limpeza.")

if qtd_true == 0:
    raise ValueError("Nenhuma notícia real permaneceu após a limpeza.")

if qtd_true < qtd_fake:
    raise ValueError(
        "Não existem notícias reais suficientes para "
        "igualar a quantidade de fakes. "
        f"Fakes: {qtd_fake}; reais: {qtd_true}."
    )


# =========================================================
# RANDOM UNDERSAMPLING DAS REAIS
# =========================================================

# Sorteia a mesma quantidade de reais que de fakes
true_df_bal = true_df_disponivel.sample(
    n=qtd_fake,
    replace=False,
    random_state=RANDOM_STATE,
).copy()

true_df_bal.reset_index(drop=True, inplace=True)


# =========================================================
# DATASET SOMENTE COM AS REAIS UTILIZADAS
# =========================================================

# Contém exatamente as reais do dataset final, preservando
# title, subtitle e body (text é uma cópia de subtitle)
true_used_df = true_df_bal[
    [
        "link",
        "date",
        "title",
        "subtitle",
        "body",
        "text",
        "classification",
    ]
].copy()

# Validações
if not true_used_df["classification"].eq(0).all():
    raise RuntimeError(
        "O dataset separado de notícias reais contém "
        "registros cuja classificação não é 0."
    )

if not true_used_df["text"].equals(true_used_df["subtitle"]):
    raise RuntimeError(
        "A coluna text das notícias reais não corresponde "
        "à coluna subtitle."
    )

true_used_df.to_csv(
    OUTPUT_TRUE_CSV,
    index=False,
    encoding="utf-8",
)


# =========================================================
# DATASET FINAL BALANCEADO
# =========================================================

final_df = pd.concat(
    [fake_df_bal, true_df_bal],
    ignore_index=True,
)

# Embaralha todo o dataset
final_df = final_df.sample(
    frac=1,
    random_state=RANDOM_STATE,
).reset_index(drop=True)

# Mantém só as colunas comuns a fakes e reais
final_df = final_df[
    [
        "link",
        "date",
        "title",
        "text",
        "classification",
    ]
].copy()


# =========================================================
# VALIDAR BALANCEAMENTO
# =========================================================

class_counts = final_df["classification"].value_counts()

qtd_fake_final = int(class_counts.get(1, 0))
qtd_true_final = int(class_counts.get(0, 0))

if qtd_fake_final != qtd_true_final:
    raise RuntimeError(
        "O dataset final não ficou balanceado. "
        f"Fakes: {qtd_fake_final}; "
        f"reais: {qtd_true_final}."
    )

# O CSV de reais deve ter a mesma quantidade de reais do merge
if len(true_used_df) != qtd_true_final:
    raise RuntimeError(
        "A quantidade de notícias no dataset de reais "
        "não corresponde à quantidade usada no merge. "
        f"Reais no merge: {qtd_true_final}; "
        f"reais no CSV separado: {len(true_used_df)}."
    )

final_df.to_csv(
    OUTPUT_CSV,
    index=False,
    encoding="utf-8",
)


# =========================================================
# INFORMAÇÕES FINAIS
# =========================================================

print("\nDATASET FINAL BALANCEADO:")
print(final_df.shape)

print("\nDISTRIBUIÇÃO FINAL:")
print(final_df["classification"].value_counts().sort_index())

print(
    "\nBALANCEAMENTO CONFIRMADO:"
    f"\n- Fakes: {qtd_fake_final}"
    f"\n- Reais: {qtd_true_final}"
    f"\n- Total: {len(final_df)}"
)

print("\nDATASET SOMENTE COM AS REAIS UTILIZADAS:")
print(true_used_df.shape)

print("\nCOLUNAS DO DATASET DE REAIS:")
print(list(true_used_df.columns))

print(
    "\nARQUIVO BALANCEADO SALVO EM:"
    f"\n{OUTPUT_CSV.resolve()}"
)

print(
    "\nARQUIVO COM AS REAIS UTILIZADAS SALVO EM:"
    f"\n{OUTPUT_TRUE_CSV.resolve()}"
)
