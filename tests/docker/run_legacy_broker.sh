#!/usr/bin/env bash
# E2E: current integration + real broker 2.2 image + simulated MRS100.
set -euo pipefail

XHR_HEADER='X-Requested-With: XMLHttpRequest'

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
CLOUD_ROOT=${CLOUD_ROOT:-$(cd "$ROOT/.." && pwd)/meross-cloud}
HA_PYTHON=${HA_PYTHON:-python3}
BROKER_IMAGE=${BROKER_IMAGE:-ghcr.io/mazkagaz/amd64-meross_local_broker:2.2.0}
HA_IMAGE=${HA_IMAGE:-ghcr.io/home-assistant/home-assistant:stable}
BROKER=e2e-legacy-broker
HA=e2e-legacy-ha
NET=e2e-legacy-net
EXPECT_PROFILE_ID=${EXPECT_PROFILE_ID:-meross.mrs100}
WORK=$(mktemp -d)
HA_CONFIG="$WORK/ha-config"
BROKER_DATA="$WORK/broker-data"
DEVICE_LOG="$WORK/device.log"
DEVICE_PID=""

cleanup() {
    [[ -n "$DEVICE_PID" ]] && kill "$DEVICE_PID" >/dev/null 2>&1 || true
    docker rm -f "$HA" "$BROKER" >/dev/null 2>&1 || true
    docker network rm "$NET" >/dev/null 2>&1 || true
    if [[ -d "$WORK" ]]; then
        docker run --rm -v "$WORK":/work --entrypoint sh "$HA_IMAGE" \
            -c 'rm -rf /work/* /work/.[!.]*' >/dev/null 2>&1 || true
    fi
    rm -rf "$WORK" 2>/dev/null || true
}
trap cleanup EXIT

docker image inspect "$BROKER_IMAGE" >/dev/null 2>&1 || docker pull "$BROKER_IMAGE"
docker image inspect "$HA_IMAGE" >/dev/null 2>&1 || docker pull "$HA_IMAGE"

mkdir -p "$HA_CONFIG/custom_components" "$BROKER_DATA"
cp -a "$CLOUD_ROOT/custom_components/meross_local_cloud" \
    "$HA_CONFIG/custom_components/"
printf 'default_config:\nhomeassistant:\n  name: Test\nlogger:\n  default: warning\n  logs:\n    custom_components.meross_local_cloud: debug\n' \
    > "$HA_CONFIG/configuration.yaml"

docker network create "$NET" >/dev/null 2>&1 || true
docker run -d --name "$BROKER" --network "$NET" \
    -p 127.0.0.1:2001:2001 -p 127.0.0.1:2003:2003 -p 127.0.0.1:2004:2004 \
    -v "$BROKER_DATA":/data \
    -e MEROSS_STANDALONE=1 -e TZ=Europe/Paris -e DEVICE_TIMEZONE=Europe/Paris \
    -e advertise=false -e ADMIN_BIND=0.0.0.0 -e ADMIN_PORT=2003 \
    -e ADMIN_ALLOW_CIDR=0.0.0.0/0 -e TLS_SAN_EXTRA=127.0.0.1 \
    -e TLS_SAN_AUTO=0 "$BROKER_IMAGE" >/dev/null

for _ in $(seq 1 60); do
    if curl -kfsS https://127.0.0.1:2004/ca.crt >/dev/null 2>&1; then
        break
    fi
    sleep 2
done
curl -kfsS https://127.0.0.1:2004/ca.crt >/dev/null

ACCOUNT=""
for _ in $(seq 1 30); do
    if ACCOUNT=$(curl -fsS --max-time 10 \
        -X PUT http://127.0.0.1:2003/_admin_/configuration \
        -H 'Content-Type: application/json' \
        -H "$XHR_HEADER" \
        -d '{"email":"local-user","password":"secret"}'); then
        break
    fi
    sleep 2
done
[[ -n "$ACCOUNT" ]] || {
    docker logs "$BROKER" 2>&1 | tail -120 >&2
    echo "legacy broker configuration failed" >&2
    exit 1
}
USER_ID=$(echo "$ACCOUNT" | jq -r '.userId')
MQTT_KEY=$(echo "$ACCOUNT" | jq -r '.mqttKey')
sleep 3

"$HA_PYTHON" "$ROOT/tests/docker/device_sim.py" \
    --ca "$BROKER_DATA/mqtt/certs/ca.crt" \
    --user-id "$USER_ID" --key "$MQTT_KEY" >"$DEVICE_LOG" 2>&1 &
DEVICE_PID=$!
sleep 5
kill -0 "$DEVICE_PID" 2>/dev/null || {
    cat "$DEVICE_LOG" >&2
    echo "device simulator exited" >&2
    exit 1
}

docker run -d --name "$HA" --network "container:$BROKER" \
    -v "$HA_CONFIG":/config "$HA_IMAGE" >/dev/null
HA_IP=$(docker inspect -f \
    '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$BROKER")
HA_URL="http://$HA_IP:8123"
for _ in $(seq 1 120); do
    if curl -fsS "$HA_URL/manifest.json" >/dev/null 2>&1; then
        break
    fi
    sleep 2
done
curl -fsS "$HA_URL/manifest.json" >/dev/null

HA_URL="$HA_URL" BROKER_HOST=127.0.0.1 EXPECT_DEVICE=1 \
    "$HA_PYTHON" "$ROOT/tests/docker/ha_test.py"

DEVICES=$(curl -fsS http://127.0.0.1:2003/_admin_/devices)
echo "$DEVICES" | jq -e --arg id "$EXPECT_PROFILE_ID" \
    '.[] | select(.profile.id == $id)' >/dev/null || {
    echo "legacy profile not selected: $DEVICES" >&2
    exit 1
}
echo "legacy broker E2E: OK"
