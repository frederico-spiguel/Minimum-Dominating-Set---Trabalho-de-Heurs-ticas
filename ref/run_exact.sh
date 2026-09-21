#!/bin/bash
# Executa o solver exato (Shadoks, PACE 2025) em uma instância, com limite de tempo.
# O solver chama ./anytime, por isso roda a partir do diretório dos binários.
i=$1
TL=${2:-300}
cd /home/claude/tools/shadoks || exit 1
s=$(date +%s.%N)
timeout -k 15 $TL ./exact /home/claude/mds/instances/pace_exact/$i.gr /home/claude/mds/ref/$i.sol > /home/claude/mds/ref/$i.log 2>&1
rc=$?
e=$(date +%s.%N)
echo "$i,$rc,$(echo "$e - $s" | bc)" >> /home/claude/mds/ref/exact_runs.csv
