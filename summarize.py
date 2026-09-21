"""Resume results/resultados.csv: estatísticas por heurística e por classe de
tamanho, figuras da Seção 6.3 e results/doc_data.json (usado pelo relatório)."""
from __future__ import annotations

import csv
import json
import os
import platform
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(BASE, "results")
FIGS = os.path.join(BASE, "figs")
HS = ["1", "2", "3"]
COLORS = {"1": "#2a78d6", "2": "#eb6834", "3": "#1baf7a"}   # paleta categórica (slots 1-3)
MARKERS = {"1": "o", "2": "s", "3": "^"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"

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


def family(r):
    d = 2 * r["m"] / r["n"]
    if (r["n"], r["m"]) in ((6255, 12060), (8340, 16080)):
        return "G2"
    if d < 3.3:
        return "G1"
    if r["n"] >= 500_000:
        return "G5"
    if 5.8 <= d <= 6.0:
        return "G3"
    return "G4"


def load():
    # valores de referência (sempre relidos daqui, para que o gap reflita o Best atual)
    ref = {}
    with open(os.path.join(RES, "best_known.csv")) as fh:
        for r in csv.DictReader(fh):
            ref[r["inst"]] = r
    rows = []
    with open(os.path.join(RES, "resultados.csv")) as fh:
        for r in csv.DictReader(fh):
            for k in ("n", "m", "HC1", "ER1", "HC2", "ER2", "HC3", "ER3"):
                r[k] = int(r[k])
            for k in ("t1", "t2", "t3", "tER1", "tER2", "tER3"):
                r[k] = float(r[k])
            b = ref[r["inst"]]
            r["best"] = int(b["best"])
            r["best_status"] = b["status"]
            r["t_exact"] = float(b["time_exact"])
            for k in HS:
                r[f"gap{k}"] = round(100.0 * (r[f"ER{k}"] - r["best"]) / r["best"], 2)
            rows.append(r)
    degs = json.load(open(os.path.join(RES, "degree_stats.json")))
    for r in rows:
        f1, f2, dmax, _ = degs[r["inst"]]
        r["frac_deg1"], r["frac_deg_le2"], r["max_deg"] = f1, f2, dmax
        r["avg_deg"] = 2 * r["m"] / r["n"]
        r["family"] = family(r)
        best_er = min(r["ER1"], r["ER2"], r["ER3"])
        for k in HS:
            r[f"raw_gap{k}"] = 100.0 * (r[f"HC{k}"] - r["best"]) / r["best"]
            r[f"red{k}"] = 100.0 * (r[f"HC{k}"] - r[f"ER{k}"]) / r[f"HC{k}"]
            r[f"win{k}"] = int(r[f"ER{k}"] == best_er)
            r[f"tt{k}"] = r[f"t{k}"] + r[f"tER{k}"]
    return rows


def stats(rows):
    out = {}
    for k in HS:
        g = [r[f"gap{k}"] for r in rows]
        out[k] = {
            "gap_mean": st.mean(g), "gap_median": st.median(g), "gap_max": max(g),
            "gap_min": min(g),
            "raw_gap_mean": st.mean(r[f"raw_gap{k}"] for r in rows),
            "n_opt": sum(1 for x in g if x == 0),
            "n_win": sum(r[f"win{k}"] for r in rows),
            "n_strict_win": sum(1 for r in rows if r[f"ER{k}"] < min(r[f"ER{j}"] for j in HS if j != k)),
            "red_mean": st.mean(r[f"red{k}"] for r in rows),
            "red_max": max(r[f"red{k}"] for r in rows),
            "n_red": sum(1 for r in rows if r[f"ER{k}"] < r[f"HC{k}"]),
            "t_mean": st.mean(r[f"t{k}"] for r in rows),
            "tER_mean": st.mean(r[f"tER{k}"] for r in rows),
            "tt_mean": st.mean(r[f"tt{k}"] for r in rows),
            "tt_total": sum(r[f"tt{k}"] for r in rows),
            "tt_max": max(r[f"tt{k}"] for r in rows),
        }
    return out


def fig_profile(rows):
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
    xmax = max(r[f"gap{k}"] for r in rows for k in HS) * 1.05
    for k in HS:
        g = np.sort([r[f"gap{k}"] for r in rows])
        x = np.concatenate([[0], g, [xmax]])
        y = np.concatenate([[np.mean(g <= 0)], np.arange(1, len(g) + 1) / len(g), [1.0]])
        # degraus: fração de instâncias com gap <= x
        xs, ys = [0.0], [float(np.mean(g <= 0))]
        for i, v in enumerate(g):
            xs += [v, v]
            ys += [ys[-1], (i + 1) / len(g)]
        xs.append(xmax); ys.append(1.0)
        label = f"HC{k} + ER{k}"
        ax.plot(xs, ys, color=COLORS[k], lw=2, label=label, solid_joinstyle="miter")
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("gap (%) em relação ao Best", color=INK, fontsize=9)
    ax.set_ylabel("fração de instâncias com gap ≤ x", color=INK, fontsize=9)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "perfil_gap.png"), facecolor="white")
    plt.close(fig)


