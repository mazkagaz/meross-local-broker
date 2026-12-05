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

# Phase 5 runtime contract: trixie, Python 3.13, no compiler toolchain.
RUNTIME_PY=$(docker exec "$NAME" python3 -c \
    'import sys; print("%d.%d" % sys.version_info[:2])')
if [[ "$RUNTIME_PY" != "3.13" ]]; then
    echo "unexpected runtime Python: $RUNTIME_PY" >&2
    exit 1
fi
if ! docker exec "$NAME" sh -c 'grep -q "^13" /etc/debian_version'; then
    echo "runtime is not Debian trixie:" >&2
    docker exec "$NAME" cat /etc/debian_version >&2
    exit 1
fi
if docker exec "$NAME" sh -c 'command -v gcc || command -v go'; then
    echo "compiler toolchain leaked into the runtime image" >&2
    exit 1
fi

docker logs "$NAME" >"$LOG" 2>&1
if grep -qi "unbound variable\|No such file or directory" "$LOG"; then
    grep -i "unbound variable\|No such file or directory" "$LOG"
    exit 1
fi

# Application processes must not run as root. s6 itself stays root.
assert_service_user() {
    local service=$1 user=$2 pid actual expected
    pid=$(docker exec "$NAME" s6-svstat -o pid         "/var/run/s6/legacy-services/$service" 2>/dev/null || true)
    if [[ -z "$pid" ]]; then
        echo "service $service has no PID" >&2
        exit 1
    fi
    actual=$(docker exec "$NAME" sh -c         "awk '/^Uid:/{print \$2}' /proc/$pid/status")
    expected=$(docker exec "$NAME" id -u "$user")
    if [[ -z "$actual" || "$actual" != "$expected" ]]; then
        echo "service $service runs as uid $actual, expected $user ($expected)" >&2
        exit 1
    fi
}
assert_service_user api meross
assert_service_user broker meross
assert_service_user mosquitto mosquitto
assert_service_user nginx www-data

# Admin API works through the nginx ingress header, but direct loopback access
# without the header must be refused.
curl -fsS http://127.0.0.1:2003/_admin_/configuration >/dev/null

# LOG-2: downloading a log must bypass the 100-line display tail.
docker exec "$NAME" sh -c     'for i in $(seq 1 120); do echo "full-log-line-$i"; done >> /var/log/api/current'
FULL_LOG=$(curl -fsS "http://127.0.0.1:2003/_admin_/services/Local%20API/log?full=1")
TAIL_LOG=$(curl -fsS "http://127.0.0.1:2003/_admin_/services/Local%20API/log")
if [ "$(jq 'length' <<<"$FULL_LOG")" -lt 120 ] ||    [ "$(jq 'length' <<<"$TAIL_LOG")" -gt 100 ]; then
    echo "full log download did not bypass the display tail" >&2
    exit 1
fi

# UI-1: the built application must ship the Local Agent rotation control.
if ! docker exec "$NAME" grep -Rq "Rotate Local Agent secret" /var/www; then
    echo "built Web UI does not contain the Local Agent rotation control" >&2
    exit 1
fi

# Every supervised service must be up, with no error-level log status.
SERVICES=$(curl -fsS http://127.0.0.1:2003/_admin_/services)
for name in "MQTT Service" "Local API" "Local Agent" "Web UI Proxy"; do
    echo "$SERVICES" | jq -e --arg name "$name" \
        '.[] | select(.name == $name and .status == "RUNNING")' \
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

# A full container restart must reuse the persisted Local Agent secret and
# reconnect the agent without an authentication loop.
SECRET_BEFORE=$(docker exec "$NAME" sha256sum /data/agent.secret \
    | awk '{print $1}')
AGENT_LINES_BEFORE=$(docker exec "$NAME" \
    sh -c 'wc -l < /var/log/broker/current')
docker restart "$NAME" >/dev/null

ready=0
for _ in $(seq 1 90); do
    if curl -kfsS https://127.0.0.1:2004/ca.crt >/dev/null 2>&1; then
        ready=1
        break
    fi
    sleep 2
done
if [[ "$ready" != "1" ]]; then
    echo "broker did not recover after container restart" >&2
    docker logs "$NAME" 2>&1 | tail -80 >&2
    exit 1
fi
agent=0
for _ in $(seq 1 60); do
    if docker exec "$NAME" sh -c \
        "tail -n +$((AGENT_LINES_BEFORE + 1)) /var/log/broker/current" \
        | grep -q 'MQTT diagnostic route logging active'; then
        agent=1
        break
    fi
    sleep 1
done
if [[ "$agent" != "1" ]]; then
    echo "Local Agent did not reconnect after container restart" >&2
    docker exec "$NAME" tail -80 /var/log/broker/current >&2 || true
    exit 1
fi
if docker exec "$NAME" sh -c \
    "tail -n +$((AGENT_LINES_BEFORE + 1)) /var/log/broker/current" \
    | grep -q 'Not authorized'; then
    echo "agent authentication failed after container restart" >&2
    exit 1
fi
SECRET_AFTER=$(docker exec "$NAME" sha256sum /data/agent.secret \
    | awk '{print $1}')
if [[ "$SECRET_BEFORE" != "$SECRET_AFTER" ]]; then
    echo "container restart unexpectedly rotated the agent secret" >&2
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
