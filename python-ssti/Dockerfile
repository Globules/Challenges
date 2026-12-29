FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app
COPY . /app

RUN pip install --no-cache-dir -r /app/src/requirements.txt

RUN useradd --no-create-home --shell /usr/sbin/nologin --uid 1337 challenge

COPY flag.txt /flag.txt
RUN chmod 444 /flag.txt && chown root:root /flag.txt

RUN chown -R root:root /app && chmod -R 755 /app

EXPOSE 80

USER challenge
WORKDIR /app/src
CMD ["python", "app.py"]
