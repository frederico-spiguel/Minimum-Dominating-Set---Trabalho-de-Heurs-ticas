"""Resume results/resultados.csv: estatísticas por heurística e por classe de
tamanho, figuras da Seção 6.3 e results/doc_data.json (usado pelo relatório)."""
from __future__ import annotations

import csv
import json
import os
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

# Máquina em que foram rodados os experimentos das construtivas e da busca local
# (run_experiments.py e run_local_search.py, 1ª e 2ª entregas). Fixada aqui para que
# rodar este script em outra máquina não altere a descrição desses experimentos; a
# máquina do Iterated Greedy fica em results/ambiente_ig.json.
ENV_HCBL = {"python": "3.13.18", "cpu": "Intel(R) Xeon(R) Processor @ 2.10GHz",
            "cores": 2, "kernel": "6.18.44-fc-v726"}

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
    # resultados da busca local (Seção 4)
    bl = {}
    bl_path = os.path.join(RES, "resultados_bl.csv")
    if os.path.exists(bl_path):
        with open(bl_path) as fh:
            for r in csv.DictReader(fh):
                bl[r["inst"]] = r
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
        b = bl.get(r["inst"])
        if b:
            for k in HS:
                r[f"BL{k}"] = int(b[f"BL{k}"])
                r[f"tBL{k}"] = float(b[f"tBL{k}"])
                r[f"ttBL{k}"] = r[f"tt{k}"] + r[f"tBL{k}"]
                r[f"gapBL{k}"] = round(100.0 * (r[f"BL{k}"] - r["best"]) / r["best"], 2)
                r[f"redBL{k}"] = 100.0 * (r[f"ER{k}"] - r[f"BL{k}"]) / r[f"ER{k}"]
                r[f"passes{k}"] = int(b[f"passes{k}"])
                r[f"swap{k}"] = int(b[f"swap{k}"])
                r[f"plateau{k}"] = int(b[f"plateau{k}"])
                r[f"conv{k}"] = int(b[f"conv{k}"])
                assert r[f"ini{k}" if False else f"BL{k}"] <= int(b[f"ini{k}"])
                assert int(b[f"ini{k}"]) == r[f"ER{k}"], (r["inst"], k)
            best_bl = min(r[f"BL{k}"] for k in HS)
            for k in HS:
                r[f"winBL{k}"] = int(r[f"BL{k}"] == best_bl)
            r["best_bl"] = best_bl
    return rows


def stats_bl(rows):
    """Estatísticas da busca local a partir de cada solução inicial."""
    out = {}
    for k in HS:
        g = [r[f"gapBL{k}"] for r in rows]
        out[k] = {
            "gap_mean": st.mean(g), "gap_median": st.median(g), "gap_max": max(g),
            "gap_ini_mean": st.mean(r[f"gap{k}"] for r in rows),
            "n_opt": sum(1 for x in g if x == 0),
            "n_win": sum(r[f"winBL{k}"] for r in rows),
            "n_strict_win": sum(1 for r in rows
                                if r[f"BL{k}"] < min(r[f"BL{j}"] for j in HS if j != k)),
            "n_improved": sum(1 for r in rows if r[f"BL{k}"] < r[f"ER{k}"]),
            "red_mean": st.mean(r[f"redBL{k}"] for r in rows),
            "red_max": max(r[f"redBL{k}"] for r in rows),
            "t_mean": st.mean(r[f"tBL{k}"] for r in rows),
            "t_total": sum(r[f"tBL{k}"] for r in rows),
            "t_max": max(r[f"tBL{k}"] for r in rows),
            "tt_total": sum(r[f"ttBL{k}"] for r in rows),
            "tt_max": max(r[f"ttBL{k}"] for r in rows),
            "passes_median": st.median(r[f"passes{k}"] for r in rows),
            "passes_max": max(r[f"passes{k}"] for r in rows),
            "swaps": sum(r[f"swap{k}"] for r in rows),
            "plateau": sum(r[f"plateau{k}"] for r in rows),
            "n_conv": sum(r[f"conv{k}"] for r in rows),
        }
    gb = [100.0 * (r["best_bl"] - r["best"]) / r["best"] for r in rows]
    out["melhor"] = {"gap_mean": st.mean(gb), "n_opt": sum(1 for x in gb if x == 0),
                     "gap_max": max(gb)}
    out["n_iguais"] = sum(1 for r in rows if len({r[f"BL{k}"] for k in HS}) == 1)
    return out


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


def _profile_xy(values, xmax):
    xs, ys = [0.0], [float(sum(1 for v in values if v <= 0)) / len(values)]
    for i, v in enumerate(sorted(values)):
        xs += [v, v]
        ys += [ys[-1], (i + 1) / len(values)]
    xs.append(xmax)
    ys.append(1.0)
    return xs, ys


