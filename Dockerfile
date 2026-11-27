FROM docker.io/searxng/searxng:latest

COPY server.py /app/server.py
COPY render-start.sh /app/render-start.sh
COPY searxng/render-settings.yml /etc/searxng/settings.yml

ENV HOST=0.0.0.0 \
    PORT=10000 \
    SEARXNG_BASE_URL=http://127.0.0.1:8080/ \
    SEARXNG_BIND_ADDRESS=127.0.0.1 \
    SEARXNG_PORT=8080 \
    SEARXNG_URL=http://127.0.0.1:8080/search

EXPOSE 10000

ENTRYPOINT ["/bin/sh", "/app/render-start.sh"]
