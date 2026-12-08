"""Baixa as 100 instâncias públicas da trilha exata do PACE 2025.

Funciona em Windows, Linux e macOS, usando só a biblioteca padrão.
Os arquivos vão para instances/pace_exact/ (~214 MB no total).

Uso:
    python download_instances.py              # baixa as 100 instâncias
    python download_instances.py 1 10         # baixa apenas exact_001 a exact_010
    python download_instances.py --check      # só confere o que já está baixado

Arquivos já baixados e com tamanho plausível são pulados, então é seguro
interromper (Ctrl+C) e rodar de novo para continuar de onde parou.
"""
from __future__ import annotations

import concurrent.futures
import os
import sys
import urllib.error
import urllib.request

BASE_URL = ("https://raw.githubusercontent.com/MarioGrobler/PACE2025-instances"
            "/master/ds/exact/")
DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "instances", "pace_exact")
TIMEOUT = 120
RETRIES = 3


def ok(path: str) -> bool:
    """Arquivo existe, não está vazio e começa com um cabeçalho válido?"""
    if not os.path.exists(path) or os.path.getsize(path) < 20:
        return False
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                if line.startswith("c"):
                    continue
                return line.startswith("p ds ")
    except OSError:
        return False
    return False


def baixar(i: int) -> tuple[str, str]:
    nome = f"exact_{i:03d}.gr"
    destino = os.path.join(DEST, nome)
    if ok(destino):
        return nome, "já estava baixado"
    for tentativa in range(1, RETRIES + 1):
        try:
            with urllib.request.urlopen(BASE_URL + nome, timeout=TIMEOUT) as r:
                dados = r.read()
            tmp = destino + ".part"
            with open(tmp, "wb") as fh:
                fh.write(dados)
            os.replace(tmp, destino)
            if not ok(destino):
                raise ValueError("conteúdo inesperado")
            return nome, f"{len(dados) / 1_000_000:.1f} MB"
        except (urllib.error.URLError, OSError, ValueError) as e:
            if tentativa == RETRIES:
                return nome, f"ERRO: {e}"
    return nome, "ERRO"


def main(argv: list[str]) -> int:
    if "--check" in argv:
        faltando = [i for i in range(1, 101)
                    if not ok(os.path.join(DEST, f"exact_{i:03d}.gr"))]
        if faltando:
            print(f"{100 - len(faltando)} de 100 instâncias baixadas. Faltam:",
                  ", ".join(f"exact_{i:03d}" for i in faltando))
            return 1
        print("As 100 instâncias estão baixadas e íntegras.")
        return 0

    ini, fim = (int(argv[0]), int(argv[1])) if len(argv) >= 2 else (1, 100)
    os.makedirs(DEST, exist_ok=True)
    print(f"Baixando instâncias {ini} a {fim} em {DEST}")
    print("São cerca de 214 MB no total; costuma levar poucos minutos.\n")
    erros = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for n, (nome, status) in enumerate(pool.map(baixar, range(ini, fim + 1)), 1):
            print(f"[{n:3d}/{fim - ini + 1}] {nome}  {status}", flush=True)
            if status.startswith("ERRO"):
                erros.append(nome)
    if erros:
        print(f"\n{len(erros)} instância(s) falharam:", ", ".join(erros))
        print("Rode o script de novo para tentar apenas as que faltam.")
        return 1
    print("\nPronto. Confira com: python download_instances.py --check")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
