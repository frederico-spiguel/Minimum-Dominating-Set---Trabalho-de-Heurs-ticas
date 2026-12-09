"""Estudo de parâmetros do Iterated Greedy (Seção 6.5).

Projeto sequencial em três etapas, no conjunto de treino (20 instâncias, ver
mds/instances.py), com 3 sementes por configuração e orçamento de 25·|D0| vértices
destruídos por execução:

  A  fatorial completo (12 configurações) com k = 4:
       destruição {random, local} × reconstrução {hc3, hc3 com α = 0,5, hc2}
       × aceitação {better, equal};  mais a referência de Casado et al. (2023):
       destruição aleatória de β = 20% de D, reconstrução hc2, aceitação better
  B  tamanho da destruição k ∈ {1, 2, 4, 8, 16, β = 0,1, β = 0,2}, com o vencedor de A
  C  α ∈ {0,25, 0,5, 0,75} (se a reconstrução for hc3) e aceitação de Ruiz e
     Stützle (2007) com T ∈ {0,25, 0,5, 1}, com o vencedor de B

O vencedor de cada etapa é a configuração de menor posto médio (teste de Friedman)
sobre as 20 instâncias, usando o tamanho médio das 3 execuções em cada instância.

Uso:
    python run_tuning.py A|B|C [--workers 8]
    python run_tuning.py choose          # só mostra o vencedor de cada etapa
Saída: results/tuning.csv e results/tuning_choice.json
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import statistics as st

from mds.instances import INST_DIR, RESULTS, load_meta, training_set
from mds.runner import PARAM_KEYS, run_tasks

OUT = os.path.join(RESULTS, "tuning.csv")
CHOICE = os.path.join(RESULTS, "tuning_choice.json")
SEEDS = [1, 2, 3]
BUDGET = 25.0
DEFAULTS = dict(destroy="local", k=4, rebuild="hc3", alpha=0.0, accept="equal", T=0.5,
                budget_factor=BUDGET)
CASADO = dict(DEFAULTS, destroy="random", k=0.2, rebuild="hc2", alpha=0.0, accept="better")


def stage_configs(stage: str, choice: dict) -> dict[str, dict]:
    cfgs = {}
    if stage == "A":
        for d in ("random", "local"):
            for rb, a in (("hc3", 0.0), ("hc3", 0.5), ("hc2", 0.0)):
                for acc in ("better", "equal"):
                    tag = f"A-{d[0].upper()}-{rb}{'r' if a else ''}-{acc[0]}"
                    cfgs[tag] = dict(DEFAULTS, destroy=d, rebuild=rb, alpha=a, accept=acc)
        cfgs["A-Casado"] = dict(CASADO)
    elif stage == "B":
        base = choice["A"]["cfg"]
        for k in (1, 2, 4, 8, 16, 0.1, 0.2):
            cfgs[f"B-k{k}"] = dict(base, k=k)
    elif stage == "C":
        base = choice["B"]["cfg"]
        if base["rebuild"] == "hc3":
            for a in (0.25, 0.5, 0.75, 1.0):   # 1,0 acrescentado porque a vencedora ficou em 0,75, no extremo da grade
                if a != base["alpha"]:            # o α da base já é a C-base
                    cfgs[f"C-a{a}"] = dict(base, alpha=a)
        for T in (0.25, 0.5, 1.0):
            cfgs[f"C-rsT{T}"] = dict(base, accept="rs", T=T)
        cfgs["C-base"] = dict(base)
    return cfgs


def reuse_identical(cfgs: dict[str, dict]) -> None:
    """Uma configuração idêntica a outra já executada (mesmos parâmetros, sementes e
    orçamento) produz exatamente as mesmas soluções, pois cada semente reproduz a mesma
    execução. Nesse caso, as linhas já gravadas são copiadas com o novo rótulo (com os
    tempos medidos na execução original), em vez de repetir a execução. Isso acontece
    com a referência de cada etapa: B-k4 é a vencedora da etapa A, e C-base, a da B."""
    if not os.path.exists(OUT):
        return
    with open(OUT, newline="") as fh:
        rows = list(csv.DictReader(fh))
    key = lambda vals: "|".join(str(vals[k]) for k in PARAM_KEYS)
    done = {(r["tag"], r["inst"], r["seed"]) for r in rows}
    new = []
    for tag, cfg in cfgs.items():
        for r in rows:
            if r["tag"] != tag and key(r) == key(cfg) and (tag, r["inst"], r["seed"]) not in done:
                new.append(dict(r, tag=tag))
                done.add((tag, r["inst"], r["seed"]))
    if new:
        with open(OUT, "a", newline="") as fh:
            csv.DictWriter(fh, fieldnames=list(rows[0].keys())).writerows(new)
        print(f"{len(new)} execuções reaproveitadas de configurações idênticas já executadas")


def load_rows(prefix: str) -> list[dict]:
    if not os.path.exists(OUT):
        return []
    with open(OUT, newline="") as fh:
        return [r for r in csv.DictReader(fh) if r["tag"].startswith(prefix)]


def friedman_ranks(rows: list[dict]) -> tuple[dict, dict, list[str], list[str]]:
    """Posto médio de cada configuração (média das sementes por instância)."""
    by = {}
    for r in rows:
        by.setdefault((r["tag"], r["inst"]), []).append(int(r["size"]))
    tags = sorted({t for t, _ in by})
    insts = sorted({i for _, i in by})
    insts = [i for i in insts if all((t, i) in by for t in tags)]
    mean = {(t, i): st.mean(by[(t, i)]) for t in tags for i in insts}
    ranks = {t: 0.0 for t in tags}
    for i in insts:
        vals = sorted((mean[(t, i)], t) for t in tags)
        pos = 0
        while pos < len(vals):        # postos médios em empates
            end = pos
            while end + 1 < len(vals) and vals[end + 1][0] == vals[pos][0]:
                end += 1
            for j in range(pos, end + 1):
                ranks[vals[j][1]] += (pos + end) / 2 + 1
            pos = end + 1
    return {t: ranks[t] / len(insts) for t in tags}, mean, tags, insts


def parse_cfg(r: dict) -> dict:
    cfg = {}
    for k in PARAM_KEYS:
        v = r[k]
        if k in ("alpha", "T", "budget_factor"):
            cfg[k] = float(v)
        elif k == "k":
            cfg[k] = float(v) if "." in v else int(v)
        else:
            cfg[k] = v
    return cfg


def choose(stage: str) -> dict:
    rows = load_rows(f"{stage}-")
    rk, mean, tags, insts = friedman_ranks(rows)
    meta = load_meta()
    gap = {t: st.mean(100 * (mean[(t, i)] - meta[i]["best"]) / meta[i]["best"] for i in insts)
           for t in tags}
    best = min(tags, key=lambda t: (rk[t], gap[t]))
    cfg = parse_cfg(next(r for r in rows if r["tag"] == best))
    print(f"Etapa {stage}: {len(insts)} instâncias")
    for t in sorted(tags, key=lambda t: rk[t]):
        print(f"  {t:16} posto médio {rk[t]:5.2f}  gap médio {gap[t]:6.3f}%")
    print("  vencedor:", best, cfg)
    return {"tag": best, "cfg": cfg}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["A", "B", "C", "choose"])
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    a = ap.parse_args()
    choice = json.load(open(CHOICE)) if os.path.exists(CHOICE) else {}
    if a.stage == "choose":
        for s in "ABC":
            if load_rows(f"{s}-"):
                choice[s] = choose(s)
    else:
        meta = load_meta()
        train = training_set(meta)
        cfgs = stage_configs(a.stage, choice)
        reuse_identical(cfgs)
        tasks = [(os.path.join(INST_DIR, i + ".gr"), i, tag, cfg, SEEDS)
                 for tag, cfg in cfgs.items() for i in train]
        print(f"Etapa {a.stage}: {len(cfgs)} configurações × {len(train)} instâncias × "
              f"{len(SEEDS)} sementes, {a.workers} processos")
        run_tasks(tasks, OUT, a.workers)
        choice[a.stage] = choose(a.stage)
    choice["train"] = training_set(load_meta())
    with open(CHOICE, "w") as fh:
        json.dump(choice, fh, indent=1)


if __name__ == "__main__":
    main()
