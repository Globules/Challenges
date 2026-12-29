FROM python:3.12-slim AS origin

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=9000

RUN groupadd --system challenge \
    && useradd --system --gid challenge --home-dir /app --shell /usr/sbin/nologin challenge

WORKDIR /app

COPY --chown=challenge:challenge src/server.py /app/server.py
COPY --chown=challenge:challenge src/static/ /app/static/
COPY --chown=challenge:challenge src/data/ /app/data/
COPY --chown=challenge:challenge flag.txt /app/private/flag.txt

RUN chmod 0555 /app/server.py \
    && find /app/static /app/data -type d -exec chmod 0555 {} + \
    && find /app/static /app/data -type f -exec chmod 0444 {} + \
    && chmod 0555 /app/private \
    && chmod 0440 /app/private/flag.txt

USER challenge
EXPOSE 9000
CMD ["python", "/app/server.py"]


FROM nginx:1.27-alpine AS edge

RUN addgroup -S challenge \
    && adduser -S -D -H -G challenge challenge \
    && install -d -o challenge -g challenge \
         /tmp/waf-nginx/client-body /tmp/waf-nginx/proxy \
         /tmp/waf-nginx/fastcgi /tmp/waf-nginx/uwsgi /tmp/waf-nginx/scgi

COPY edge/nginx.conf /etc/nginx/nginx.conf

USER challenge
EXPOSE 8080
ENTRYPOINT []
CMD ["sh", "-c", "mkdir -p /tmp/waf-nginx/client-body /tmp/waf-nginx/proxy /tmp/waf-nginx/fastcgi /tmp/waf-nginx/uwsgi /tmp/waf-nginx/scgi && exec nginx -g 'daemon off;'"]


FROM nginx:1.27-alpine AS media

RUN addgroup -S challenge \
    && adduser -S -D -H -G challenge challenge \
    && install -d -o challenge -g challenge \
         /tmp/waf-nginx/client-body /tmp/waf-nginx/proxy \
         /tmp/waf-nginx/fastcgi /tmp/waf-nginx/uwsgi /tmp/waf-nginx/scgi

COPY media/nginx.conf /etc/nginx/nginx.conf

USER challenge
EXPOSE 8081
ENTRYPOINT []
CMD ["sh", "-c", "mkdir -p /tmp/waf-nginx/client-body /tmp/waf-nginx/proxy /tmp/waf-nginx/fastcgi /tmp/waf-nginx/uwsgi /tmp/waf-nginx/scgi && exec nginx -g 'daemon off;'"]
