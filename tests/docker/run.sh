#!/usr/bin/env bash
# End-to-end Docker test: standalone broker + Home Assistant Container.
#
# Requirements: Docker access, curl, and a Python with aiohttp
# (HA_PYTHON, defaults to python3).
set -euo pipefail

XHR_HEADER='X-Requested-With: XMLHttpRequest'

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
CLOUD_ROOT=${CLOUD_ROOT:-$(cd "$ROOT/.." && pwd)/meross-cloud}
HA_PYTHON=${HA_PYTHON:-python3}
BROKER_IMAGE=${BROKER_IMAGE:-ghcr.io/mazkagaz/amd64-meross_local_broker:1.4.8}
HA_IMAGE=${HA_IMAGE:-ghcr.io/home-assistant/home-assistant:stable}
BROKER=e2e-broker-t
HA=e2e-ha-t
NET=e2e-meross-t
WORK=$(mktemp -d)
HA_CONFIG="$WORK/ha-config"
BROKER_DATA="$WORK/broker-data"
DEVICE_LOG="$WORK/device.log"
DEVICE_PID=""
R="$ROOT/meross_local_broker/rootfs"

cleanup() {
    if [[ "${KEEP:-0}" == "1" ]]; then
        echo "KEEP=1: containers and $WORK kept for inspection" >&2
        return 0
    fi
    [[ -n "$DEVICE_PID" ]] && kill "$DEVICE_PID" >/dev/null 2>&1 || true
    docker rm -f "$HA" "$BROKER" >/dev/null 2>&1 || true
    docker network rm "$NET" >/dev/null 2>&1 || true
    # The containers run as root: remove their files from a throwaway container.
    if [[ -d "$WORK" ]]; then
        docker run --rm -v "$WORK":/work --entrypoint sh "$HA_IMAGE" \
            -c 'rm -rf /work/* /work/.[!.]*' >/dev/null 2>&1 || true
    fi
    rm -rf "$WORK" 2>/dev/null || true
}
trap cleanup EXIT

docker image inspect "$BROKER_IMAGE" >/dev/null 2>&1 || docker pull "$BROKER_IMAGE"
docker image inspect "$HA_IMAGE" >/dev/null 2>&1 || docker pull "$HA_IMAGE"

# Schema v3: the shipped profiles must lint, and a v3 namespace without
# content must be rejected by the production linter.
docker run --rm --entrypoint python3 "$BROKER_IMAGE" \
    /opt/custom_broker/profile_lint.py /opt/custom_broker/device_profiles
# Schema v4 profile preview must use the bundled validator.
docker run --rm -i --entrypoint python3 -e PYTHONPATH=/opt/custom_broker \
    "$BROKER_IMAGE" - <<'PYS4PREVIEW'
from profile_lint import DEFAULT_SCHEMA, DEFAULT_SCHEMA_V4, lint_documents, load_schema

data = {
    "schema_version": 4,
    "profile": {"id": "test.preview", "version": "2026.12.0",
                "requires_engine": ">=3.2"},
    "match": {"type": ["mrs100"]},
    "payloads": {},
    "entities": [{"key": "cover", "platform": "cover", "channel": 0}],
    "modules": [{"name": "meross.cover", "version": "2", "options": {}}],
}
errors, warnings = lint_documents(
    [("preview.yaml", data)],
    load_schema(DEFAULT_SCHEMA), load_schema(DEFAULT_SCHEMA_V4))
assert not errors, errors
print("schema 4 preview: OK")
PYS4PREVIEW
cat > "$WORK/invalid-profile.yaml" <<'EOF'
schema_version: 3
profile:
  id: test.invalid
  version: "2026.12.0"
match:
  type: [test]
payloads:
  Appliance.Control.ToggleX:
    methods: [GETACK]
entities:
  - key: switch
    platform: switch
    state:
      namespace: Appliance.Control.ToggleX
      fields: { onoff: "togglex[0].onoff" }
EOF
# Expected values are computed from the sources on each run so this packaging
# contract cannot drift from the shipped engine and profile catalog.
EXPECT_ENGINE_VERSION=$(sed -n 's/^ENGINE_VERSION = "\(.*\)"/\1/p' \
    "$R/opt/custom_broker/profile_engine/constants.py")
EXPECT_PROFILE_COUNT=$(find "$R/opt/custom_broker/device_profiles" \
    -maxdepth 1 -name '*.yaml' | wc -l | tr -d ' ')