def _style(ax):
    ax.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)


def fig_profile_bl(rows):
    """Perfil de desempenho da busca local, com a melhor construtiva como referência."""
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
    xmax = max(max([r[f"gapBL{k}"] for k in HS] + [r["gap3"]]) for r in rows) * 1.05
    xs, ys = _profile_xy([r["gap3"] for r in rows], xmax)
    ax.plot(xs, ys, color=MUTED, lw=1.4, ls="--", label="HC3 + ER3 (sem busca local)")
    for k in HS:
        xs, ys = _profile_xy([r[f"gapBL{k}"] for r in rows], xmax)
        ax.plot(xs, ys, color=COLORS[k], lw=2, label=f"BL a partir de HC{k} + ER{k}")
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("gap (%) em relação ao Best", color=INK, fontsize=9)
    ax.set_ylabel("fração de instâncias com gap ≤ x", color=INK, fontsize=9)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    _style(ax)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "perfil_bl.png"), facecolor="white")
    plt.close(fig)


def fig_ganho(fams):
    """Gap médio antes e depois da busca local, por grupo estrutural."""
    if not fams:
        return
    fig, axes = plt.subplots(1, len(fams), figsize=(9.2, 3.1), dpi=200,
                             sharey=True, squeeze=False)
    axes = axes[0]
    ymax = max(max(f["stats"][k]["gap_mean"] for k in HS) for f in fams) * 1.12
    for ax, f in zip(axes, fams):
        ends = []
        for k in HS:
            y0 = f["stats"][k]["gap_mean"]
            y1 = f["stats_bl"][k]["gap_mean"]
            ax.plot([0, 1], [y0, y1], color=COLORS[k], lw=2, marker=MARKERS[k],
                    markersize=5, markerfacecolor=COLORS[k], markeredgecolor="white",
                    markeredgewidth=0.8, label=f"HC{k}", clip_on=False, zorder=3)
            ends.append(y1)
        # rótulos finais: um por painel quando os três valores quase coincidem
        lo, hi = min(ends), max(ends)
        txt = f"{lo:.1f}".replace(".", ",") if hi - lo < 0.25 else \
            f"{lo:.1f}–{hi:.1f}".replace(".", ",")
        ax.annotate(txt, (1, (lo + hi) / 2), textcoords="offset points",
                    xytext=(8, 0), fontsize=8, color=MUTED, va="center")
        ax.set_title(f["key"], fontsize=10, color=INK)
        ax.set_xlim(-0.15, 1.45)
        ax.set_ylim(0, ymax)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["constr.", "+ BL"], fontsize=8)
        _style(ax)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("gap médio (%)", color=INK, fontsize=9)
    axes[0].legend(frameon=False, fontsize=8, loc="upper right", handlelength=1.4)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "ganho_grupos.png"), facecolor="white")
    plt.close(fig)


