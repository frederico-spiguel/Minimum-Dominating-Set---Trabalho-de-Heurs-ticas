"""Baixa e converte as 124 instâncias de Casado et al. (2023), usadas na Seção 6.6.

Fonte: repositório público dos autores, https://github.com/AlejandraCasado/MinimumDominatingSet
(arquivos Code/Instances/LiteratureInstances.zip, com as 28 instâncias de Chalupa, 2018,
e Code/Instances/NewInstances.zip, com as 96 instâncias aleatórias novas).

As instâncias vêm como matrizes de adjacência em texto (primeira linha: n; depois n
linhas com n valores 0/1; a última linha é -1). O script as converte para o formato .gr do PACE em
instances/casado/<nome>.gr, lendo os .zip em fluxo (alguns arquivos descompactados
passam de 5 GB). Requer numpy. O arquivo das instâncias da literatura usa compressão
Deflate64, que o módulo zipfile do Python não lê; nesse caso o script usa o programa
`unzip` (presente no Linux, no macOS e no Git Bash do Windows).

Uso:
    python download_literature_instances.py            # baixa e converte tudo
    python download_literature_instances.py --check    # só confere
"""
from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(BASE, "instances", "casado")
ZIPS = {
    "LiteratureInstances.zip": "Code/Instances/LiteratureInstances.zip",
    "NewInstances.zip": "Code/Instances/NewInstances.zip",
}
URL = "https://media.githubusercontent.com/media/AlejandraCasado/MinimumDominatingSet/main/"


def inst_name(member: str) -> str:
    return member.rsplit("/", 1)[-1].removesuffix(".txt")


@contextlib.contextmanager
def open_member(zpath: str, zf: zipfile.ZipFile, member: str):
    if zf.getinfo(member).compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
        with zf.open(member) as fh:
            yield fh
        return
    unzip = shutil.which("unzip")
    if unzip is None:
        raise RuntimeError("compressão Deflate64: instale o programa unzip")
    proc = subprocess.Popen([unzip, "-p", zpath, member], stdout=subprocess.PIPE,
                            bufsize=1 << 20)
    try:
        yield proc.stdout
    finally:
        proc.stdout.close()
        if proc.wait() != 0:
            raise RuntimeError(f"unzip falhou em {member}")


def convert(zpath: str, zf: zipfile.ZipFile, member: str, out: str) -> tuple[int, int, int, int]:
    """Converte a matriz de adjacência `member` em `out` (.gr), como grafo simples não
    direcionado: entradas da diagonal (laços) são descartadas, pois N[v] já contém v,
    e uma entrada a_ij = 1 sem a_ji = 1 vira a aresta {i, j}. Devolve (n, m, número de
    laços descartados, número de entradas assimétricas)."""
    tmp = out + ".part"
    lower = []                       # entradas abaixo da diagonal (j < i), como i*n + j
    with open_member(zpath, zf, member) as fh, open(tmp, "w") as fo:
        n = None
        i = 0
        diag = 0
        edges = []
        for raw in fh:
            raw = raw.strip()
            if not raw:
                continue
            if raw == b"-1":            # marcador de fim de arquivo
                break
            if n is None:
                n = int(raw)
                continue
            row = np.frombuffer(raw, dtype=np.uint8)[::2]
            if len(row) != n:
                raise ValueError(f"{member}: linha {i} tem {len(row)} colunas, esperado {n}")
            nz = np.flatnonzero(row == ord("1"))
            diag += int(row[i] == ord("1"))
            low = nz[nz < i]
            if len(low):
                lower.append(low.astype(np.int64) * n + i)      # chave da aresta (j, i), j < i
            up = nz[nz > i]
            if len(up):
                edges.append(f"{i + 1} " + f"\n{i + 1} ".join(map(str, (up + 1).tolist())) + "\n")
            i += 1
            if len(edges) > 2000:
                fo.write("".join(edges))
                edges.clear()
        fo.write("".join(edges))
    if i != n:
        raise ValueError(f"{member}: {i} linhas, esperado {n}")
    upper = []
    with open(tmp) as fi:
        for line in fi:
            a, b = line.split()
            upper.append((int(a) - 1) * n + int(b) - 1)
    up_keys = np.array(upper, dtype=np.int64)
    low_keys = np.concatenate(lower) if lower else np.zeros(0, dtype=np.int64)
    only_low = np.setdiff1d(low_keys, up_keys)          # a_ji = 1 com a_ij = 0
    only_up = np.setdiff1d(up_keys, low_keys)
    asym = len(only_low) + len(only_up)
    m = len(up_keys) + len(only_low)
    with open(out, "w") as fo, open(tmp) as fi:
        fo.write(f"c {inst_name(member)} (Casado et al., 2023)\n")
        if diag or asym:
            fo.write(f"c conversao: {diag} lacos descartados; {asym} entradas assimetricas simetrizadas\n")
        fo.write(f"p ds {n} {m}\n")
        for line in fi:
            fo.write(line)
        for key in only_low.tolist():
            fo.write(f"{key // n + 1} {key % n + 1}\n")
    os.remove(tmp)
    return n, m, diag, asym


def main(argv: list[str]) -> int:
    os.makedirs(DEST, exist_ok=True)
    zdir = os.path.join(DEST, "zips")
    os.makedirs(zdir, exist_ok=True)
    names = []
    for zname, remote in ZIPS.items():
        zpath = os.path.join(zdir, zname)
        if not os.path.exists(zpath) and "--check" not in argv:
            print("baixando", zname, flush=True)
            urllib.request.urlretrieve(URL + remote, zpath + ".part")
            os.replace(zpath + ".part", zpath)
        if not os.path.exists(zpath):
            print("falta", zpath)
            return 1
        with zipfile.ZipFile(zpath) as zf:
            members = sorted(m for m in zf.namelist() if m.endswith(".txt"))
            for mem in members:
                name = inst_name(mem)
                names.append(name)
                out = os.path.join(DEST, name + ".gr")
                if os.path.exists(out):
                    continue
                if "--check" in argv:
                    print("falta", out)
                    continue
                n, m, diag, asym = convert(zpath, zf, mem, out)
                extra = f" (laços descartados: {diag}; entradas assimétricas: {asym})" if diag or asym else ""
                print(f"{name}: n={n} m={m}{extra}", flush=True)
    ok = sum(os.path.exists(os.path.join(DEST, x + ".gr")) for x in names)
    print(f"{ok} de {len(names)} instâncias convertidas em {DEST}")
    return 0 if ok == len(names) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
