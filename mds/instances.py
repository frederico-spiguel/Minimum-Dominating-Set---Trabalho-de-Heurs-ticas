"""Metadados das instâncias do PACE 2025: grupos estruturais (Seção 6.3) e
conjunto de treino usado no ajuste de parâmetros (Seção 6.5)."""
from __future__ import annotations

import csv
import os
import random

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(BASE, "results")
INST_DIR = os.path.join(BASE, "instances", "pace_exact")

GROUPS = [
    ("n < 5 mil", 0, 5_000),
    ("5 mil ≤ n < 20 mil", 5_000, 20_000),
    ("20 mil ≤ n < 100 mil", 20_000, 100_000),
    ("n ≥ 100 mil", 100_000, 10**12),
]

FAMILIES = [
    ("G1", "Esparsos de grau baixo (grau médio < 3,3)"),
    ("G2", "Família com n = 6.255 ou 8.340 e grau médio 3,86"),
    ("G3", "Hubs + caminhos, grau médio ≈ 5,9"),
    ("G4", "Demais instâncias com n < 500 mil"),
    ("G5", "Hubs + caminhos, n > 500 mil"),
]


def family(n: int, m: int) -> str:
    d = 2 * m / n
    if (n, m) in ((6255, 12060), (8340, 16080)):
        return "G2"
    if d < 3.3:
        return "G1"
    if n >= 500_000:
        return "G5"
    if 5.8 <= d <= 6.0:
        return "G3"
    return "G4"


def load_meta() -> dict[str, dict]:
    """inst -> {n, m, best, status, family} (de resultados.csv e best_known.csv)."""
    meta = {}
    with open(os.path.join(RESULTS, "resultados.csv")) as fh:
        for r in csv.DictReader(fh):
            n, m = int(r["n"]), int(r["m"])
            meta[r["inst"]] = {"n": n, "m": m, "family": family(n, m)}
    for i, b in known_best().items():
        if i in meta:
            meta[i].update(best=b["best"], status=b["status"], ref=b["ref"])
    return meta


def known_best() -> dict[str, dict]:
    """Best de cada instância do PACE: o menor conjunto dominante conhecido, entre a
    referência externa (ótimo do resolvedor exato ou limite superior do CP-SAT, em
    best_known.csv) e as soluções do experimento final do IG (resultados_ig.csv), todas
    verificadas. É o mesmo critério usado nas instâncias de Casado et al. (2023).
    inst -> {best, ref, status, time_exact}; ref é o valor da referência externa."""
    out = {}
    with open(os.path.join(RESULTS, "best_known.csv")) as fh:
        for r in csv.DictReader(fh):
            out[r["inst"]] = {"best": int(r["best"]), "ref": int(r["best"]),
                              "status": r["status"], "time_exact": float(r["time_exact"])}
    ig = os.path.join(RESULTS, "resultados_ig.csv")
    if os.path.exists(ig):
        with open(ig) as fh:
            for r in csv.DictReader(fh):
                b = out.get(r["inst"])
                if b and int(r["size"]) < b["best"]:
                    assert b["status"] != "opt", f"IG abaixo do ótimo em {r['inst']}"
                    b["best"] = int(r["size"])
    return out


# Conjunto de treino: 20 instâncias sorteadas (semente 2026) com estratificação
# proporcional aos grupos estruturais (44, 23, 13, 10 e 10 instâncias).
TRAIN_SIZE = {"G1": 9, "G2": 4, "G3": 3, "G4": 2, "G5": 2}
TRAIN_SEED = 2026


def training_set(meta: dict[str, dict]) -> list[str]:
    rng = random.Random(TRAIN_SEED)
    out = []
    for fam, size in TRAIN_SIZE.items():
        pool = sorted(i for i, x in meta.items() if x["family"] == fam)
        out += rng.sample(pool, size)
    return sorted(out)
