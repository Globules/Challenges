FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=true \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_HOST=http://127.0.0.1 \
    BOT_HOST=http://127.0.0.1:3000 \
    WEB_PORT=80

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    nodejs \
    npm \
    chromium \
    chromium-driver \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY src/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY src/bot/package.json /app/src/bot/package.json
RUN cd /app/src/bot && npm install --omit=dev

COPY src /app/src
COPY flag.txt /app/flag.txt

WORKDIR /app/src
RUN chmod +x /app/src/start.sh

EXPOSE 80 3000

CMD ["/app/src/start.sh"]
