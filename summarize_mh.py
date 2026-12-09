"""Análise dos experimentos do Iterated Greedy (Seções 6.3, 6.4.3 e 6.5).

Chamado por summarize.py; lê
  results/tuning.csv, results/tuning_choice.json       (estudo de parâmetros)
  results/resultados_ig.csv, results/traces_ig.jsonl    (experimento final, PACE)
  results/ambiente_ig.json                              (máquina do experimento final)
  results/literatura_casado.csv, results/resultados_ig_casado.csv  (comparação)
e devolve os campos correspondentes de results/doc_data.json, além das figuras
figs/perfil_ig.png e figs/convergencia_ig.png.

Testes estatísticos (Derrac et al., 2011): teste de Friedman para comparar várias
configurações sobre as mesmas instâncias; teste de postos sinalizados de Wilcoxon
para comparações par a par, com a correção de Holm (1979) quando há várias
comparações com a mesma configuração de referência.
"""
from __future__ import annotations

import csv
import json
import os
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats as sps

BASE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(BASE, "results")
FIGS = os.path.join(BASE, "figs")
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
FAM_COLORS = {"G1": "#2a78d6", "G2": "#eb6834", "G3": "#1baf7a", "G4": "#9a5cd0", "G5": "#c8a21a"}
ALGS_LIT = ["IG", "RLS", "ILP", "ACO-LS", "ACO-PP-LS", "ACO-LS-S"]


def _style(ax):
    ax.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)


