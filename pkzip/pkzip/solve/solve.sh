#!/bin/sh
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"
set -euo pipefail

# Helios Cold Storage - organizer health check
# Intended path:
#   CAD Exports -> known STEP plaintext -> recover ZipCrypto keys
#   -> reuse the keys directly on Cold Storage Backup -> flag.txt

BASE_URL="${1:-http://127.0.0.1}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="$ROOT/solve-work"
BKDIR="$ROOT/.tools/bkcrack"

CAD="$WORK/cad-exports-2026-08-14.pkzip"
BACKUP="$WORK/backup.pkzip"
KNOWN="$WORK/step-header.bin"
BACKUP_CLEAR="$WORK/backup-decrypted.zip"
FINAL="$WORK/final"

STEP_ENTRY='assembly/oxidizer_manifold_rev_c.step'

for cmd in curl git cmake python3 unzip; do
    command -v "$cmd" >/dev/null 2>&1 || {
        echo "[-] Missing dependency: $cmd" >&2
        exit 1
    }
done

rm -rf "$WORK"
mkdir -p "$WORK" "$ROOT/.tools"

echo "[+] Target: $BASE_URL"
echo "[+] Downloading intended archives..."
curl -fsSL "$BASE_URL/download/cad-exports-2026-08-14" -o "$CAD"
curl -fsSL "$BASE_URL/download/backup" -o "$BACKUP"

python3 - "$CAD" "$BACKUP" <<'PY'
import sys, zipfile
for path in sys.argv[1:]:
    if not zipfile.is_zipfile(path):
        raise SystemExit(f"[-] Invalid ZIP returned by target: {path}")
PY

echo "[+] Archives downloaded"

if command -v bkcrack >/dev/null 2>&1; then
    BKCRACK="$(command -v bkcrack)"
else
    if [[ ! -d "$BKDIR/.git" ]]; then
        echo "[+] Cloning bkcrack..."
        git clone --quiet --depth 1 https://github.com/kimci86/bkcrack.git "$BKDIR"
    fi

    if ! find "$BKDIR/build" -type f -name bkcrack -perm -111 -print -quit 2>/dev/null | grep -q .; then
        echo "[+] Building bkcrack..."
        cmake -S "$BKDIR" -B "$BKDIR/build" -DCMAKE_BUILD_TYPE=Release >/dev/null
        cmake --build "$BKDIR/build" -j"$(nproc)" >/dev/null
    fi

    BKCRACK="$(find "$BKDIR/build" -type f -name bkcrack -perm -111 -print -quit)"
fi

[[ -n "${BKCRACK:-}" && -x "$BKCRACK" ]] || {
    echo "[-] bkcrack executable not found" >&2
    exit 1
}

echo "[+] bkcrack ready: $BKCRACK"

# ISO 10303-21 STEP files begin with these invariant bytes.
printf 'ISO-10303-21;\nHEADER;\n' > "$KNOWN"

echo "[+] Known plaintext: ISO-10303-21; + HEADER;"
echo "[+] Attacking CAD entry: $STEP_ENTRY"

BKLOG="$WORK/bkcrack.log"
"$BKCRACK" \
    -C "$CAD" \
    -c "$STEP_ENTRY" \
    -p "$KNOWN" \
    2>&1 | tee "$BKLOG"

KEYS="$(python3 - "$BKLOG" <<'PY'
import re, sys
text = open(sys.argv[1], 'r', errors='ignore').read()
patterns = [
    r'Keys:\s*([0-9a-fA-F]{8})\s+([0-9a-fA-F]{8})\s+([0-9a-fA-F]{8})',
    r'\bKeys\s*\n\s*([0-9a-fA-F]{8})\s+([0-9a-fA-F]{8})\s+([0-9a-fA-F]{8})',
]
for pattern in patterns:
    matches = re.findall(pattern, text)
    if matches:
        print(*matches[-1])
        break
else:
    raise SystemExit(1)
PY
)" || {
    echo "[-] Failed to recover ZipCrypto keys" >&2
    exit 1
}

read -r K0 K1 K2 <<< "$KEYS"
echo "[+] ZipCrypto keys: $K0 $K1 $K2"

echo "[+] Reusing recovered keys directly against Cold Storage Backup..."
"$BKCRACK" -C "$BACKUP" -k "$K0" "$K1" "$K2" -D "$BACKUP_CLEAR" >/dev/null

mkdir -p "$FINAL"
unzip -q -o "$BACKUP_CLEAR" -d "$FINAL"

FLAG_FILE="$FINAL/flag.txt"
[[ -f "$FLAG_FILE" ]] || {
    echo "[-] flag.txt not found in decrypted backup" >&2
    exit 1
}

echo
echo "============================================================"
echo "[+] HEALTH CHECK OK"
echo "============================================================"
cat "$FLAG_FILE"
echo "============================================================"
