import pandas as pd
import numpy as np

# Caminho do arquivo CSV
csv_path = "./results/stack_30_e190/results.csv"

# Colunas
columns={
    "transMetric": "Métrica Translação",
    "rotMetric": "Métrica Rotação",
    "page": "Páginas",
    "bbox_area": r"\textit{Bounding Box}"
}

# Para cada grupo: pega a linha com menor bbox_area e substitui o page pelo máximo do grupo
def select_min_bbox(g):
    row = g.loc[g["bbox_area"].idxmin()].copy()  # copia a linha mínima
    row["page"] = g["page"].max()                # substitui pelo maior valor de page
    return row


# Lê o CSV
df_raw = pd.read_csv(csv_path, sep=";", decimal=",")
df_raw = df_raw.drop(columns=["heuristic"])  # Remove coluna desnecessária
# Remove rows where 'page' (or 'pages') equals 4
if "pages" in df_raw.columns:
    df_raw = df_raw[df_raw["pages"].astype(str) != "4"]
else:
    df_raw = df_raw[df_raw["page"].astype(str) != "4"]
# Converte tipos explicitamente (caso necessário)
df_raw["page"] = pd.to_numeric(df_raw["page"], errors="coerce")
df_raw["bbox_area"] = pd.to_numeric(df_raw["bbox_area"], errors="coerce")

# Agrupa pelas duas primeiras colunas
grouped = df_raw.groupby(["transMetric", "rotMetric"], as_index=False)

# Seleciona a linha com menor bbox_area e ajusta o page para o máximo dentro do grupo
df = grouped.apply(select_min_bbox).reset_index(drop=True)

# Arredonda bbox_area para inteiro
df["bbox_area"] = df["bbox_area"].round().astype(int)

# Ordena o DataFrame pelos critérios desejados
df = df.sort_values(by=["page", "bbox_area"], ascending=[True, True])

# Renomeia colunas para o formato desejado
df = df.rename(columns=columns)

# Define os alinhamentos das colunas (centradas)
col_align = ">{\\centering\\arraybackslash}p{2.8cm}"
col_defs = " ".join([col_align for _ in df.columns])

# Cabeçalhos com nomes formatados
header = " & ".join(df.columns) + " \\\\"

# Corpo da tabela
rows = []
for _, row in df.iterrows():
    row_values = [str(v) for v in row]
    rows.append(" & ".join(row_values) + " \\\\")

table_body = "\n        ".join(rows)

# Template da tabela LaTeX
latex_table = fr"""
\begin{{table}}[!ht]
    \centering
    \caption{{Tabela gerada automaticamente a partir do CSV.}}
    \begin{{tabular}}{{{col_defs}}}
        \toprule
        {header}
        \midrule
        {table_body}
        \bottomrule
    \end{{tabular}}
    \vspace{{0.3em}}
    \label{{tab:auto_generated}}
\end{{table}}
"""

# Salva a saída em arquivo
with open("tabela_latex.tex", "w", encoding="utf-8") as f:
    f.write(latex_table)

print("✅ Tabela LaTeX gerada e salva em 'tabela_latex.tex'")