if [[ -z "$EXPECT_ENGINE_VERSION" ]]; then
    echo "could not read ENGINE_VERSION from profile_engine/constants.py" >&2
    exit 1
fi

# T-B6 packaging contract: the production image must carry the release profile
# engine version and the full profile catalog. The expected values are computed
# from the sources above on each run instead of being pinned by hand here.
docker run --rm -i --entrypoint python3 -e PYTHONPATH=/opt/custom_broker \
    -e EXPECT_ENGINE_VERSION="$EXPECT_ENGINE_VERSION" \
    -e EXPECT_PROFILE_COUNT="$EXPECT_PROFILE_COUNT" \
    "$BROKER_IMAGE" - <<'PYENGINE'
import os
import yaml
from pathlib import Path
import profile_engine
assert profile_engine.ENGINE_VERSION == os.environ["EXPECT_ENGINE_VERSION"], \
    profile_engine.ENGINE_VERSION
from profiles import get_catalog
catalog = get_catalog()
assert len(catalog.profiles) == int(os.environ["EXPECT_PROFILE_COUNT"]), \
    len(catalog.profiles)
for profile_id in (
        "meross.mss110.v4s", "meross.mss305.v4s", "meross.mss310.v4s",
        "meross.mts200.v4s", "meross.mts300.v4s", "meross.garage.v4s",
        "meross.msh300.v4s", "meross.mrs100.v4s", "meross.msl610.v4s"):
    assert profile_id in catalog.profiles, profile_id
assert profile_engine.DEFAULT_REGISTRY.get("meross.energy", "1") is not None
assert profile_engine.DEFAULT_REGISTRY.get("meross.thermostat", "1") is not None
assert profile_engine.DEFAULT_REGISTRY.get("meross.hub", "1") is not None
assert profile_engine.DEFAULT_REGISTRY.get("meross.cover", "1") is not None
assert profile_engine.DEFAULT_REGISTRY.get("meross.garage", "1") is not None
assert profile_engine.DEFAULT_REGISTRY.get("meross.light.dnd", "1") is None
mss = yaml.safe_load(Path("/opt/custom_broker/device_profiles/mss.yaml").read_text())
assert mss["behavior"][0]["name"] == "meross.energy"
legacy = yaml.safe_load(Path("/opt/custom_broker/device_profiles/mss_optional.yaml").read_text())
assert legacy["profile"]["requires_engine"] == "<2.8"
print("engine version and generic MSS: OK")
PYENGINE

# Capture lifecycle: a successful export deletes the transient session.
docker run --rm -i --entrypoint python3 -e PYTHONPATH=/opt/custom_broker "$BROKER_IMAGE" - <<'PYCAPTURE'
import tempfile
from pathlib import Path
from capture import CaptureManager

with tempfile.TemporaryDirectory() as directory:
    manager = CaptureManager(directory)
    manager.start({"uuid": "0123456789abcdef0123456789abcdef"},
                  duration_s=0, max_bytes=10_000_000)
    manager.record(
        "0123456789abcdef0123456789abcdef", "rx", "topic",
        {"header": {"namespace": "Appliance.Test", "method": "PUSH"},
         "payload": {"value": 1}})
    name, payload = manager.export_zip()
    assert name.startswith("capture-") and payload.startswith(b"PK")
    assert not list(Path(directory).glob("*/"))
    assert not (Path(directory) / "current.json").exists()
print("capture lifecycle: OK")
PYCAPTURE

# Content-to-polling policy: sensor_fast must stay periodic despite PUSH.
docker run --rm -i --entrypoint python3 -e PYTHONPATH=/opt/custom_broker "$BROKER_IMAGE" - <<'PY'
import yaml
from pathlib import Path
from profile_engine import ProfileMeta, compile_profile

data = yaml.safe_load(Path(
    "/opt/custom_broker/device_profiles/mss310.yaml").read_text())
compiled = compile_profile(ProfileMeta(
    id="meross.mss310", version="test", source="test", digest=None,
    requires_engine=None, data=data))
electricity = compiled.namespaces["Appliance.Control.Electricity"]
assert electricity.content == "sensor_fast"
assert electricity.polling.strategy == "smart"
assert electricity.polling.period_s == 5
assert electricity.polling.push is False
print("content polling: OK")
PY

