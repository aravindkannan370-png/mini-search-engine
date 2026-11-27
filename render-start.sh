#!/bin/sh
set -eu

APP_PID=
/usr/local/searxng/entrypoint.sh &
SEARXNG_PID=$!

cleanup() {
    trap - EXIT INT TERM
    if [ -n "$APP_PID" ]; then
        kill -TERM "$APP_PID" 2>/dev/null || true
    fi
    kill -TERM "$SEARXNG_PID" 2>/dev/null || true
    if [ -n "$APP_PID" ]; then
        wait "$APP_PID" 2>/dev/null || true
    fi
    wait "$SEARXNG_PID" 2>/dev/null || true
}

trap cleanup EXIT INT TERM

attempt=0
while [ "$attempt" -lt 30 ]; do
    if ! kill -0 "$SEARXNG_PID" 2>/dev/null; then
        echo "SearXNG exited before becoming ready." >&2
        exit 1
    fi

    if python -c 'from urllib.request import urlopen; urlopen("http://127.0.0.1:8080/", timeout=1)' >/dev/null 2>&1; then
        break
    fi

    attempt=$((attempt + 1))
    sleep 2
done

if [ "$attempt" -eq 30 ]; then
    echo "SearXNG did not become ready in time." >&2
    exit 1
fi

python /app/server.py &
APP_PID=$!
wait "$APP_PID"
