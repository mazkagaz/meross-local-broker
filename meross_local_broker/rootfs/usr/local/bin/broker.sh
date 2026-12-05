#!/usr/bin/with-contenv bashio
# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
# Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).

CONFIG_PATH=/data/options.json

pushd /opt/custom_broker >/dev/null
source /opt/utils/bashutils.sh

# Setup debug flag
DEBUG_MODE=$(get_option 'debug_mode' 'false')
if [[ $DEBUG_MODE == "true" ]]; then
  bashio::log.info "Starting broker agent with debug flag"
  debug="--debug"
else
  debug=""
fi

# MQTT message integrity: observe logs mismatches, enforce drops them.
MQTT_INTEGRITY_MODE=$(resolve_mqtt_integrity_mode)
export MQTT_INTEGRITY_MODE

# Timezone pushed to devices (Appliance.System.Time). Falls back to the Home Assistant timezone (TZ env).
DEVICE_TIMEZONE=$(get_option 'device_timezone' '')
if [[ -z "$DEVICE_TIMEZONE" ]]; then
  DEVICE_TIMEZONE="${TZ:-}"
fi
if [[ -n "$DEVICE_TIMEZONE" ]]; then
  bashio::log.info "Devices will be kept in sync with timezone ${DEVICE_TIMEZONE}"
  timezone_args=(--timezone "$DEVICE_TIMEZONE")
else
  bashio::log.warning "No timezone available (device_timezone option or TZ env): device time sync disabled"
  timezone_args=()
fi

AGENT_USERNAME="_agent"
AGENT_SECRET_FILE=/data/agent.secret
AGENT_REPAIR_MARKER=/data/.agent-secret-repair
AGENT_REPAIR_COOLDOWN=300

# The Local Agent process runs as meross; the auth files remain writable by
# meross and readable by Mosquitto's group.
install -d -o meross -g mosquitto -m 2750 /data/auth
chown meross:meross "$AGENT_SECRET_FILE" 2>/dev/null || true
chmod 600 "$AGENT_SECRET_FILE" 2>/dev/null || true

# Ensure the secret and auth files exist. cont-init normally does this before
# Mosquitto starts, so this is a cheap no-op during a normal container start.
AUTH_STATE=$(python3 - <<'PY'
import sys
from agent_secret import ensure_auth
try:
    changed = ensure_auth(
        "/data/agent.secret",
        "/data/auth/auth.pw",
        "/data/auth/auth.acl",
    )
except Exception as err:
    print("Unable to provision the Local Agent secret: %s" % err,
          file=sys.stderr)
    sys.exit(1)
print("changed" if changed else "ok")
PY
) || {
    bashio::log.error "Local Agent secret provisioning failed; refusing to start."
    exit 1
}

# If the secret had to be recreated at runtime, Mosquitto still has the old
# go-auth cache. Realign it with a controlled restart; never regenerate the
# secret on an ordinary agent restart.
if [[ "$AUTH_STATE" == "changed" ]]; then
    NOW=$(date +%s)
    LAST_REPAIR=$(cat "$AGENT_REPAIR_MARKER" 2>/dev/null || echo 0)
    if (( NOW - LAST_REPAIR >= AGENT_REPAIR_COOLDOWN )); then
        if /usr/bin/s6-svstat -o up /var/run/s6/legacy-services/mosquitto 2>/dev/null | grep -qx true; then
            bashio::log.warning "Local Agent secret repaired; restarting MQTT Service to reload go-auth."
            echo "$NOW" > "$AGENT_REPAIR_MARKER"
            if ! /usr/bin/s6-svc -wR -r /var/run/s6/legacy-services/mosquitto; then
                bashio::log.error "MQTT Service restart failed after agent secret repair."
            fi
        fi
    else
        bashio::log.error "Local Agent secret repaired again within ${AGENT_REPAIR_COOLDOWN}s; not restarting MQTT Service in a loop."
    fi
fi

# broker_agent retries its TLS connection until Mosquitto is ready. Avoid a
# raw TCP probe here: it closes before the TLS handshake and makes Mosquitto
# log "unexpected eof while reading" at every startup.
chown meross:meross "$AGENT_SECRET_FILE" 2>/dev/null || true
chmod 600 "$AGENT_SECRET_FILE" 2>/dev/null || true
exec s6-setuidgid meross python3 broker_agent.py --port 2001 --host localhost --username "$AGENT_USERNAME" --password-file "$AGENT_SECRET_FILE" --cert-ca "/data/mqtt/certs/ca.crt" "${timezone_args[@]}" $debug
