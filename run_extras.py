"""Experimentos complementares (Seções 6.3, 6.4.2 e 6.4.3).

  casado  Configuração de Casado et al. (2023) com orçamento igualado em TEMPO à
          vencedora da etapa A: o fator de orçamento é multiplicado pela razão
          entre os tempos médios das duas no ajuste (mesmas 20 instâncias de
          treino, sementes 1-3). Saída: results/extras_casado.csv
  noh     Ablação da função guia: busca local (2,1) sem os movimentos de platô
          (aceita apenas trocas que reduzem |D|), a partir de HCk + ER, k = 1..3,
          nas 100 instâncias do PACE. A busca guiada é executada de novo na mesma
          máquina, para que os tempos sejam comparáveis.
          Saída: results/extras_noh.csv
  fullbl  Perda da busca local restrita do IG: reexecuta o IG final (mesma
          configuração e orçamento do experimento final, semente 101) nas 20
          instâncias de treino e aplica à melhor solução a busca local completa da
          Seção 4. O tamanho antes da busca deve coincidir com o do experimento
          final (reprodutibilidade). Saída: results/extras_fullbl.csv
  alpha1  Etapa C com α = 1,0 (a vencedora, α = 0,75, ficou no extremo da grade):
          mesma configuração da vencedora, mesmas instâncias de treino e sementes
          1-3. Saída: results/extras_alpha1.csv
  miniter Critério de parada com número mínimo de iterações nos 96 grafos
          aleatórios densos de Casado et al. (2023): configuração final, mesmas 10
          sementes, mínimo de 200 e 400 iterações. Nas instâncias do PACE o IG já faz
          pelo menos 422 iterações, de modo que esses mínimos não as alteram.
          Saída: results/extras_miniter.csv
  bigb    Orçamentos maiores (B = 100 e 400) nas 7 instâncias do PACE sem ótimo provado,
          mesmas 10 sementes do experimento final. Saída: results/extras_bigb.csv
  retime  Nova medição dos tempos das etapas B e C do ajuste, nas mesmas condições da
          etapa A (8 processos, sem a limitação aos núcleos de eficiência que afetou a
          etapa B). Mesmas configurações, instâncias e sementes: os tamanhos devem
          coincidir com os de results/tuning.csv. Saída: results/extras_retime.csv

Uso:
    python run_extras.py casado|noh|fullbl|alpha1|miniter|bigb|retime [--workers 8]
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import os
import statistics as st
import time

from mds.graph import read_gr, read_gr_fast
from mds.heuristics import HEURISTICS, is_dominating, remove_redundancy
from mds.instances import INST_DIR, RESULTS, load_meta, training_set
from mds.localsearch import Solution, local_search
from mds.metaheuristic import initial_solution, run_ig
from mds.runner import FAST_READ_BYTES, run_tasks

TUNING = os.path.join(RESULTS, "tuning.csv")
CHOICE = os.path.join(RESULTS, "tuning_choice.json")


def read_graph(name: str):
    path = os.path.join(INST_DIR, name + ".gr")
    reader = read_gr_fast if os.path.getsize(path) > FAST_READ_BYTES else read_gr
    return reader(path, name)


# --------------------------------------------------------------------------
# casado: orçamento igualado em tempo
# --------------------------------------------------------------------------
def casado(workers: int) -> None:
    import run_tuning as RT
    choice = json.load(open(CHOICE))
    win_tag = choice["A"]["tag"]
    rows = list(csv.DictReader(open(TUNING)))
    t = lambda tag: st.mean(float(r["t_ig"]) for r in rows if r["tag"] == tag)
    ratio = t(win_tag) / t("A-Casado")
    factor = round(RT.BUDGET * ratio, 1)
    cfg = dict(RT.CASADO, budget_factor=factor)
    print(f"tempo médio {win_tag}: {t(win_tag):.1f}s; A-Casado: {t('A-Casado'):.1f}s; "
          f"razão {ratio:.2f} -> fator de orçamento {factor}")
    train = training_set(load_meta())
    tasks = [(os.path.join(INST_DIR, i + ".gr"), i, "X-Casado-T", cfg, RT.SEEDS) for i in train]
    run_tasks(tasks, os.path.join(RESULTS, "extras_casado.csv"), workers)


# --------------------------------------------------------------------------
# noh: busca local sem a função guia
# --------------------------------------------------------------------------
def local_search_noh(g, D0) -> dict:
    """Mesma busca local de mds/localsearch.py, mas sem movimentos de platô: uma
    troca (1,1) só é mantida se a ER que a segue reduzir |D|."""
    t0 = time.perf_counter()
    sol = Solution(g, D0)
    sol.pop_redundant()
    adj, in_d, cover, crit = sol.adj, sol.in_d, sol.cover, sol.crit
    passes = swaps = 0

    def try_swap(u: int) -> bool:
        nonlocal swaps
        U = [x for x in (u, *adj[u]) if cover[x] == 1]
        xs = min(U, key=lambda x: len(adj[x]))
        size0 = sol.size
        for w in (xs, *adj[xs]):
            if in_d[w] or w == u:
                continue
            if any(not sol._adjacent(w, x) for x in U):
                continue
            sol.remove(u)
            sol.add(w)
            sol.pop_redundant()
            if sol.size < size0:
                swaps += 1
                return True
            sol.remove(w)
            sol.add(u)
        return False

    improved = True
    while improved:
        improved = False
        passes += 1
        for u in sol.vertices():
            if not in_d[u]:
                continue
            if crit[u] == 0:
                sol.remove(u)
                improved = True
            elif try_swap(u):
                improved = True
    return {"solution": sol.vertices(), "size": sol.size, "time": time.perf_counter() - t0,
            "passes": passes, "swaps": swaps}


def _noh_work(name: str) -> dict:
    g = read_graph(name)
    row = {"inst": name, "n": g.n, "m": g.m}
    for h, fn in HEURISTICS.items():
        k = h[-1]
        start = remove_redundancy(g, fn(g))
        a = local_search(g, start, time_limit=float("inf"))
        b = local_search_noh(g, start)
        assert is_dominating(g, b["solution"]) and len(b["solution"]) == b["size"]
        row.update({f"ini{k}": len(start), f"BL{k}": a["size"], f"tBL{k}": round(a["time"], 4),
                    f"plateau{k}": a["moves_plateau"], f"swapBL{k}": a["moves_swap"],
                    f"NOH{k}": b["size"], f"tNOH{k}": round(b["time"], 4),
                    f"swapNOH{k}": b["swaps"], f"passesNOH{k}": b["passes"]})
    return row


def noh(workers: int) -> None:
    out = os.path.join(RESULTS, "extras_noh.csv")
    names = sorted(load_meta())
    names.sort(key=lambda n: -os.path.getsize(os.path.join(INST_DIR, n + ".gr")))
    rows = []
    with mp.get_context("spawn").Pool(workers) as pool:
        for i, r in enumerate(pool.imap_unordered(_noh_work, names, chunksize=1), 1):
            rows.append(r)
            print(f"[{i}/{len(names)}] {r['inst']} " + " ".join(
                f"HC{k}: {r['ini' + k]}→BL {r['BL' + k]} / sem h {r['NOH' + k]}" for k in "123"),
                flush=True)
    rows.sort(key=lambda r: r["inst"])
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


# --------------------------------------------------------------------------
# fullbl: busca local completa sobre a solução final do IG
# --------------------------------------------------------------------------
def _fullbl_work(task) -> dict:
    name, seed, cfg = task
    g = read_graph(name)
    init = initial_solution(g)
    res = run_ig(g, seed=seed, init=init, **cfg)
    ls = local_search(g, res["solution"], time_limit=float("inf"))
    assert is_dominating(g, ls["solution"])
    return {"inst": name, "seed": seed, "init_bl": init["size"], "ig": res["size"],
            "ig_fullbl": ls["size"], "swaps": ls["moves_swap"], "plateau": ls["moves_plateau"],
            "t_ig": round(res["time"], 3), "t_fullbl": round(ls["time"], 4)}


def fullbl(workers: int, seeds=(101,)) -> None:
    import run_metaheuristic as RM
    cfg = RM.final_config(25.0)
    out = os.path.join(RESULTS, "extras_fullbl.csv")
    train = training_set(load_meta())
    tasks = [(i, s, cfg) for i in train for s in seeds]
    tasks.sort(key=lambda t: -os.path.getsize(os.path.join(INST_DIR, t[0] + ".gr")))
    rows = []
    with mp.get_context("spawn").Pool(workers) as pool:
        for i, r in enumerate(pool.imap_unordered(_fullbl_work, tasks, chunksize=1), 1):
            rows.append(r)
            print(f"[{i}/{len(tasks)}] {r['inst']} s{r['seed']} IG={r['ig']} "
                  f"BL completa={r['ig_fullbl']} ({r['t_fullbl']:.2f}s)", flush=True)
    rows.sort(key=lambda r: (r["inst"], r["seed"]))
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


# --------------------------------------------------------------------------
# alpha1, miniter, bigb
# --------------------------------------------------------------------------
def alpha1(workers: int) -> None:
    import run_tuning as RT
    choice = json.load(open(CHOICE))
    cfg = dict(choice["C"]["cfg"], alpha=1.0, budget_factor=RT.BUDGET)
    train = training_set(load_meta())
    tasks = [(os.path.join(INST_DIR, i + ".gr"), i, "X-a1.0", cfg, RT.SEEDS) for i in train]
    print(f"alpha1 {cfg}: {len(tasks)} instâncias × {len(RT.SEEDS)} sementes")
    run_tasks(tasks, os.path.join(RESULTS, "extras_alpha1.csv"), workers)


def miniter(workers: int, mins=(200, 400)) -> None:
    import run_literature as RL
    import run_metaheuristic as RM
    with open(RL.LIT, newline="") as fh:
        names = [r["inst"] for r in csv.DictReader(fh) if r["inst"].startswith("rnd_graph")]
    tasks = []
    for m in mins:
        cfg = dict(RM.final_config(25.0), min_iters=m)
        tasks += [(os.path.join(RL.INST, x + ".gr"), x, f"X-min{m}", cfg, RM.SEEDS) for x in names]
    print(f"miniter: {len(names)} grafos densos × {len(RM.SEEDS)} sementes × mínimos {mins}")
    run_tasks(tasks, os.path.join(RESULTS, "extras_miniter.csv"), workers)


def bigb(workers: int, budgets=(100.0, 400.0)) -> None:
    import run_metaheuristic as RM
    meta = load_meta()
    names = sorted(i for i, r in meta.items() if r.get("status") != "opt")
    tasks = [(os.path.join(INST_DIR, i + ".gr"), i, f"X-B{b:g}", RM.final_config(b), RM.SEEDS)
             for b in budgets for i in names]
    print(f"bigb B = {budgets}: {names}")
    run_tasks(tasks, os.path.join(RESULTS, "extras_bigb.csv"), workers)


def rsa1(workers: int, temps=(0.25, 0.5, 1.0)) -> None:
    """Aceitação com temperatura (rs) combinada com a vencedora da etapa C (α = 1,0)."""
    import run_tuning as RT
    choice = json.load(open(CHOICE))
    train = training_set(load_meta())
    tasks = []
    for T in temps:
        cfg = dict(choice["C"]["cfg"], accept="rs", T=T, budget_factor=RT.BUDGET)
        tasks += [(os.path.join(INST_DIR, i + ".gr"), i, f"X-a1-rsT{T:g}", cfg, RT.SEEDS) for i in train]
    print(f"rsa1 T = {temps}: {len(train)} instâncias × {len(RT.SEEDS)} sementes")
    run_tasks(tasks, os.path.join(RESULTS, "extras_rsa1.csv"), workers)


def densediag(workers: int, seeds=(101, 102, 103), nmin=2000) -> None:
    """Grafos densos com n >= nmin: troca um componente por vez (destruição aleatória,
    reconstrução da HC2), com o mínimo de 400 iterações, para comparar com X-min400."""
    import run_literature as RL
    import run_metaheuristic as RM
    with open(RL.LIT, newline="") as fh:
        names = [r["inst"] for r in csv.DictReader(fh)
                 if r["inst"].startswith("rnd_graph") and int(r["inst"].split("_")[2]) >= nmin]
    base = dict(RM.final_config(25.0), min_iters=400)
    variants = {"X-dR": dict(base, destroy="random"), "X-rHC2": dict(base, rebuild="hc2")}
    tasks = [(os.path.join(RL.INST, x + ".gr"), x, tag, cfg, list(seeds))
             for tag, cfg in variants.items() for x in names]
    print(f"densediag: {len(names)} grafos × {len(seeds)} sementes × {list(variants)}")
    run_tasks(tasks, os.path.join(RESULTS, "extras_densediag.csv"), workers)


# ---------------------------------------------------------------------------
# retime: tempos das etapas B e C medidos de novo em condições iguais às da etapa A
def retime(workers: int) -> None:
    import run_tuning as RT
    choice = json.load(open(CHOICE))
    train = training_set(load_meta())
    cfgs = {}
    for stage in ("B", "C"):
        for tag, cfg in RT.stage_configs(stage, choice).items():
            if tag != "C-base":            # C-base é a mesma configuração de B-k8
                cfgs[tag] = cfg
    tasks = [(os.path.join(INST_DIR, i + ".gr"), i, tag, cfg, RT.SEEDS)
             for tag, cfg in cfgs.items() for i in train]
    print(f"retime: {len(cfgs)} configurações × {len(train)} instâncias × {len(RT.SEEDS)} sementes, "
          f"{workers} processos")
    run_tasks(tasks, os.path.join(RESULTS, "extras_retime.csv"), workers)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["casado", "noh", "fullbl", "alpha1", "miniter", "bigb", "rsa1", "densediag", "retime"])
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    a = ap.parse_args()
    {"casado": casado, "noh": noh, "fullbl": fullbl, "alpha1": alpha1, "miniter": miniter,
     "bigb": bigb, "rsa1": rsa1, "densediag": densediag, "retime": retime}[a.what](a.workers)
