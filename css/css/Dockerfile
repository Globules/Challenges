FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=80 \
    FLAG_PATH=/flag.txt \
    CHROMIUM_BIN=/usr/bin/chromium

RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium ca-certificates fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY flag.txt /flag.txt
RUN chmod 0444 /flag.txt

COPY src/ /app/

EXPOSE 80

CMD ["python", "/app/server.py"]