def fig_time(rows):
    fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=200)
    for k in HS:
        ax.scatter([r["n"] + r["m"] for r in rows], [r[f"tt{k}"] for r in rows], s=22,
                   marker=MARKERS[k], facecolor=COLORS[k], edgecolor="white", linewidth=0.6,
                   label=f"HC{k} + ER{k}", zorder=3, alpha=0.95)
    ax.set_xscale("log")
    ax.set_yscale("log")
    # referência: crescimento linear (inclinação 1), ancorada na mediana da HC1
    xs = np.array([min(r["n"] + r["m"] for r in rows), max(r["n"] + r["m"] for r in rows)], dtype=float)
    c = np.median([r["tt1"] / (r["n"] + r["m"]) for r in rows])
    ax.plot(xs, c * xs, color=MUTED, lw=1, ls="--", zorder=2)
    ax.text(xs[1], c * xs[1] * 0.55, "linear", color=MUTED, fontsize=8, ha="right", va="top")
    ax.set_xlabel("tamanho da instância n + m (escala log)", color=INK, fontsize=9)
    ax.set_ylabel("tempo HC + ER (s, escala log)", color=INK, fontsize=9)
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "tempo_vs_tamanho.png"), facecolor="white")
    plt.close(fig)


def main():
    rows = load()
    rows.sort(key=lambda r: r["inst"])
    groups = []
    for label, lo, hi in GROUPS:
        sub = [r for r in rows if lo <= r["n"] < hi]
        if not sub:
            continue
        groups.append({"label": label, "count": len(sub),
                       "n_min": min(r["n"] for r in sub), "n_max": max(r["n"] for r in sub),
                       "avg_deg": st.mean(2 * r["m"] / r["n"] for r in sub),
                       "n_opt_ref": sum(1 for r in sub if r["best_status"] == "opt"),
                       "stats": stats(sub)})
    overall = stats(rows)
    fams = []
    for key, label in FAMILIES:
        sub = [r for r in rows if r["family"] == key]
        fams.append({"key": key, "label": label, "count": len(sub),
                     "insts": [r["inst"] for r in sub],
                     "n_min": min(r["n"] for r in sub), "n_max": max(r["n"] for r in sub),
                     "deg_min": min(r["avg_deg"] for r in sub), "deg_max": max(r["avg_deg"] for r in sub),
                     "maxdeg_min": min(r["max_deg"] for r in sub), "maxdeg_max": max(r["max_deg"] for r in sub),
                     "le2_mean": st.mean(r["frac_deg_le2"] for r in sub),
                     "deg1_mean": st.mean(r["frac_deg1"] for r in sub),
                     "ratio_mean": st.mean(r["best"] / r["n"] for r in sub),
                     "stats": stats(sub)})
    fig_profile(rows)
    fig_time(rows)
    cpu = "?"
    try:
        for ln in open("/proc/cpuinfo"):
            if ln.startswith("model name"):
                cpu = ln.split(":", 1)[1].strip(); break
    except OSError:
        pass
    data = {
        "rows": rows,
        "groups": groups,
        "families": fams,
        "overall": overall,
        "n_inst": len(rows),
        "n_opt_ref": sum(1 for r in rows if r["best_status"] == "opt"),
        "n_range": [min(r["n"] for r in rows), max(r["n"] for r in rows)],
        "m_range": [min(r["m"] for r in rows), max(r["m"] for r in rows)],
        "avg_deg_mean": st.mean(2 * r["m"] / r["n"] for r in rows),
        "avg_deg_median": st.median(2 * r["m"] / r["n"] for r in rows),
        "avg_deg_max": max(2 * r["m"] / r["n"] for r in rows),
        "exact_time_total": sum(r["t_exact"] or 0 for r in rows),
        "env": {"python": platform.python_version(), "cpu": cpu,
                "cores": os.cpu_count(), "kernel": platform.release()},
    }
    with open(os.path.join(RES, "doc_data.json"), "w") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    # resumo no terminal
    print("instâncias:", len(rows), "ótimos de referência:", data["n_opt_ref"])
    for k in HS:
        o = overall[k]
        print(f"HC{k}: gap médio {o['gap_mean']:.2f}% (bruto {o['raw_gap_mean']:.2f}%), mediana {o['gap_median']:.2f}, "
              f"max {o['gap_max']:.2f}, ótimos {o['n_opt']}, vitórias {o['n_win']} (estritas {o['n_strict_win']}), "
              f"redução ER {o['red_mean']:.2f}% (em {o['n_red']} inst.), t médio {o['tt_mean']:.3f}s, total {o['tt_total']:.1f}s, max {o['tt_max']:.2f}s")
    for f in fams:
        print(f["key"], f["count"], "deg %.2f-%.2f" % (f["deg_min"], f["deg_max"]), "maxdeg", f["maxdeg_min"], f["maxdeg_max"],
              "le2 %.2f" % f["le2_mean"], "deg1 %.3f" % f["deg1_mean"], "best/n %.3f" % f["ratio_mean"],
              {k: (round(f["stats"][k]["gap_mean"], 2), f["stats"][k]["n_opt"], f["stats"][k]["n_win"]) for k in HS})
    for gr in groups:
        print(gr["label"], gr["count"], {k: round(gr["stats"][k]["gap_mean"], 2) for k in HS},
              {k: round(gr["stats"][k]["tt_mean"], 3) for k in HS})


if __name__ == "__main__":
    main()
