#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${1:-8080}"
DIST="$ROOT/hosting/dist"

if [[ ! -f "$DIST/index.html" ]]; then
    "$ROOT/hosting/build-webapp.sh"
fi

echo "Serving BitsFlow MicroBlocks IDE at http://localhost:$PORT/"
echo "Tip: Click the Connect (USB) icon -> 'Open Boardie' to launch the BitsFlow simulator!"
exec python3 -m http.server "$PORT" --directory "$DIST"