# Clock tracking: sustained drift triggers exactly one active sync.
docker run --rm -i --entrypoint python3 -e PYTHONPATH=/opt/custom_broker \
    "$BROKER_IMAGE" - <<'PYCLOCK'
from clock_sync import ClockObserver, ClockPolicy

synced = []
observer = ClockObserver()
policy = ClockPolicy(tolerance_samples=3)
now = 1_700_000_000
for _ in range(3):
    observer.observe(
        "device", {"timestamp": now + 10}, now, policy,
        lambda uuid, when: synced.append((uuid, when)))
assert synced == [("device", now)], synced
print("clock sync: OK")
PYCLOCK

# Generic energy compilation is available in the production image.
docker run --rm -i --entrypoint python3 -e PYTHONPATH=/opt/custom_broker \
    "$BROKER_IMAGE" - <<'PYENERGY'
from profile_engine import ProfileMeta, compile_profile

data = {
    "schema_version": 3,
    "profile": {"id": "test.energy", "version": "1"},
    "match": {"type": ["mss310"]},
    "payloads": {
        "Appliance.Control.Electricity": {
            "methods": ["GETACK", "PUSH"], "content": "sensor_fast",
            "fields": {},
        },
    },
    "entities": [{
        "key": "power", "platform": "sensor", "channel": 0,
        "state": {
            "namespace": "Appliance.Control.Electricity",
            "fields": {"value": "power"},
        },
    }],
    "energy": {
        "source": "power",
        "total": {"key": "energy_total"},
        "today": {"key": "energy_today"},
        "hour": {"key": "energy_hour"},
    },
}
compiled = compile_profile(ProfileMeta(
    id="test.energy", version="1", source="test", digest=None,
    requires_engine=None, data=data))
assert compiled.energy is not None
print("energy compilation: OK")
PYENERGY

if docker run --rm --entrypoint python3 -v "$WORK:/tmp" "$BROKER_IMAGE" \
    /opt/custom_broker/profile_lint.py --schema \
    /opt/custom_broker/device_profiles/schema.json /tmp/invalid-profile.yaml; then
    echo "profile schema v3 accepted a namespace without content" >&2
    exit 1
fi

mkdir -p "$HA_CONFIG/custom_components" "$BROKER_DATA"
cp -a "$CLOUD_ROOT/custom_components/meross_local_cloud" \
    "$HA_CONFIG/custom_components/"
printf 'default_config:\nhomeassistant:\n  name: Test\nlogger:\n  default: warning\n  logs:\n    custom_components.meross_local_cloud: debug\n' \
    > "$HA_CONFIG/configuration.yaml"

# T-B6 packaging contract: keep panel_admin explicit instead of relying on the
# Supervisor default. The Web UI source contracts are covered by
# test_webui_styles.py in the Tests job.
grep -q '^panel_admin: true$' "$ROOT/meross_local_broker/config.yaml"
python3 - "$ROOT/meross_local_broker/rootfs/etc/nginx/ingress.conf" <<'EOF'
import sys
from pathlib import Path
nginx = Path(sys.argv[1]).read_text()
server = nginx.split("listen 2004 ssl", 1)[1]
root = server.split("location / {", 1)[1].split("}", 1)[0]
assert "allow %%whitelisted_inbound_cidr%%;" in root
assert "deny all;" in root
EOF
python3 "$ROOT/tests/docker/test_mdns_register.py"
python3 "$ROOT/tests/docker/test_schema4_engine.py"
python3 "$ROOT/tests/docker/test_profile_identity.py"

docker network create "$NET" >/dev/null 2>&1 || true
docker run -d --name "$BROKER" --network "$NET" \
    -p 127.0.0.1:2001:2001 -p 127.0.0.1:2003:2003 -p 127.0.0.1:2004:2004 \
    -v "$BROKER_DATA":/data \
    -e MEROSS_STANDALONE=1 \
    -e TZ=Europe/Paris \
    -e DEVICE_TIMEZONE=Europe/Paris \
    -e advertise=false \
    -e ADMIN_BIND=0.0.0.0 \
    -e ADMIN_PORT=2003 \
    -e ADMIN_ALLOW_CIDR=0.0.0.0/0 \
    -e TLS_SAN_EXTRA=127.0.0.1 \
    -e TLS_SAN_AUTO=0 \
    "$BROKER_IMAGE" >/dev/null

