#!/usr/bin/env bash
# Let the non-root API control supervised services through s6-svc.
# The helper runs as root from the API service before privileges are dropped.
set -u

for service_dir in /var/run/s6/legacy-services/*; do
    [ -d "$service_dir" ] || continue
    [ -d "$service_dir/supervise" ] || continue

    chgrp meross "$service_dir" "$service_dir/supervise" 2>/dev/null || true
    chmod 2750 "$service_dir" "$service_dir/supervise" 2>/dev/null || true

    if [ -d "$service_dir/event" ]; then
        chgrp meross "$service_dir/event" 2>/dev/null || true
        chmod 3730 "$service_dir/event" 2>/dev/null || true
    fi

    control="$service_dir/supervise/control"
    for _ in $(seq 1 50); do
        [ -p "$control" ] && break
        sleep 0.2
    done
    if [ -p "$control" ]; then
        chgrp meross "$control" 2>/dev/null || true
        chmod 620 "$control" 2>/dev/null || true
    fi
    chmod 644 "$service_dir/supervise/status" 2>/dev/null || true
done
