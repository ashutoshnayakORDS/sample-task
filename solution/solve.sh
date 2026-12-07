#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
  echo "usage: $0 INSTANCE_JSON TIME_LIMIT_SEC [OUTPUT_JSON]" >&2
  exit 2
fi
exec python3 "$SCRIPT_DIR/solve.py" "$@"
