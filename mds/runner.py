"""Execução paralela do Iterated Greedy (um processo por tarefa).

Cada tarefa é (arquivo da instância, configuração, lista de sementes): o processo lê
o grafo uma vez, calcula a solução inicial (determinística) e executa o IG para cada
semente. Os resultados são gravados em CSV à medida que ficam prontos, de modo que
uma execução interrompida pode ser retomada (as linhas já gravadas são puladas).
"""
from __future__ import annotations

import csv
import json
import multiprocessing as mp
import os
import time

from .graph import read_gr, read_gr_fast
from .metaheuristic import initial_solution, run_ig

FAST_READ_BYTES = 50 * 2**20

PARAM_KEYS = ["destroy", "k", "rebuild", "alpha", "accept", "T", "budget_factor"]
FIELDS = ["tag", "inst", "seed", *PARAM_KEYS, "n", "m", "init_er", "init_bl", "size",
          "iterations", "budget", "accepted", "improved", "worse_accepted", "changed",
          "swaps", "plateau", "t_init", "t_ig"]

_cache: dict = {}


def cfg_id(cfg: dict) -> str:
    return "|".join(f"{k}={cfg[k]}" for k in PARAM_KEYS if k in cfg)


def _work(task):
    path, name, tag, cfg, seeds, want_trace = task
    if _cache.get("name") != name:
        _cache.clear()
        # leitor com numpy para arquivos grandes (mesmo grafo, ver read_gr_fast)
        reader = read_gr_fast if os.path.getsize(path) > FAST_READ_BYTES else read_gr
        g = reader(path, name)
        t0 = time.perf_counter()
        init = initial_solution(g)
        _cache.update(name=name, g=g, init=init, t_init=time.perf_counter() - t0)
    g, init = _cache["g"], _cache["init"]
    rows, traces = [], []
    for seed in seeds:
        res = run_ig(g, seed=seed, init=init, **cfg)
        s = res["stats"]
        rows.append({
            "tag": tag, "inst": name, "seed": seed, **{k: cfg.get(k, "") for k in PARAM_KEYS},
            "n": g.n, "m": g.m, "init_er": init["size_er"], "init_bl": init["size"],
            "size": res["size"], "iterations": res["iterations"], "budget": res["budget"],
            "accepted": s["accepted"], "improved": s["improved"],
            "worse_accepted": s["worse_accepted"], "changed": s["changed"],
            "swaps": s["swap"], "plateau": s["plateau"],
            "t_init": round(_cache["t_init"], 4), "t_ig": round(res["time"], 4),
        })
        if want_trace:
            traces.append({"tag": tag, "inst": name, "seed": seed, "trace": res["trace"]})
    return rows, traces


def done_keys(out_csv: str) -> set:
    if not os.path.exists(out_csv):
        return set()
    with open(out_csv, newline="") as fh:
        return {(r["tag"], r["inst"], int(r["seed"])) for r in csv.DictReader(fh)}


def run_tasks(tasks, out_csv: str, workers: int, trace_file: str | None = None) -> None:
    """tasks: lista de (path, name, tag, cfg, seeds). Pula (tag, inst, seed) já gravados."""
    done = done_keys(out_csv)
    todo = []
    # uma tarefa por (instância, semente): as execuções de uma instância grande se
    # espalham pelos processos, em vez de rodarem em sequência em um só deles
    for path, name, tag, cfg, seeds in tasks:
        for s in seeds:
            if (tag, name, s) not in done:
                todo.append((path, name, tag, cfg, [s], trace_file is not None))
    if not todo:
        print("nada a fazer: todos os resultados já estão em", out_csv)
        return
    # tarefas grandes primeiro (balanceamento de carga); agrupadas por instância
    todo.sort(key=lambda t: (-os.path.getsize(t[0]), t[1], t[4][0]))
    new_file = not os.path.exists(out_csv)
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    t0 = time.perf_counter()
    with open(out_csv, "a", newline="") as fh, mp.get_context("spawn").Pool(workers) as pool:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for i, (rows, traces) in enumerate(pool.imap_unordered(_work, todo, chunksize=1), 1):
            w.writerows(rows)
            fh.flush()
            if trace_file and traces:
                with open(trace_file, "a") as tf:
                    for tr in traces:
                        tf.write(json.dumps(tr) + "\n")
            r = rows[0]
            print(f"[{i}/{len(todo)} {time.perf_counter() - t0:7.0f}s] {r['tag']:>10} {r['inst']} "
                  f"BL={r['init_bl']} IG={[x['size'] for x in rows]} "
                  f"t={sum(x['t_ig'] for x in rows):.1f}s", flush=True)
