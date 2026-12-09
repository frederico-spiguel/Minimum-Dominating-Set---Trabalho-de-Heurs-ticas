"""Extrai os resultados por instância publicados por Casado et al. (2023).

Fonte: planilha Code/results/experiments.xlsx do repositório público dos autores
(https://github.com/AlejandraCasado/MinimumDominatingSet), guardada aqui como
ref/casado2023_experiments.xlsx. As folhas 8 e 9 correspondem às Tabelas 6 e 7 do
artigo (28 instâncias da literatura e 96 instâncias novas). Para cada instância e
algoritmo (IG, RLS, ILP, ACO-LS, ACO-PP-LS, ACO-LS-S) são extraídos o valor da
solução (OF; média das execuções, quando o algoritmo é estocástico) e o tempo (s),
além da melhor solução conhecida (Best) informada pelos autores.

Uso:  python ref/extract_casado_table.py      (requer openpyxl)
Saída: results/literatura_casado.csv
"""
from __future__ import annotations

import csv
import os

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "casado2023_experiments.xlsx")
OUT = os.path.join(HERE, "..", "results", "literatura_casado.csv")
ALGS = ["IG", "RLS", "ILP", "ACO-LS", "ACO-PP-LS", "ACO-LS-S"]


def norm_alg(s: str) -> str:
    return s.strip().replace(" ", "-")


def sheet_rows(ws, header_row: int, name_col: int):
    """Lê o bloco por instância: linha `header_row` tem os nomes dos algoritmos e a
    linha seguinte os rótulos das colunas (OF, Time...)."""
    rows = list(ws.iter_rows(values_only=True))
    algs_row, labels = rows[header_row], rows[header_row + 1]
    cols = {}
    current = None
    for j, lab in enumerate(labels):
        if j < len(algs_row) and algs_row[j]:
            current = norm_alg(str(algs_row[j]))
        if lab is None or current is None:
            continue
        lab = str(lab).strip().lower().replace(" ", "")
        if lab.startswith("of"):
            cols[(current, "of")] = j
        elif lab.startswith("time"):
            cols[(current, "time")] = j
    best_col = max(j for j, lab in enumerate(labels) if lab and str(lab).strip() == "Best")
    for r in rows[header_row + 2:]:
        name = r[name_col]
        if not name:
            continue
        rec = {"inst": str(name).strip().removesuffix(".txt"), "best": r[best_col]}
        for a in ALGS:
            rec[f"{a}_of"] = r[cols[(a, "of")]]
            rec[f"{a}_time"] = r[cols[(a, "time")]]
        yield rec


def main() -> None:
    wb = openpyxl.load_workbook(SRC, data_only=True)
    out = []
    # folha 8: 28 instâncias da literatura (cabeçalho nas linhas 13–14, nome na coluna 0)
    for rec in sheet_rows(wb.worksheets[7], 12, 0):
        out.append({"conjunto": "literatura", **rec})
    # folha 9: 96 instâncias novas (cabeçalho nas linhas 12–13, nome na coluna 1)
    for rec in sheet_rows(wb.worksheets[8], 11, 1):
        out.append({"conjunto": "novas", **rec})
    fields = ["conjunto", "inst", "best"] + [f"{a}_{x}" for a in ALGS for x in ("of", "time")]
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(out)
    print(len(out), "instâncias gravadas em", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
