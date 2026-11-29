#!/usr/bin/env bash
# Smoke test for the standalone (HA Container) mode.
#
# The published image is used as the runtime base; the scripts modified for
# standalone are mounted over it, so the test does not need a full rebuild.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
IMAGE=${IMAGE:-ghcr.io/mazkagaz/amd64-meross_local_broker:1.4.8}
NAME=meross-standalone-smoke
DATA=$(mktemp -d)
# mosquitto runs as its own user and must traverse /data to read the CA.
chmod 755 "$DATA"
LOG=$(mktemp)

cleanup() {
    if [[ "${KEEP:-0}" == "1" ]]; then
        echo "KEEP=1: container $NAME and $DATA kept for inspection" >&2
        return 0
    fi
    docker rm -f "$NAME" >/dev/null 2>&1 || true
    # The container writes as root: remove its files from a throwaway container.
    if [[ -d "$DATA" ]] && docker image inspect "$IMAGE" >/dev/null 2>&1; then
        docker run --rm -v "$DATA":/data --entrypoint sh "$IMAGE" \
            -c 'rm -rf /data/* /data/.[!.]*' >/dev/null 2>&1 || true
    fi
    rm -rf "$DATA" "$LOG" 2>/dev/null || true
}
trap cleanup EXIT

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
    docker pull "$IMAGE" >/dev/null
fi

docker run -d --name "$NAME" --network host \
    -v "$DATA":/data \
    -v "$ROOT/meross_local_broker/rootfs/opt/utils/bashutils.sh":/opt/utils/bashutils.sh:ro \
    -v "$ROOT/meross_local_broker/rootfs/etc/cont-init.d/40-api.sh":/etc/cont-init.d/40-api.sh:ro \
    -v "$ROOT/meross_local_broker/rootfs/etc/cont-init.d/50-mosquitto.sh":/etc/cont-init.d/50-mosquitto.sh:ro \
    -v "$ROOT/meross_local_broker/rootfs/etc/cont-init.d/60-nginx.sh":/etc/cont-init.d/60-nginx.sh:ro \
    -v "$ROOT/meross_local_broker/rootfs/etc/services.d/api/run":/etc/services.d/api/run:ro \
    -v "$ROOT/meross_local_broker/rootfs/etc/services.d/mosquitto/run":/etc/services.d/mosquitto/run:ro \
    -v "$ROOT/meross_local_broker/rootfs/usr/local/bin/mosquitto.sh":/usr/local/bin/mosquitto.sh:ro \
    -e MEROSS_STANDALONE=1 \
    -e advertise=false \
    -e ADMIN_BIND=127.0.0.1 \
    -e ADMIN_PORT=2003 \
    -e ADMIN_ALLOW_CIDR=127.0.0.1 \
    -e TLS_SAN_AUTO=1 \
    "$IMAGE" >/dev/null

ready=0
for _ in $(seq 1 90); do
    if curl -kfsS https://127.0.0.1:2004/ca.crt >/dev/null 2>&1; then
        ready=1
        break
    fi
    sleep 2
done
if [[ "$ready" != "1" ]]; then
    docker logs "$NAME" 2>&1 | tail -80
    echo "broker did not become ready" >&2
    exit 1
fi

admin=0
for _ in $(seq 1 30); do
    if curl -fsS http://127.0.0.1:2003/ >/dev/null 2>&1; then
        admin=1
        break
    fi
    sleep 2
done
if [[ "$admin" != "1" ]]; then
    docker logs "$NAME" 2>&1 | tail -80
    echo "admin UI did not become ready" >&2
    exit 1
fi

mqtt=0
for _ in $(seq 1 30); do
    if timeout 5 openssl s_client -connect 127.0.0.1:2001 -brief \
        </dev/null >/dev/null 2>&1; then
        mqtt=1
        break
    fi
    sleep 2
done
if [[ "$mqtt" != "1" ]]; then
    docker logs "$NAME" 2>&1 | tail -80
    echo "MQTT TLS listener did not become ready" >&2
    exit 1
fi

docker logs "$NAME" >"$LOG" 2>&1
if grep -qi "unbound variable\|No such file or directory" "$LOG"; then
    grep -i "unbound variable\|No such file or directory" "$LOG"
    exit 1
fi

# nginx workers must not run as root.
if ! docker top "$NAME" 2>/dev/null \
    | grep -qE '^www-data[[:space:]].*nginx: worker'; then
    echo "nginx worker is not running as www-data:" >&2
    docker top "$NAME" >&2 || true
    exit 1
fi

# Admin API works through the nginx ingress header, but direct loopback access
# without the header must be refused.
curl -fsS http://127.0.0.1:2003/_admin_/configuration >/dev/null

# Every supervised service must be up, with no error-level log status.
SERVICES=$(curl -fsS http://127.0.0.1:2003/_admin_/services)
for name in "MQTT Service" "Local API" "Local Agent" "Web UI Proxy"; do
    echo "$SERVICES" | jq -e --arg name "$name" \
        '.[] | select(.name == $name and .status == "RUNNING" and .logStatus != "error")' \
        >/dev/null || {
        echo "service not healthy: $name" >&2
        echo "$SERVICES" >&2
        exit 1
    }
done
code=$(curl -s -o /dev/null -w '%{http_code}' \
    http://127.0.0.1:2002/_admin_/configuration || true)
if [[ "$code" != "403" ]]; then
    echo "direct admin API returned HTTP $code instead of 403" >&2
    exit 1
fi

# TERM must stop the container cleanly.
docker stop -t 30 "$NAME" >/dev/null
exit_code=$(docker inspect -f '{{.State.ExitCode}}' "$NAME")
if [[ "$exit_code" != "0" && "$exit_code" != "143" ]]; then
    echo "container exit code after docker stop: $exit_code" >&2
    docker logs "$NAME" 2>&1 | tail -80 >&2
    exit 1
fi

echo "standalone smoke test: OK"