def _read(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def holm(pvals: dict) -> dict:
    """Correção de Holm (1979) para comparações múltiplas: p ajustados."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m, run, out = len(items), 0.0, {}
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


def wilcoxon(a, b) -> dict:
    """Teste de Wilcoxon pareado (bilateral) entre as amostras a e b (mesmas
    instâncias). Pares empatados são descartados (zero_method='wilcox')."""
    d = [x - y for x, y in zip(a, b)]
    wins = sum(1 for x in d if x < 0)            # a menor (melhor) que b
    losses = sum(1 for x in d if x > 0)
    ties = len(d) - wins - losses
    p = 1.0
    if wins + losses > 0:
        p = float(sps.wilcoxon(a, b, zero_method="wilcox").pvalue)
    return {"p": p, "wins": wins, "losses": losses, "ties": ties}


def ranks_matrix(mat: np.ndarray) -> np.ndarray:
    """Postos por linha (instância), com postos médios em empates; menor = melhor."""
    return np.vstack([sps.rankdata(row) for row in mat])


# --------------------------------------------------------------------------
# Estudo de parâmetros
# --------------------------------------------------------------------------
def tuning(meta: dict) -> dict | None:
    rows = _read(os.path.join(RES, "tuning.csv"))
    cpath = os.path.join(RES, "tuning_choice.json")
    if not rows or not os.path.exists(cpath):
        return None
    choice = json.load(open(cpath))
    out = {"train": choice["train"], "n_train": len(choice["train"]),
           "seeds": sorted({int(r["seed"]) for r in rows}),
           "budget": float(rows[0]["budget_factor"]), "stages": {}}
    # tempo total de processamento, contando uma vez cada execução distinta (as
    # configurações de referência B-k4 e C-base reaproveitam execuções anteriores)
    keys = ("destroy", "k", "rebuild", "alpha", "accept", "T", "budget_factor", "inst", "seed")
    uniq = {tuple(r[k] for k in keys): float(r["t_ig"]) + float(r["t_init"]) for r in rows}
    out["cpu_hours"] = sum(uniq.values()) / 3600
    for stage in "ABC":
        srows = [r for r in rows if r["tag"].startswith(stage + "-")]
        if not srows or stage not in choice:
            continue
        by = {}
        cfg = {}
        for r in srows:
            by.setdefault(r["tag"], {}).setdefault(r["inst"], []).append(r)
            cfg[r["tag"]] = {k: r[k] for k in ("destroy", "k", "rebuild", "alpha", "accept", "T")}
        tags = sorted(by)
        insts = sorted(set.intersection(*(set(by[t]) for t in tags)))
        mean = np.array([[st.mean(int(x["size"]) for x in by[t][i]) for t in tags] for i in insts])
        best = np.array([meta[i]["best"] for i in insts], dtype=float)
        gap = 100 * (mean - best[:, None]) / best[:, None]
        rk = ranks_matrix(mean).mean(axis=0)
        fr = sps.friedmanchisquare(*mean.T)
        win = choice[stage]["tag"]
        wi = tags.index(win)
        tests = {t: wilcoxon(mean[:, wi], mean[:, j]) for j, t in enumerate(tags) if t != win}
        adj = holm({t: v["p"] for t, v in tests.items()})
        bl = np.array([int(by[tags[0]][i][0]["init_bl"]) for i in insts], dtype=float)
        confs = []
        for j, t in enumerate(tags):
            runs = [x for i in insts for x in by[t][i]]
            c = {"tag": t, "cfg": cfg[t], "rank": float(rk[j]), "gap": float(gap[:, j].mean()),
                 "red_bl": float((100 * (bl - mean[:, j]) / bl).mean()),
                 "n_best": int(sum(mean[:, j] == mean.min(axis=1))),
                 "t_mean": st.mean(float(x["t_ig"]) for x in runs),
                 "t_total": sum(float(x["t_ig"]) for x in runs),
                 "changed_frac": st.mean(int(x["changed"]) / max(1, int(x["iterations"]))
                                         for x in runs),
                 "winner": t == win}
            if t != win:
                c.update(p=tests[t]["p"], p_holm=adj[t], w=tests[t]["wins"],
                         l=tests[t]["losses"], e=tests[t]["ties"])
            confs.append(c)
        # Tempos das etapas B e C medidos de novo nas condições da etapa A (run_extras.py
        # retime): a etapa B original rodou com o processador limitado aos núcleos de
        # eficiência, e B-k4 / C-base reaproveitaram tempos de outras etapas. As mesmas
        # sementes reproduzem as mesmas soluções, o que é conferido aqui.
        rt = _read(os.path.join(RES, "extras_retime.csv")) if stage in "BC" else []
        if rt:
            rby = {}
            for x in rt:
                rby.setdefault(x["tag"], {})[(x["inst"], x["seed"])] = x
            for c in confs:
                src = rby.get("B-k8" if c["tag"] == "C-base" else c["tag"], {})
                runs = [x for i in insts for x in by[c["tag"]][i]]
                if runs and all((x["inst"], x["seed"]) in src for x in runs):
                    assert all(src[(x["inst"], x["seed"])]["size"] == x["size"] for x in runs),                         f"retime não reproduziu {c['tag']}"
                    c["t_orig"] = c["t_mean"]
                    c["t_mean"] = st.mean(float(src[(x["inst"], x["seed"])]["t_ig"]) for x in runs)
                    c["retimed"] = True
        confs.sort(key=lambda c: c["rank"])
        out["stages"][stage] = {"configs": confs, "winner": win, "n_inst": len(insts),
                                "friedman": {"chi2": float(fr.statistic), "p": float(fr.pvalue),
                                             "k": len(tags), "N": len(insts)}}
        if stage == "A":       # efeitos principais do fatorial (sem a referência A-Casado)
            fac = [c for c in confs if c["tag"] != "A-Casado"]
            levels = {
                "destroy": {"random": "R", "local": "L"},
                "rebuild": {"hc3": "hc3", "hc3r": "hc3r", "hc2": "hc2"},
                "accept": {"better": "b", "equal": "e"},
            }
            eff = {}
            for f, lv in levels.items():
                eff[f] = {}
                for name in lv:
                    def has(c, f=f, name=name):
                        if f == "rebuild":
                            r = c["cfg"]["rebuild"] + ("r" if float(c["cfg"]["alpha"]) > 0 else "")
                            return r == name
                        return c["cfg"][f] == name
                    sel = [c for c in fac if has(c)]
                    if not sel:
                        continue
                    eff[f][name] = {"rank": st.mean(c["rank"] for c in sel),
                                    "gap": st.mean(c["gap"] for c in sel)}
            out["stages"][stage]["effects"] = eff
    out["choice"] = {s: choice[s]["tag"] for s in "ABC" if s in choice}
    return out


# --------------------------------------------------------------------------
# Experimento final nas instâncias do PACE
# --------------------------------------------------------------------------
def _summ(recs: list[dict]) -> dict:
    if not recs:
        return {}
    return {
        "count": len(recs),
        "gap_bl": st.mean(r["gap_bl"] for r in recs),
        "gap_mean": st.mean(r["gap_mean"] for r in recs),
        "gap_best": st.mean(r["gap_best"] for r in recs),
        "gap_max": max(r["gap_mean"] for r in recs),
        "n_opt_bl": sum(1 for r in recs if r["bl"] == r["best"]),
        "n_opt_best": sum(1 for r in recs if r["min"] == r["best"]),
        "n_opt_all": sum(1 for r in recs if r["max"] == r["best"]),
        "n_improved": sum(1 for r in recs if r["min"] < r["bl"]),
        "n_improved_all": sum(1 for r in recs if r["max"] < r["bl"]),
        "red_mean": st.mean(r["red"] for r in recs),
        "closed": (sum(r["bl"] - r["mean"] for r in recs)
                   / max(1e-9, sum(r["bl"] - r["best"] for r in recs)) * 100),
        "sd_mean": st.mean(r["sd"] for r in recs),
        "t_mean": st.mean(r["t_mean"] for r in recs),
        "t_max": max(r["t_mean"] for r in recs),
        "t_total_mean": st.mean(r["t_mean"] + r["t_init"] for r in recs),
    }


def final_ig(meta: dict, train: list[str]) -> dict | None:
    rows = _read(os.path.join(RES, "resultados_ig.csv"))
    if not rows:
        return None
    by = {}
    for r in rows:
        by.setdefault(r["inst"], []).append(r)
    recs = []
    for inst in sorted(by):
        rr = by[inst]
        sizes = [int(x["size"]) for x in rr]
        m = meta[inst]
        best = m["best"]
        bl = int(rr[0]["init_bl"])
        mean = st.mean(sizes)
        recs.append({
            "inst": inst, "family": m["family"], "train": inst in train, "n": m["n"], "m": m["m"],
            "best": best, "ref": m["ref"], "status": m["status"], "er": int(rr[0]["init_er"]), "bl": bl,
            "mean": mean, "min": min(sizes), "max": max(sizes),
            "sd": st.pstdev(sizes), "runs": len(sizes),
            "gap_bl": 100 * (bl - best) / best, "gap_mean": 100 * (mean - best) / best,
            "gap_best": 100 * (min(sizes) - best) / best, "red": 100 * (bl - mean) / bl,
            "t_mean": st.mean(float(x["t_ig"]) for x in rr),
            "t_init": float(rr[0]["t_init"]),
            "iters": st.mean(int(x["iterations"]) for x in rr),
            "accepted": st.mean(int(x["accepted"]) / max(1, int(x["iterations"])) for x in rr),
            "changed": st.mean(int(x["changed"]) / max(1, int(x["iterations"])) for x in rr),
        })
    test = [r for r in recs if not r["train"]]
    out = {"rows": recs, "all": _summ(recs), "train": _summ([r for r in recs if r["train"]]),
           "test": _summ(test), "families": {}}
    for f in ("G1", "G2", "G3", "G4", "G5"):
        out["families"][f] = {"all": _summ([r for r in recs if r["family"] == f]),
                              "test": _summ([r for r in test if r["family"] == f])}
    out["wilcoxon_bl"] = {"all": wilcoxon([r["mean"] for r in recs], [r["bl"] for r in recs]),
                          "test": wilcoxon([r["mean"] for r in test], [r["bl"] for r in test])}
    out["ub"] = [{k: r[k] for k in ("inst", "best", "ref", "bl", "mean", "min", "max", "family")}
                 for r in recs if r["status"] != "opt"]
    # instâncias em que o IG achou solução menor que a referência externa (e virou o Best)
    out["new_best"] = [r["inst"] for r in recs if r["min"] < r["ref"]]
    out["seeds"] = sorted({int(r["seed"]) for r in rows})
    out["budget"] = float(rows[0]["budget_factor"])
    return out


def convergence(ig: dict) -> dict | None:
    """|D*| ao longo da execução, em função dos vértices destruídos / |D0| (unidades de B)."""
    path = os.path.join(RES, "traces_ig.jsonl")
    if not os.path.exists(path) or ig is None:
        return None
    info = {r["inst"]: r for r in ig["rows"]}
    B = ig["budget"]
    grid = np.linspace(0, B, int(B * 2) + 1)
    curves = {}
    last_frac = []
    for line in open(path):
        tr = json.loads(line)
        r = info.get(tr["inst"])
        if r is None or tr["tag"] != "IG":
            continue
        pts = tr["trace"]
        d0 = pts[0][3]
        spent = np.array([p[1] for p in pts], dtype=float) / d0
        size = np.array([p[3] for p in pts], dtype=float)
        idx = np.searchsorted(spent, grid, side="right") - 1
        gap = 100 * (size[idx] - r["best"]) / r["best"]
        curves.setdefault(tr["inst"], []).append(gap)
        last_frac.append(spent[-1] / B if len(pts) > 1 else 0.0)
    if not curves:
        return None
    per_inst = {i: np.mean(c, axis=0) for i, c in curves.items()}
    out = {"grid": grid.tolist(), "all": np.mean(list(per_inst.values()), axis=0).tolist(),
           "families": {}, "last_improvement_median": float(np.median(last_frac)),
           "last_improvement_q90": float(np.quantile(last_frac, 0.9)),
           "n_runs": len(last_frac)}
    for f in ("G1", "G2", "G3", "G4", "G5"):
        c = [v for i, v in per_inst.items() if info[i]["family"] == f]
        if c:
            out["families"][f] = np.mean(c, axis=0).tolist()
    half = int(np.searchsorted(grid, B / 2))
    a = np.array(out["all"])
    out["gap_half"] = float(a[half])
    out["gap_end"] = float(a[-1])
    out["gap_start"] = float(a[0])
    # fração da melhora total já obtida com metade do orçamento
    out["frac_half"] = float((a[0] - a[half]) / max(1e-12, a[0] - a[-1]))
    return out


def fig_profile_ig(ig: dict) -> None:
    recs = ig["rows"]
    series = [("HC3 + ER + BL (solução inicial)", [r["gap_bl"] for r in recs], MUTED, "--"),
              ("IG — média das execuções", [r["gap_mean"] for r in recs], "#2a78d6", "-"),
              ("IG — melhor execução", [r["gap_best"] for r in recs], "#1baf7a", "-")]
    xmax = max(max(v) for _, v, _, _ in series) * 1.05 or 1.0
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
    for label, vals, col, ls in series:
        xs, ys = [0.0], [sum(1 for v in vals if v <= 1e-12) / len(vals)]
        for i, v in enumerate(sorted(vals)):
            xs += [v, v]
            ys += [ys[-1], (i + 1) / len(vals)]
        xs.append(xmax)
        ys.append(1.0)
        ax.plot(xs, ys, color=col, lw=1.4 if ls == "--" else 2, ls=ls, label=label)
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("gap (%) em relação ao Best", color=INK, fontsize=9)
    ax.set_ylabel("fração de instâncias com gap ≤ x", color=INK, fontsize=9)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    _style(ax)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "perfil_ig.png"), facecolor="white")
    plt.close(fig)


def fig_convergence(conv: dict, tuning_budget: float | None) -> None:
    g = np.array(conv["grid"])
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
    for f, vals in conv["families"].items():
        ax.plot(g, vals, color=FAM_COLORS[f], lw=1.6, label=f)
    ax.plot(g, conv["all"], color=INK, lw=2.2, label="todas")
    if tuning_budget:
        ax.axvline(tuning_budget, color=MUTED, lw=0.9, ls=":")
        ax.text(tuning_budget, ax.get_ylim()[1] * 0.97, " orçamento do ajuste", color=MUTED,
                fontsize=7.5, va="top")
    ax.set_xlim(0, g[-1])
    ax.set_ylim(bottom=0)
    ax.set_xlabel("vértices destruídos / |D₀|", color=INK, fontsize=9)
    ax.set_ylabel("gap médio de D* (%)", color=INK, fontsize=9)
    _style(ax)
    ax.legend(frameon=False, fontsize=8, loc="upper right", ncol=2)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "convergencia_ig.png"), facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# Comparação com Casado et al. (2023)
# --------------------------------------------------------------------------
def literature() -> dict | None:
    lit = _read(os.path.join(RES, "literatura_casado.csv"))
    if not lit:
        return None
    for r in lit:
        r["best"] = int(float(r["best"]))
        for a in ALGS_LIT:
            r[a + "_of"] = float(r[a + "_of"])
            r[a + "_time"] = float(r[a + "_time"])
    published = {}
    for c in ("literatura", "novas"):
        R = [r for r in lit if r["conjunto"] == c]
        published[c] = {a: {"of": st.mean(r[a + "_of"] for r in R),
                            "dev": st.mean(100 * (r[a + "_of"] - r["best"]) / r["best"] for r in R),
                            "time": st.mean(r[a + "_time"] for r in R),
                            "nbest": sum(1 for r in R if r[a + "_of"] <= r["best"])}
                        for a in ALGS_LIT}
        published[c]["count"] = len(R)
    out = {"published": published}
    ours = _read(os.path.join(RES, "resultados_ig_casado.csv"))
    if not ours:
        return out
    by = {}
    for r in ours:
        by.setdefault(r["inst"], []).append(r)
    comp = {}
    rows_out = []
    for c in ("literatura", "novas"):
        R = [r for r in lit if r["conjunto"] == c and r["inst"] in by]
        if not R:
            continue
        recs = []
        for r in R:
            rr = by[r["inst"]]
            sizes = [int(x["size"]) for x in rr]
            best2 = min(r["best"], min(sizes))       # melhor valor conhecido, incluindo o nosso
            rec = {"inst": r["inst"], "conjunto": c, "n": int(rr[0]["n"]), "m": int(rr[0]["m"]),
                   "best_pub": r["best"], "best": best2, "ours_mean": st.mean(sizes),
                   "ours_min": min(sizes), "ours_max": max(sizes),
                   "ours_time": st.mean(float(x["t_ig"]) + float(x["t_init"]) for x in rr),
                   "bl": int(rr[0]["init_bl"])}
            for a in ALGS_LIT:
                rec[a] = r[a + "_of"]
                rec[a + "_time"] = r[a + "_time"]
            recs.append(rec)
        rows_out += recs

        def agg(key, tkey=None):
            return {"of": st.mean(x[key] for x in recs),
                    "dev": st.mean(100 * (x[key] - x["best"]) / x["best"] for x in recs),
                    "nbest": sum(1 for x in recs if x[key] <= x["best"]),
                    "time": st.mean(x[tkey] for x in recs) if tkey else None}
        comp[c] = {"count": len(recs), "ours": agg("ours_mean", "ours_time"),
                   "ours_best": agg("ours_min"), "bl": agg("bl"),
                   "algs": {a: agg(a, a + "_time") for a in ALGS_LIT},
                   "vs_IG": wilcoxon([x["ours_mean"] for x in recs], [x["IG"] for x in recs]),
                   "n_new_best": sum(1 for x in recs if x["ours_min"] < x["best_pub"]),
                   "n_le_pub": sum(1 for x in recs if x["ours_min"] <= x["best_pub"])}
        # grupos das instâncias novas por número de vértices
        if c == "novas":
            comp[c]["by_n"] = {}
            for n in sorted({x["n"] for x in recs}):
                sub = [x for x in recs if x["n"] == n]
                comp[c]["by_n"][n] = {
                    "count": len(sub),
                    "ours": st.mean(100 * (x["ours_mean"] - x["best"]) / x["best"] for x in sub),
                    "IG": st.mean(100 * (x["IG"] - x["best"]) / x["best"] for x in sub),
                    "RLS": st.mean(100 * (x["RLS"] - x["best"]) / x["best"] for x in sub),
                    "ILP": st.mean(100 * (x["ILP"] - x["best"]) / x["best"] for x in sub),
                    "ours_time": st.mean(x["ours_time"] for x in sub),
                    "IG_time": st.mean(x["IG_time"] for x in sub)}
    out["ours"] = comp
    out["rows"] = rows_out
    return out


# --------------------------------------------------------------------------
def extras(meta: dict) -> dict:
    """Experimentos complementares de run_extras.py (cada parte só se o CSV existir)."""
    out = {}

    def per_inst(rows):
        by = {}
        for r in rows:
            by.setdefault(r["inst"], []).append(r)
        return {i: (st.mean(int(x["size"]) for x in rr), st.mean(float(x["t_ig"]) for x in rr))
                for i, rr in by.items()}

    def gap(size, inst):
        return 100 * (size - meta[inst]["best"]) / meta[inst]["best"]

    # 1. configuração de Casado et al. (2023) com orçamento igualado em tempo
    xc = _read(os.path.join(RES, "extras_casado.csv"))
    cpath = os.path.join(RES, "tuning_choice.json")
    if xc and os.path.exists(cpath):
        tun = _read(os.path.join(RES, "tuning.csv"))
        win = json.load(open(cpath))["A"]["tag"]
        X = per_inst(xc)
        W = per_inst([r for r in tun if r["tag"] == win])
        O = per_inst([r for r in tun if r["tag"] == "A-Casado"])
        insts = sorted(set(X) & set(W) & set(O))
        out["casado_t"] = {
            "count": len(insts), "factor": float(xc[0]["budget_factor"]), "win": win,
            "t": st.mean(X[i][1] for i in insts), "t_win": st.mean(W[i][1] for i in insts),
            "t_orig": st.mean(O[i][1] for i in insts),
            "gap": st.mean(gap(X[i][0], i) for i in insts),
            "gap_win": st.mean(gap(W[i][0], i) for i in insts),
            "gap_orig": st.mean(gap(O[i][0], i) for i in insts),
            "w": wilcoxon([W[i][0] for i in insts], [X[i][0] for i in insts]),   # wins: vencedora melhor
        }
    # 2. ablação da função guia
    nh = _read(os.path.join(RES, "extras_noh.csv"))
    if nh:
        res = {}
        for k in "123":
            bl = [int(r["BL" + k]) for r in nh]
            no = [int(r["NOH" + k]) for r in nh]
            res[k] = {"gap_bl": st.mean(gap(int(r["BL" + k]), r["inst"]) for r in nh),
                      "gap_noh": st.mean(gap(int(r["NOH" + k]), r["inst"]) for r in nh),
                      "t_bl": sum(float(r["tBL" + k]) for r in nh),
                      "t_noh": sum(float(r["tNOH" + k]) for r in nh),
                      "w": wilcoxon(bl, no)}                                  # wins: com h melhor
        adj = holm({k: v["w"]["p"] for k, v in res.items()})
        for k in res:
            res[k]["w"]["p_holm"] = adj[k]
        res["count"] = len(nh)
        out["noh"] = res
    # 3. busca local completa sobre a solução final do IG
    fb = _read(os.path.join(RES, "extras_fullbl.csv"))
    if fb:
        fin = {(r["inst"], int(r["seed"])): int(r["size"])
               for r in _read(os.path.join(RES, "resultados_ig.csv"))}
        red = [int(r["ig"]) - int(r["ig_fullbl"]) for r in fb]
        match = [fin[(r["inst"], int(r["seed"]))] == int(r["ig"]) for r in fb
                 if (r["inst"], int(r["seed"])) in fin]
        out["fullbl"] = {"count": len(fb), "n_improved": sum(1 for x in red if x > 0),
                         "red_total": sum(red), "red_max": max(red),
                         "red_pct_mean": st.mean(100 * x / int(r["ig"]) for x, r in zip(red, fb)),
                         "t_mean": st.mean(float(r["t_fullbl"]) for r in fb),
                         "n_checked": len(match), "n_match": sum(match),
                         "insts": len({r["inst"] for r in fb})}
    # 4. etapa C com α = 1,0
    xa = _read(os.path.join(RES, "extras_alpha1.csv"))
    if xa and os.path.exists(cpath):
        tun = _read(os.path.join(RES, "tuning.csv"))
        ch = json.load(open(cpath))
        win = ch["C"]["tag"] if "C" in ch else ch["B"]["tag"]
        X = per_inst(xa)
        W = per_inst([r for r in tun if r["tag"] == win])
        insts = sorted(set(X) & set(W))
        out["alpha1"] = {"count": len(insts), "win": win,
                         "gap": st.mean(gap(X[i][0], i) for i in insts),
                         "gap_win": st.mean(gap(W[i][0], i) for i in insts),
                         "t": st.mean(X[i][1] for i in insts), "t_win": st.mean(W[i][1] for i in insts),
                         "w": wilcoxon([W[i][0] for i in insts], [X[i][0] for i in insts])}  # wins: vencedora melhor
    # 5. número mínimo de iterações nos grafos densos de Casado et al. (2023)
    xm = _read(os.path.join(RES, "extras_miniter.csv"))
    lit = _read(os.path.join(RES, "literatura_casado.csv"))
    base = _read(os.path.join(RES, "resultados_ig_casado.csv"))
    if xm and lit and base:
        pub = {r["inst"]: r for r in lit if r["conjunto"] == "novas"}
        runs = {}
        for r in base:
            if r["inst"] in pub:
                runs.setdefault(("0", r["inst"]), []).append(r)
        for r in xm:
            runs.setdefault((r["tag"].replace("X-min", ""), r["inst"]), []).append(r)
        variants = sorted({v for v, _ in runs}, key=int)
        insts = sorted(i for i in pub if all((v, i) in runs for v in variants))
        best = {i: min([int(float(pub[i]["best"]))] + [int(x["size"]) for v in variants for x in runs[(v, i)]])
                for i in insts}
        casIG = {i: float(pub[i]["IG_of"]) for i in insts}
        dev = lambda val, i: 100 * (val - best[i]) / best[i]
        res = {"count": len(insts), "variants": variants,
               "IG": {"dev": st.mean(dev(casIG[i], i) for i in insts),
                      "nbest": sum(1 for i in insts if casIG[i] <= best[i]),
                      "time": st.mean(float(pub[i]["IG_time"]) for i in insts)}}
        ns = sorted({int(runs[("0", i)][0]["n"]) for i in insts})
        for v in variants:
            mean = {i: st.mean(int(x["size"]) for x in runs[(v, i)]) for i in insts}
            mn = {i: min(int(x["size"]) for x in runs[(v, i)]) for i in insts}
            nof = {i: int(runs[(v, i)][0]["n"]) for i in insts}
            res[v] = {"dev": st.mean(dev(mean[i], i) for i in insts),
                      "dev_best": st.mean(dev(mn[i], i) for i in insts),
                      "nbest": sum(1 for i in insts if mean[i] <= best[i]),
                      "time": st.mean(float(x["t_ig"]) + float(x["t_init"]) for i in insts for x in runs[(v, i)]),
                      "it": st.mean(int(x["iterations"]) for i in insts for x in runs[(v, i)]),
                      "it_min": min(int(x["iterations"]) for i in insts for x in runs[(v, i)]),
                      "it_max": max(int(x["iterations"]) for i in insts for x in runs[(v, i)]),
                      "n_new_best": sum(1 for i in insts if mn[i] < int(float(pub[i]["best"]))),
                      "vs_IG": wilcoxon([mean[i] for i in insts], [casIG[i] for i in insts]),
                      "by_n": {n: st.mean(dev(mean[i], i) for i in insts if nof[i] == n) for n in ns},
                      # por tamanho: melhoras de D* por execução, fração de iterações que alteram D,
                      # tamanho médio de D0 e vitórias/derrotas (médias) contra o IG publicado
                      "by_n_impr": {n: st.mean(float(x["improved"]) for i in insts if nof[i] == n for x in runs[(v, i)]) for n in ns},
                      "by_n_chg": {n: sum(float(x["changed"]) for i in insts if nof[i] == n for x in runs[(v, i)])
                                   / sum(float(x["iterations"]) for i in insts if nof[i] == n for x in runs[(v, i)]) for n in ns},
                      "by_n_d0": {n: st.mean(float(x["init_bl"]) for i in insts if nof[i] == n for x in runs[(v, i)]) for n in ns},
                      "by_n_wl": {n: [sum(1 for i in insts if nof[i] == n and mean[i] < casIG[i]),
                                      sum(1 for i in insts if nof[i] == n and mean[i] > casIG[i])] for n in ns}}
            if v != "0":
                m0 = {i: st.mean(int(x["size"]) for x in runs[("0", i)]) for i in insts}
                res[v]["vs_0"] = wilcoxon([mean[i] for i in insts], [m0[i] for i in insts])  # wins: com mínimo melhor
        res["IG"]["by_n"] = {n: st.mean(dev(casIG[i], i) for i in insts if int(runs[("0", i)][0]["n"]) == n)
                             for n in ns}
        out["miniter"] = res
    # 6. orçamentos maiores nas instâncias do PACE sem ótimo provado
    xb = _read(os.path.join(RES, "extras_bigb.csv"))
    if xb:
        fin = [r for r in _read(os.path.join(RES, "resultados_ig.csv")) if r["inst"] in {x["inst"] for x in xb}]
        groups = {"25": fin}
        for r in xb:
            groups.setdefault(r["tag"].replace("X-B", ""), []).append(r)
        insts = sorted({r["inst"] for r in xb})
        bud = sorted(groups, key=float)
        rows = []
        for i in insts:
            rec = {"inst": i, "best": meta[i]["best"], "ref": meta[i]["ref"], "family": meta[i]["family"]}
            for b in bud:
                s = [int(x["size"]) for x in groups[b] if x["inst"] == i]
                if s:
                    rec[b] = {"mean": st.mean(s), "min": min(s), "max": max(s),
                              "t": st.mean(float(x["t_ig"]) for x in groups[b] if x["inst"] == i)}
            rows.append(rec)
        summ = {}
        for b in bud:
            rr = [r for r in rows if b in r]
            # aqui a comparação é com o limite superior do CP-SAT (referência externa),
            # porque o Best já inclui as soluções do experimento final (B = 25)
            gref = lambda size, r: 100 * (size - r["ref"]) / r["ref"]
            summ[b] = {"count": len(rr), "gap": st.mean(gref(r[b]["mean"], r) for r in rr),
                       "gap_min": st.mean(gref(r[b]["min"], r) for r in rr),
                       "n_below": sum(1 for r in rr if r[b]["min"] < r["ref"]),
                       "red_total": sum(r["ref"] - r[b]["min"] for r in rr if r[b]["min"] < r["ref"]),
                       "t": st.mean(r[b]["t"] for r in rr)}
        out["bigb"] = {"budgets": bud, "rows": rows, "summary": summ}
    # 7. aceitação com temperatura combinada com α = 1,0 (treino)
    xr = _read(os.path.join(RES, "extras_rsa1.csv"))
    if xr and os.path.exists(cpath):
        tun = _read(os.path.join(RES, "tuning.csv"))
        win = json.load(open(cpath))["C"]["tag"]
        W = per_inst([r for r in tun if r["tag"] == win])
        cfgs = []
        for tag in sorted({r["tag"] for r in xr}, key=lambda t: float(t.split("rsT")[1])):
            X = per_inst([r for r in xr if r["tag"] == tag])
            insts = sorted(set(X) & set(W))
            cfgs.append({"tag": tag, "T": float(tag.split("rsT")[1]), "count": len(insts),
                         "gap": st.mean(gap(X[i][0], i) for i in insts),
                         "t": st.mean(X[i][1] for i in insts),
                         "w": wilcoxon([W[i][0] for i in insts], [X[i][0] for i in insts])})  # wins: vencedora melhor
        insts = sorted(W)
        out["rsa1"] = {"win": win, "win_gap": st.mean(gap(W[i][0], i) for i in insts), "configs": cfgs}
    # 8. grafos densos maiores: destruição aleatória e reconstrução da HC2 (mínimo de 400 iterações)
    xd = _read(os.path.join(RES, "extras_densediag.csv"))
    xm = _read(os.path.join(RES, "extras_miniter.csv"))
    lit = _read(os.path.join(RES, "literatura_casado.csv"))
    if xd and xm and lit:
        pub = {r["inst"]: r for r in lit if r["conjunto"] == "novas"}
        seeds = {r["seed"] for r in xd}
        insts = sorted({r["inst"] for r in xd})
        groups = {"base": [r for r in xm if r["tag"] == "X-min400" and r["seed"] in seeds and r["inst"] in insts]}
        for tag in sorted({r["tag"] for r in xd}):
            groups[tag] = [r for r in xd if r["tag"] == tag]
        allruns = xm + xd + _read(os.path.join(RES, "resultados_ig_casado.csv"))
        best = {i: min([int(float(pub[i]["best"]))] + [int(r["size"]) for r in allruns if r["inst"] == i]) for i in insts}
        res = {"count": len(insts), "seeds": sorted(seeds, key=int), "nmin": min(int(pub[i]["inst"].split("_")[2]) for i in insts)}
        means = {}
        for g, rs in groups.items():
            by = {}
            for r in rs:
                by.setdefault(r["inst"], []).append(r)
            mean = {i: st.mean(int(x["size"]) for x in by[i]) for i in insts}
            means[g] = mean
            res[g] = {"dev": st.mean(100 * (mean[i] - best[i]) / best[i] for i in insts),
                      "impr": st.mean(float(x["improved"]) for x in rs),
                      "chg": sum(float(x["changed"]) for x in rs) / sum(float(x["iterations"]) for x in rs),
                      "t": st.mean(float(x["t_ig"]) + float(x["t_init"]) for x in rs),
                      "vs_IG": wilcoxon([mean[i] for i in insts], [float(pub[i]["IG_of"]) for i in insts])}
        res["IG"] = {"dev": st.mean(100 * (float(pub[i]["IG_of"]) - best[i]) / best[i] for i in insts)}
        for g in groups:
            if g != "base":
                res[g]["vs_base"] = wilcoxon([means[g][i] for i in insts], [means["base"][i] for i in insts])  # wins: variante melhor
        out["densediag"] = res
    # 9. limite inferior da relaxação linear nas instâncias sem ótimo provado
    # 10. soluções intermediárias registradas no log do resolvedor exato nas instâncias
    #     não resolvidas (ele foi interrompido antes de gravá-las; não foram verificadas)
    import re
    logv = {}
    for i, m in meta.items():
        lg = os.path.join(os.path.dirname(RES), "ref", f"{i}.log")
        if m["status"] != "opt" and os.path.exists(lg):
            txt = open(lg, encoding="utf-8", errors="replace").read()
            v = [int(x) for x in re.findall(r"(?:initial solution of cost|Initial cost:|\): ) ?(\d+)", txt)]
            if v:
                logv[i] = min(v)
    if logv:
        out["shadoks_log"] = logv
    lp = _read(os.path.join(RES, "lp_bounds.csv"))
    if lp:
        out["lpb"] = {r["inst"]: int(r["lb"]) for r in lp}
    return out


def build(meta: dict) -> dict:
    data = {}
    tun = tuning(meta)
    train = []
    if tun:
        data["tuning"] = tun
        train = tun["train"]
    env = os.path.join(RES, "ambiente_ig.json")
    if os.path.exists(env):
        e = json.load(open(env, encoding="utf-8"))
        data["env_ig"] = e
        data["ig_config"] = e["config"]
        data["ig_budget"] = e["config"]["budget_factor"]
    elif tun:
        ch = json.load(open(os.path.join(RES, "tuning_choice.json")))
        last = next((s for s in "CBA" if s in ch), None)
        if last and last != "A":
            data["ig_config"] = ch[last]["cfg"]
            data["ig_budget"] = 25.0
    ig = final_ig(meta, train)
    if ig:
        data["ig"] = ig
        fig_profile_ig(ig)
        conv = convergence(ig)
        if conv:
            data["ig_conv"] = conv
            fig_convergence(conv, tun["budget"] if tun and tun["budget"] != ig["budget"] else None)
    ex = extras(meta)
    if ex:
        data["extras"] = ex
    lit = literature()
    if lit:
        data["lit_casado_summary"] = lit["published"]
        if "ours" in lit:
            data["lit_casado"] = {"ours": lit["ours"], "rows": lit["rows"]}
    return data


def report(data: dict) -> None:
    tun = data.get("tuning")
    if tun:
        for s, v in tun["stages"].items():
            fr = v["friedman"]
            print(f"Etapa {s}: Friedman chi2={fr['chi2']:.2f} p={fr['p']:.2g} (k={fr['k']}, N={fr['N']}); "
                  f"vencedor {v['winner']}")
            for c in v["configs"]:
                extra = (f" p={c['p']:.3g} holm={c['p_holm']:.3g} V/D/E={c['w']}/{c['l']}/{c['e']}"
                         if not c["winner"] else "  *")
                print(f"   {c['tag']:14} posto {c['rank']:5.2f} gap {c['gap']:.3f}% t {c['t_mean']:7.1f}s"
                      f" muda {c['changed_frac']:.2f}{extra}")
    ig = data.get("ig")
    if ig:
        for part in ("all", "train", "test"):
            s = ig[part]
            print(f"IG {part}: n={s['count']} gap BL {s['gap_bl']:.3f}% -> média {s['gap_mean']:.3f}% "
                  f"(melhor {s['gap_best']:.3f}%), ótimos BL {s['n_opt_bl']} -> {s['n_opt_best']} "
                  f"(todas {s['n_opt_all']}), melhorou {s['n_improved']}, fechou {s['closed']:.1f}% "
                  f"t médio {s['t_mean']:.1f}s")
        print("Wilcoxon IG x BL:", ig["wilcoxon_bl"])
        print("instâncias sem ótimo provado:", ig["ub"])
        print("novos melhores:", ig["new_best"])
    conv = data.get("ig_conv")
    if conv:
        print(f"convergência: gap {conv['gap_start']:.3f} -> {conv['gap_half']:.3f} (B/2) -> "
              f"{conv['gap_end']:.3f}; fração da melhora em B/2: {conv['frac_half']:.2f}; "
              f"última melhora (mediana) {conv['last_improvement_median']:.2f} do orçamento")
    lc = data.get("lit_casado")
    if lc:
        for c, v in lc["ours"].items():
            print(c, v["count"], "nosso IG", {k: round(x, 3) if x is not None else None
                                              for k, x in v["ours"].items()},
                  "| IG publicado", {k: round(x, 3) for k, x in v["algs"]["IG"].items()},
                  "| novos melhores", v["n_new_best"], "| Wilcoxon", v["vs_IG"])
