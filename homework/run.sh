#!/usr/bin/env sh
# Запускает транслятор, используя исходники из каталога src.

set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PYTHON=${PYTHON:-python3}

if ! "$PYTHON" -c 'import lark' >/dev/null 2>&1; then
    echo "Не найден пакет lark. Запустите nix-shell или установите lark." >&2
    exit 1
fi

PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}" \
    exec "$PYTHON" -m config_lang "$@"
