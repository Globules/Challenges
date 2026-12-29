#!/bin/bash
set -e

python3 /app/src/app.py &
node /app/src/bot/bot.js &

wait -n
