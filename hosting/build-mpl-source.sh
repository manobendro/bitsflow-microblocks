#!/usr/bin/env bash
# Package modified MicroBlocks (MPL-2.0) source files for distribution alongside
# the hosted web IDE and precompiled firmware binaries (MPL-2.0 Section 3.2).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SMALLVM="$ROOT/smallvm"
OUT="${1:-$ROOT/hosting/dist/bitsflow-microblocks-mpl-source.zip}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$(dirname "$OUT")"

BASE_REF="dev"
if ! git -C "$SMALLVM" rev-parse --verify "$BASE_REF" >/dev/null 2>&1; then
    BASE_REF="origin/dev"
fi
BASE_SHA="$(git -C "$SMALLVM" rev-parse "$BASE_REF")"
HEAD_SHA="$(git -C "$SMALLVM" rev-parse HEAD)"

STAGE="$TMP/bitsflow-microblocks-mpl-source"
mkdir -p "$STAGE"

cat > "$STAGE/UPSTREAM.txt" <<EOF
Upstream project : MicroBlocks (https://microblocks.fun/)
Upstream repo    : https://bitbucket.org/john_maloney/smallvm.git
Upstream base    : $BASE_SHA
BitsFlow commit  : $HEAD_SHA
Licence          : Mozilla Public License, v. 2.0 (see LICENSE)

This archive contains every MicroBlocks file modified or added inside smallvm/
for the BitsFlow ESP32-S3 port and web IDE.
EOF

for f in LICENSE "Mozilla Public License, version 2.0.html"; do
    if [[ -f "$SMALLVM/$f" ]]; then
        cp "$SMALLVM/$f" "$STAGE/"
    fi
done

while IFS= read -r rel; do
    [[ -z "$rel" ]] && continue
    if [[ -f "$SMALLVM/$rel" ]]; then
        mkdir -p "$STAGE/$(dirname "$rel")"
        cp "$SMALLVM/$rel" "$STAGE/$rel"
    fi
done < <(git -C "$SMALLVM" diff --name-only "$BASE_SHA" "$HEAD_SHA")

rm -f "$OUT"
(cd "$TMP" && zip -qr "$OUT" "bitsflow-microblocks-mpl-source")
echo "Created MPL-2.0 source bundle: $OUT ($(stat -f%z "$OUT" 2>/dev/null || stat -c%s "$OUT") bytes)"
