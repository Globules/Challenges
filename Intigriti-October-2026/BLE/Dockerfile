FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=80 \
    FLAG_PATH=/flag.txt

WORKDIR /app

COPY flag.txt /flag.txt
RUN chmod 0444 /flag.txt

COPY src/ /app/

EXPOSE 80

HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1/health', timeout=2).read()" || exit 1

CMD ["python", "/app/server.py"]
