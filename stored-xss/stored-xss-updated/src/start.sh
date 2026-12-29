#!/bin/sh
set -eu

node /app/src/bot/bot.js &
python /app/src/app.py
