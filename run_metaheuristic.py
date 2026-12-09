"""Experimento final do Iterated Greedy nas 100 instâncias do PACE 2025 (Seção 6.4.3).

A configuração é a vencedora da última etapa concluída do estudo de parâmetros
(run_tuning.py, em results/tuning_choice.json); o orçamento é o mesmo do ajuste,
25·|D0| vértices destruídos por execução. Cada instância é resolvida com 10 sementes
(101 a 110), distintas das sementes do ajuste (1 a 3). A trajetória de cada execução
(iteração, vértices destruídos, tempo e |D*| a cada melhora) vai para um arquivo JSONL,
usado na análise de convergência.

Uso:   python run_metaheuristic.py [--workers 8] [--budget 25]
Saída: results/resultados_ig.csv, results/traces_ig.jsonl, results/ambiente_ig.json
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys

from mds.instances import INST_DIR, RESULTS, load_meta
from mds.runner import run_tasks

CHOICE = os.path.join(RESULTS, "tuning_choice.json")
OUT = os.path.join(RESULTS, "resultados_ig.csv")
TRACES = os.path.join(RESULTS, "traces_ig.jsonl")
ENV = os.path.join(RESULTS, "ambiente_ig.json")
SEEDS = list(range(101, 111))


def final_config(budget: float) -> dict:
    with open(CHOICE) as fh:
        choice = json.load(fh)
    stage = next((s for s in "CBA" if s in choice), None)
    if stage is None:
        raise SystemExit("rode antes o ajuste: python run_tuning.py A (e B, C)")
    return dict(choice[stage]["cfg"], budget_factor=budget)


def environment(workers: int) -> dict:
    env = {"sistema": f"{platform.system()} {platform.release()}",
           "processador": platform.processor(),
           "python": platform.python_version(),
           "processos_paralelos": workers,
           "nucleos_logicos": os.cpu_count()}
    try:                                   # nome comercial do processador, se disponível
        if sys.platform == "win32":
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                 r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            env["processador"] = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        elif os.path.exists("/proc/cpuinfo"):
            for line in open("/proc/cpuinfo"):
                if line.startswith("model name"):
                    env["processador"] = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    try:
        import psutil
        env["memoria_gb"] = round(psutil.virtual_memory().total / 2**30, 1)
    except ImportError:
        pass
    return env


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--budget", type=float, default=25.0)
    a = ap.parse_args()
    cfg = final_config(a.budget)
    meta = load_meta()
    tasks = [(os.path.join(INST_DIR, i + ".gr"), i, "IG", cfg, SEEDS) for i in sorted(meta)]
    print(f"IG final {cfg}: {len(tasks)} instâncias × {len(SEEDS)} sementes, {a.workers} processos")
    with open(ENV, "w") as fh:
        json.dump(dict(environment(a.workers), config=cfg, sementes=SEEDS), fh, indent=1,
                  ensure_ascii=False)
    run_tasks(tasks, OUT, a.workers, trace_file=TRACES)


if __name__ == "__main__":
    main()
