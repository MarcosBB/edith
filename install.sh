#!/usr/bin/env bash
# Põe o comando `edith` em ~/.local/bin (link simbólico). Pode rodar de novo sem problema.
set -euo pipefail

src="$(cd "$(dirname "$0")" && pwd)/bin/edith"
dst="$HOME/.local/bin/edith"

if [ -e "$dst" ] && [ ! -L "$dst" ]; then
  echo "já existe um arquivo em $dst; tire ele de lá e rode de novo" >&2
  exit 1
fi
mkdir -p "$(dirname "$dst")"
ln -sfn "$src" "$dst"
echo "ok   $dst -> $src"