for _ in $(seq 1 60); do
    if curl -kfsS https://127.0.0.1:2004/ca.crt >/dev/null 2>&1; then
        break
    fi
    sleep 2
done
curl -kfsS https://127.0.0.1:2004/ca.crt >/dev/null

# Let nginx/API finish their startup sequence. Retrying curl for five
# seconds is too short when s6 is still bringing up the services.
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
if [[ -z "$ACCOUNT" ]]; then
    echo "admin configuration request failed" >&2
    docker logs "$BROKER" 2>&1 | tail -120 >&2
    exit 1
fi
echo "$ACCOUNT" > "$WORK/account.json"
USER_ID=$(echo "$ACCOUNT" | jq -r '.userId')
MQTT_KEY=$(echo "$ACCOUNT" | jq -r '.mqttKey')
sleep 3

# All supervised services must be up and free of error-level logs. Account
# creation restarts the broker and MQTT services, so allow s6 to settle.
healthy=0
for _ in $(seq 1 30); do
    SERVICES=$(curl -fsS http://127.0.0.1:2003/_admin_/services || true)
    healthy=1
    for name in "MQTT Service" "Local API" "Local Agent" "Web UI Proxy"; do
        echo "$SERVICES" | jq -e --arg name "$name" \
            '.[] | select(.name == $name and .status == "RUNNING")' \
            >/dev/null || healthy=0
    done
    [[ "$healthy" == "1" ]] && break
    sleep 2
done
if [[ "$healthy" != "1" ]]; then
    echo "services not healthy" >&2
    echo "$SERVICES" >&2
    docker logs "$BROKER" 2>&1 | tail -120 >&2
    exit 1
fi

# Application processes must not run as root. s6 itself stays root to supervise
# the services and create privileged resources before dropping privileges.
assert_service_user() {
    local service=$1 user=$2 pid actual expected
    pid=$(docker exec "$BROKER" s6-svstat -o pid \
        "/var/run/s6/legacy-services/$service" 2>/dev/null || true)
    if [[ -z "$pid" ]]; then
        echo "service $service has no PID" >&2
        exit 1
    fi
    actual=$(docker exec "$BROKER" sh -c \
        "awk '/^Uid:/{print \$2}' /proc/$pid/status")
    expected=$(docker exec "$BROKER" id -u "$user")
    if [[ -z "$actual" || "$actual" != "$expected" ]]; then
        echo "service $service runs as uid $actual, expected $user ($expected)" >&2
        exit 1
    fi
}
assert_service_user api meross
assert_service_user broker meross
assert_service_user mosquitto mosquitto
assert_service_user nginx www-data

# T-B6 packaging contract: Mosquitto 2.1 / go-auth 3.0 migration. Verify the
# shipped broker version, plugin payload and non-deprecated configuration.
MOSQUITTO_HELP=$(docker exec "$BROKER" mosquitto -h 2>&1 || true)
if ! grep -q 'mosquitto version 2.1.2' <<<"$MOSQUITTO_HELP"; then
    echo "unexpected mosquitto version:" >&2
    printf '%s\n' "$MOSQUITTO_HELP" >&2
    exit 1
fi
docker exec "$BROKER" test -s /etc/mosquitto/go-auth.so
docker exec "$BROKER" test -s /etc/mosquitto/mosquitto_disconnections.so
if ! docker exec "$BROKER" grep -q 'Loading plugin: /etc/mosquitto/go-auth.so' \
        /var/log/mosquitto/current; then
    echo "go-auth plugin was not loaded by Mosquitto" >&2
    exit 1
fi
docker exec "$BROKER" grep -qx 'plugin /etc/mosquitto/go-auth.so' \
    /etc/mosquitto/mosquitto.conf
docker exec "$BROKER" grep -qx \
    'plugin_opt_files_password_path /data/auth/auth.pw' \
    /etc/mosquitto/mosquitto.conf
if docker exec "$BROKER" grep -qE '^(auth_plugin |auth_opt_)' \
        /etc/mosquitto/mosquitto.conf; then
    echo "deprecated Mosquitto auth option remains in the image" >&2
    exit 1
fi

# T-B6 packaging contract: paho-mqtt 2.x. The image must ship the pinned client
# version and expose the V2 callback API used by the agent, bridge and probe.
docker exec -i "$BROKER" python3 - <<'PYCHECK'
from importlib.metadata import version
import paho.mqtt.client as mqtt

installed = version("paho-mqtt")
assert installed == "2.2.0", installed
assert mqtt.CallbackAPIVersion.VERSION2
print("paho-mqtt packaging: OK")
PYCHECK

# T-B6 packaging contract: SQLAlchemy 2.x. The image must ship the pinned
# version, keep the no-Alembic approach, and expose a usable SQLite schema.
docker exec -i -w /opt/custom_broker "$BROKER" python3 - <<'PYCHECK'
from importlib.metadata import version
import importlib.util
import sqlite3
import constants

installed = version("SQLAlchemy")
assert installed == "2.1.9", installed
assert importlib.util.find_spec("alembic") is None
conn = sqlite3.connect(constants._DB_PATH)
tables = {row[0] for row in conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table'")}
assert "users" in tables, tables
assert "alembic_version" not in tables, tables
assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] >= 1
print("sqlalchemy packaging: OK")
PYCHECK

# Diagnostic route logging must expose the topic and namespace of the
# broker's internal System.All probe.
route_log=0
for _ in $(seq 1 30); do
    if docker logs "$BROKER" 2>&1 | grep -q 'MQTT diagnostic route logging active' || \
       docker exec "$BROKER" grep -q 'MQTT diagnostic route logging active' \
           /var/log/broker/current 2>/dev/null; then
        route_log=1
        break
    fi
    sleep 1
done
if [[ "$route_log" != "1" ]]; then
    echo "MQTT diagnostic route log is missing" >&2
    docker logs "$BROKER" 2>&1 | tail -120 >&2
    exit 1
fi

# An export must never leave an active capture in the ZIP; the API auto-stops
# it even if the UI races Stop and Download.
CAPTURE_ZIP="$WORK/capture.zip"
curl -fsS -X POST http://127.0.0.1:2003/_admin_/tuning/capture/start     -H 'Content-Type: application/json' \
        -H "$XHR_HEADER"     -d '{"type":"mrs100","scope":"all"}' >/dev/null
curl -fsS http://127.0.0.1:2003/_admin_/tuning/capture/export -o "$CAPTURE_ZIP"
python3 - "$CAPTURE_ZIP" <<'PYCHECK'
import json
import sys
import zipfile
with zipfile.ZipFile(sys.argv[1]) as archive:
    metadata = json.loads(archive.read("session.json"))
assert metadata.get("stopped_at") is not None, metadata
assert metadata.get("reason") == "export", metadata
assert metadata.get("scope") == "all", metadata
PYCHECK

# Simulated MRS100: real MQTT/TLS device against the broker.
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
# The simulator publishes a calibration Config PUSH. It must reach the
# broker cache, proving device-side Config reports are persisted.
config_stored=0
for _ in $(seq 1 30); do
    if docker logs "$BROKER" 2>&1 | grep -q 'Stored roller-shutter config' ||        docker exec "$BROKER" grep -q 'Stored roller-shutter config'            /var/log/broker/current 2>/dev/null; then
        config_stored=1
        break
    fi
    sleep 1
done
if [[ "$config_stored" != "1" ]]; then
    echo "calibration Config PUSH was not persisted" >&2
    docker logs "$BROKER" 2>&1 | tail -80 >&2
    exit 1
fi

# The simulator reports a future-only timeRule. The broker must detect it and
# send a corrected System.Time payload whose first rule is active now.
time_rule=0
for _ in $(seq 1 30); do
    if grep -q '^time-rule ' "$DEVICE_LOG" 2>/dev/null; then
        time_rule=1
        break
    fi
    sleep 1
done
if [[ "$time_rule" != "1" ]]; then
    echo "broker did not send a corrected System.Time payload" >&2
    cat "$DEVICE_LOG" >&2 || true
    exit 1
fi
python3 - "$DEVICE_LOG" <<'PYCHECK'
import json
import sys
import time

line = next(
    (line for line in open(sys.argv[1], encoding="utf-8")
     if line.startswith("time-rule ")),
    None,
)
assert line is not None, "no time-rule line"
payload = json.loads(line[len("time-rule "):])
time_payload = payload["time"]
assert time_payload["timezone"] == "Europe/Paris", time_payload
rules = time_payload["timeRule"]
now = int(time.time())
assert rules[0][0] <= now, rules[0]
assert any(rule[0] > now for rule in rules), rules
assert rules == sorted(rules), rules
PYCHECK

# Source logs keep identifiers for the admin UI, while the redacted export
# still hides them.
if ! docker exec "$BROKER" grep -q '90000000000000000000000000000001'     /var/log/broker/current; then
    echo "source broker log lost the device identifier" >&2
    docker exec "$BROKER" tail -80 /var/log/broker/current >&2
    exit 1
fi
REDACTED_LOG=$(curl -fsS     'http://127.0.0.1:2003/_admin_/services/Local%20Agent/log?redacted=1')
if echo "$REDACTED_LOG" | grep -q '90000000000000000000000000000001'; then
    echo "redacted service log leaked the device identifier" >&2
    exit 1
fi

# The simulated device must receive the session replies used by newer
# Meross firmware (Bind SETACK, Clock PUSH, ConsumptionConfig PUSH).
session_reply=0
for _ in $(seq 1 30); do
    if grep -q 'session Appliance.Control.Bind SETACK CloudControl' "$DEVICE_LOG" 2>/dev/null \
        && grep -q 'session Appliance.System.Clock PUSH CloudControl' "$DEVICE_LOG" 2>/dev/null \
        && grep -q 'session Appliance.Control.ConsumptionConfig PUSH CloudControl' "$DEVICE_LOG" 2>/dev/null; then
        session_reply=1
        break
    fi
    sleep 1
done
if [[ "$session_reply" != "1" ]]; then
    echo "session warm-up replies missing" >&2
    cat "$DEVICE_LOG" >&2 || true
    exit 1
fi

# The agent must not receive the same publication through overlapping
# subscriptions: otherwise the second copy is reported as an MQTT replay.
if docker logs "$BROKER" 2>&1 | grep -q 'MQTT integrity check failed.*replay' || \
   docker exec "$BROKER" grep -q 'MQTT integrity check failed.*replay' \
       /var/log/broker/current 2>/dev/null; then
    echo "MQTT publications were delivered through overlapping subscriptions" >&2
    docker exec "$BROKER" grep 'MQTT integrity check failed.*replay' \
        /var/log/broker/current 2>/dev/null >&2 || true
    exit 1
fi

docker run -d --name "$HA" --network "container:$BROKER" \
    -v "$HA_CONFIG":/config "$HA_IMAGE" >/dev/null

HA_IP=$(docker inspect -f \
    '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$BROKER")
HA_URL="http://$HA_IP:8123"
for _ in $(seq 1 90); do
    if curl -fsS "$HA_URL/manifest.json" >/dev/null 2>&1; then
        break
    fi
    sleep 2
done
curl -fsS "$HA_URL/manifest.json" >/dev/null

if ! HA_URL="$HA_URL" BROKER_HOST=127.0.0.1 EXPECT_DEVICE=1 "$HA_PYTHON" \
    "$ROOT/tests/docker/ha_test.py"; then
    echo "E2E test failed; Home Assistant logs:" >&2
    docker logs "$HA" 2>&1 | tail -100 >&2
    echo "Broker logs:" >&2
    docker logs "$BROKER" 2>&1 | tail -60 >&2
    echo "Device simulator logs:" >&2
    cat "$DEVICE_LOG" >&2 || true
    echo "Broker devices:" >&2
    curl -fsS http://127.0.0.1:2003/_admin_/devices >&2 || true
    echo >&2
    echo "Broker events:" >&2
    curl -fsS "http://127.0.0.1:2003/_admin_/events?limit=40" >&2 || true
    echo >&2
    exit 1
fi

if docker logs "$HA" 2>&1 | grep -q "Detected blocking call.*meross_local_cloud"; then
    echo "HA detected a blocking call in the integration:" >&2
    docker logs "$HA" 2>&1 | grep -A3 "Detected blocking call.*meross_local_cloud" | head -20 >&2
    exit 1
fi

DEVICES=$(curl -fsS http://127.0.0.1:2003/_admin_/devices)
echo "$DEVICES" | grep -q '"id":"meross.mrs100.v4s"' \
    || { echo "device profile not matched: $DEVICES" >&2; exit 1; }
echo "$DEVICES" | grep -q '"onlineStatus":1' \
    || { echo "device is not online: $DEVICES" >&2; exit 1; }

# The probe's own request and response must be present in the capture,
# even when the broker agent path is not involved. The agent subscribes to
# the narrow set of topics it needs, and wildcard capture records those frames.
curl -fsS -X POST http://127.0.0.1:2003/_admin_/tuning/capture/start \
    -H 'Content-Type: application/json' \
        -H "$XHR_HEADER" \
    -d '{"type":"mrs100","scope":"wildcard"}' >/dev/null

# Raw frames bypass the profile catalog: the simulator must answer an
# arbitrary GET with an indexed payload.
RAW=$(curl -fsS -X POST \
    "http://127.0.0.1:2003/_admin_/tuning/devices/90000000000000000000000000000001/raw" \
    -H 'Content-Type: application/json' \
        -H "$XHR_HEADER" \
    -d '{"namespace":"Appliance.RollerShutter.Config","method":"GET",
         "from":"/app/1-e2e/subscribe",
         "to":"/appliance/90000000000000000000000000000001/subscribe",
         "header":{"triggerSrc":"App"},
         "payload":{"config":[{"channel":0}]},"timeout_ms":3000}')
echo "$RAW" | jq -e '.ok == true and .raw == true' >/dev/null \
    || { echo "raw frame endpoint failed: $RAW" >&2; exit 1; }

sleep 3
RAW_AGENT=$(curl -fsS -X POST \
    "http://127.0.0.1:2003/_admin_/tuning/devices/90000000000000000000000000000001/raw" \
    -H 'Content-Type: application/json' \
        -H "$XHR_HEADER" \
    -d '{"namespace":"Appliance.System.All","method":"GET",
         "from":"/_agent","timeout_ms":3000}')
echo "$RAW_AGENT" | jq -e '.ok == true and .raw == true' >/dev/null \
    || { echo "agent-origin raw frame failed: $RAW_AGENT" >&2; exit 1; }

RAW_CAPTURE="$WORK/raw-capture.zip"
curl -fsS http://127.0.0.1:2003/_admin_/tuning/capture/export -o "$RAW_CAPTURE"
python3 - "$RAW_CAPTURE" <<'PYCHECK'
import json
import sys
import zipfile
with zipfile.ZipFile(sys.argv[1]) as archive:
    frames_text = archive.read("frames.jsonl").decode()
    frames = [json.loads(line) for line in frames_text.splitlines()
              if line]
directions = {frame["dir"] for frame in frames}
assert "tx" in directions, directions
assert "app" in directions, directions
assert any(frame["namespace"] in (
    "Appliance.RollerShutter.Config", "Appliance.System.All")
    for frame in frames), frames
assert "90000000000000000000000000000001" not in frames_text
assert "/app/1/" not in frames_text
assert "/app/1-" not in frames_text
PYCHECK

# Regression for the reported incident: restart ONLY the Local Agent while
# Mosquitto keeps running. The persistent secret must be reused, the MQTT
# process must not restart, and the agent must reconnect without the
# "wrong password"/"Not authorized" loop.
AGENT_LOG=/var/log/broker/current
MQTT_PID_BEFORE=$(docker exec "$BROKER" \
    s6-svstat -o pid /var/run/s6/legacy-services/mosquitto \
    | tr -d '[:space:]')
SECRET_BEFORE=$(docker exec "$BROKER" \
    sha256sum /data/agent.secret | awk '{print $1}')
AGENT_LINES_BEFORE=$(docker exec "$BROKER" sh -c "wc -l < $AGENT_LOG")

docker exec "$BROKER" /usr/bin/s6-svc -wR -r \
    /var/run/s6/legacy-services/broker

agent_reconnected=0
for _ in $(seq 1 60); do
    if docker exec "$BROKER" sh -c \
        "tail -n +$((AGENT_LINES_BEFORE + 1)) $AGENT_LOG" \
        | grep -q 'MQTT diagnostic route logging active'; then
        agent_reconnected=1
        break
    fi
    sleep 1
done
if [[ "$agent_reconnected" != "1" ]]; then
    echo "Local Agent did not reconnect after an agent-only restart" >&2
    docker exec "$BROKER" tail -80 "$AGENT_LOG" >&2 || true
    exit 1
fi
if docker exec "$BROKER" sh -c \
    "tail -n +$((AGENT_LINES_BEFORE + 1)) $AGENT_LOG" \
    | grep -q 'Not authorized'; then
    echo "agent-only restart reproduced the authentication failure" >&2
    exit 1
fi

MQTT_PID_AFTER=$(docker exec "$BROKER" \
    s6-svstat -o pid /var/run/s6/legacy-services/mosquitto \
    | tr -d '[:space:]')
SECRET_AFTER=$(docker exec "$BROKER" \
    sha256sum /data/agent.secret | awk '{print $1}')
if [[ "$MQTT_PID_BEFORE" != "$MQTT_PID_AFTER" ]]; then
    echo "agent-only restart unexpectedly restarted MQTT Service" >&2
    exit 1
fi
if [[ "$SECRET_BEFORE" != "$SECRET_AFTER" ]]; then
    echo "agent-only restart unexpectedly rotated the secret" >&2
    exit 1
fi

# Runtime repair: deleting the secret while the container runs must recreate
# it, realign MQTT once and let the agent reconnect.
MQTT_PID_BEFORE=$(docker exec "$BROKER" \
    s6-svstat -o pid /var/run/s6/legacy-services/mosquitto \
    | tr -d '[:space:]')
AGENT_LINES_BEFORE=$(docker exec "$BROKER" sh -c "wc -l < $AGENT_LOG")
docker exec "$BROKER" rm -f /data/agent.secret
docker exec "$BROKER" /usr/bin/s6-svc -wR -r \
    /var/run/s6/legacy-services/broker

agent_reconnected=0
for _ in $(seq 1 90); do
    if docker exec "$BROKER" test -s /data/agent.secret && \
        docker exec "$BROKER" sh -c \
            "tail -n +$((AGENT_LINES_BEFORE + 1)) $AGENT_LOG" \
            | grep -q 'MQTT diagnostic route logging active'; then
        agent_reconnected=1
        break
    fi
    sleep 1
done
if [[ "$agent_reconnected" != "1" ]]; then
    echo "agent secret repair did not bring the Local Agent back" >&2
    docker exec "$BROKER" tail -80 "$AGENT_LOG" >&2 || true
    exit 1
fi
MQTT_PID_AFTER=$(docker exec "$BROKER" \
    s6-svstat -o pid /var/run/s6/legacy-services/mosquitto \
    | tr -d '[:space:]')
if [[ "$MQTT_PID_BEFORE" == "$MQTT_PID_AFTER" ]]; then
    echo "agent secret repair did not realign MQTT Service" >&2
    exit 1
fi

# Local Agent secret rotation: stop the agent, rewrite the secret/auth files,
# restart MQTT (go-auth cache) and start the agent again. The agent must
# reconnect without an authentication loop.
AGENT_LINES_BEFORE=$(docker exec "$BROKER" sh -c "wc -l < $AGENT_LOG")
ROTATE=$(curl -fsS -X POST \
    -H "$XHR_HEADER" \
    http://127.0.0.1:2003/_admin_/agent/rotate-secret)
echo "$ROTATE" | jq -e '.ok == true' >/dev/null \
    || { echo "agent secret rotation failed: $ROTATE" >&2; exit 1; }
agent_reconnected=0
for _ in $(seq 1 60); do
    if docker exec "$BROKER" sh -c \
        "tail -n +$((AGENT_LINES_BEFORE + 1)) $AGENT_LOG" \
        | grep -q 'MQTT diagnostic route logging active'; then
        agent_reconnected=1
        break
    fi
    sleep 1
done
if [[ "$agent_reconnected" != "1" ]]; then
    echo "Local Agent did not reconnect after secret rotation" >&2
    docker exec "$BROKER" tail -80 "$AGENT_LOG" >&2 || true
    exit 1
fi
if docker exec "$BROKER" sh -c \
    "tail -n +$((AGENT_LINES_BEFORE + 1)) $AGENT_LOG" \
    | grep -q 'Not authorized'; then
    echo "Local Agent secret rotation left an authentication failure" >&2
    exit 1
fi

# The Local Agent's periodic refresh thread must not write into the TLS
# socket owned by paho's network thread.
if docker exec "$BROKER" grep -Eq \
    'decryption failed or bad record mac|bad record type|record layer failure|Client broker .*disconnected: Protocol error' \
    /var/log/mosquitto/current; then
    echo "Local Agent corrupted its TLS stream" >&2
    docker exec "$BROKER" tail -80 /var/log/mosquitto/current >&2
    exit 1
fi

curl -fsS http://127.0.0.1:2003/_admin_/events?limit=20 \
    | grep -q "logged in via Meross Local API"
echo "docker e2e: OK"