def hc_tests(rows):
    """Testes não paramétricos (Derrac et al., 2011) sobre o gap por instância:
    Friedman entre as três construtivas (com ER) e entre as três BL, Wilcoxon
    pareado entre cada par com correção de Holm, e Wilcoxon de cada construtiva
    contra a sua BL."""
    import numpy as np
    import scipy.stats as sps
    from summarize_mh import holm, wilcoxon, ranks_matrix
    out = {}
    for tag, col in (("hc", "gap{}"), ("bl", "gapBL{}")):
        mat = np.array([[r[col.format(k)] for k in (1, 2, 3)] for r in rows])
        fr = sps.friedmanchisquare(*mat.T)
        ranks = ranks_matrix(mat).mean(axis=0)
        pairs = {f"{a}-{b}": wilcoxon(mat[:, a - 1], mat[:, b - 1]) for a, b in ((1, 2), (1, 3), (2, 3))}
        adj = holm({k: v["p"] for k, v in pairs.items()})
        for k in pairs:
            pairs[k]["p_holm"] = adj[k]
        out[tag] = {"chi2": float(fr.statistic), "p": float(fr.pvalue),
                    "ranks": {str(k): float(ranks[k - 1]) for k in (1, 2, 3)}, "pairs": pairs}
    vs = {str(k): wilcoxon([r[f"gapBL{k}"] for r in rows], [r[f"gap{k}"] for r in rows]) for k in (1, 2, 3)}
    adj = holm({k: v["p"] for k, v in vs.items()})
    for k in vs:
        vs[k]["p_holm"] = adj[k]
    out["bl_vs_hc"] = vs
    return out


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
    overall_bl = stats_bl(rows)
    fams = []
    for key, label in FAMILIES:
        sub = [r for r in rows if r["family"] == key]
        if not sub:          # permite rodar com um subconjunto das instâncias
            continue
        fams.append({"key": key, "label": label, "count": len(sub),
                     "insts": [r["inst"] for r in sub],
                     "n_min": min(r["n"] for r in sub), "n_max": max(r["n"] for r in sub),
                     "deg_min": min(r["avg_deg"] for r in sub), "deg_max": max(r["avg_deg"] for r in sub),
                     "maxdeg_min": min(r["max_deg"] for r in sub), "maxdeg_max": max(r["max_deg"] for r in sub),
                     "le2_mean": st.mean(r["frac_deg_le2"] for r in sub),
                     "deg1_mean": st.mean(r["frac_deg1"] for r in sub),
                     "ratio_mean": st.mean(r["best"] / r["n"] for r in sub),
                     "stats": stats(sub), "stats_bl": stats_bl(sub)})
    fig_profile(rows)
    fig_time(rows)
    fig_profile_bl(rows)
    data = {
        "rows": rows,
        "groups": groups,
        "families": fams,
        "overall": overall,
        "overall_bl": overall_bl,
        "n_inst": len(rows),
        "n_opt_ref": sum(1 for r in rows if r["best_status"] == "opt"),
        "n_range": [min(r["n"] for r in rows), max(r["n"] for r in rows)],
        "m_range": [min(r["m"] for r in rows), max(r["m"] for r in rows)],
        "avg_deg_mean": st.mean(2 * r["m"] / r["n"] for r in rows),
        "avg_deg_median": st.median(2 * r["m"] / r["n"] for r in rows),
        "avg_deg_max": max(2 * r["m"] / r["n"] for r in rows),
        "exact_time_total": sum(r["t_exact"] or 0 for r in rows),
        "env": ENV_HCBL,
        "hc_tests": hc_tests(rows),
    }
    fig_ganho(fams)
    # Iterated Greedy: estudo de parâmetros, experimento final e literatura
    import summarize_mh
    from mds.instances import load_meta
    data.update(summarize_mh.build(load_meta()))
    with open(os.path.join(RES, "doc_data.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    # resumo no terminal
    print("instâncias:", len(rows), "ótimos de referência:", data["n_opt_ref"])
    for k in HS:
        o = overall[k]
        print(f"HC{k}: gap médio {o['gap_mean']:.2f}% (bruto {o['raw_gap_mean']:.2f}%), mediana {o['gap_median']:.2f}, "
              f"max {o['gap_max']:.2f}, ótimos {o['n_opt']}, vitórias {o['n_win']} (estritas {o['n_strict_win']}), "
              f"redução ER {o['red_mean']:.2f}% (em {o['n_red']} inst.), t médio {o['tt_mean']:.3f}s, total {o['tt_total']:.1f}s, max {o['tt_max']:.2f}s")
    for k in HS:
        b = overall_bl[k]
        print(f"BL{k}: gap {b['gap_ini_mean']:.2f}% -> {b['gap_mean']:.2f}% (mediana {b['gap_median']:.2f}, max {b['gap_max']:.2f}), "
              f"ótimos {b['n_opt']}, melhorou {b['n_improved']}, redução {b['red_mean']:.2f}%, "
              f"t médio {b['t_mean']:.3f}s (total {b['t_total']:.1f}s, max {b['t_max']:.2f}s), "
              f"passes med {b['passes_median']:.0f}, trocas {b['swaps']}, platô {b['plateau']}, conv {b['n_conv']}")
    print("melhor das três BL:", round(overall_bl["melhor"]["gap_mean"], 2), "%, ótimos",
          overall_bl["melhor"]["n_opt"], "| iguais nas três:", overall_bl["n_iguais"])
    for f in fams:
        print(f["key"], f["count"], "deg %.2f-%.2f" % (f["deg_min"], f["deg_max"]), "maxdeg", f["maxdeg_min"], f["maxdeg_max"],
              "le2 %.2f" % f["le2_mean"], "deg1 %.3f" % f["deg1_mean"], "best/n %.3f" % f["ratio_mean"],
              {k: (round(f["stats"][k]["gap_mean"], 2), f["stats"][k]["n_opt"], f["stats"][k]["n_win"]) for k in HS})
    for gr in groups:
        print(gr["label"], gr["count"], {k: round(gr["stats"][k]["gap_mean"], 2) for k in HS},
              {k: round(gr["stats"][k]["tt_mean"], 3) for k in HS})
    summarize_mh.report(data)


if __name__ == "__main__":
    main()
