# check=skip=InvalidDefaultArgInFrom
# BUILD_FROM is always supplied by the Home Assistant builder with the
# architecture-specific base image. A default here would be wrong for multi-arch.
ARG BUILD_FROM

# ------------------------------------------------------------------------------
# Builder: compile Mosquitto, its plugins and collect Python wheels.
# ------------------------------------------------------------------------------
FROM ${BUILD_FROM} AS builder

ARG BUILD_ARCH
ARG MOSQUITTO_COMMIT=99fa50f30e325609394c324c8ff71cfbbe95d8ab
ARG GO_PLUGIN_COMMIT=2d2480add26eb4f1e7923a169e813228eb5c87eb
ARG DISCONNECTIONS_COMMIT=1bc6c80cc5d58faf35e6168c9667d7e7cd8cbc6c

SHELL ["/bin/bash", "-o", "pipefail", "-c"]
WORKDIR /usr/src

# Build dependencies are confined to this stage. Debian trixie provides Go
# 1.24, so no downloaded toolchain or checksum is needed.
RUN set -e; \
  for attempt in 1 2 3 4 5; do \
    if apt-get -o Acquire::ForceIPv4=true -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 -o Acquire::Retries=3 update; then break; fi; \
    if [ "$attempt" -eq 5 ]; then exit 1; fi; \
    echo "apt-get update failed (attempt $attempt), retrying..."; \
    sleep 10; \
  done; \
  apt-get -o Acquire::ForceIPv4=true -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 --no-install-recommends install -y \
  build-essential \
  git \
  cmake \
  pkg-config \
  libssl-dev \
  libffi-dev \
  libcjson-dev \
  libsqlite3-dev \
  python3-dev \
  python3 \
  python3-pip \
  golang-go \
  && apt-get clean \
  && rm -rf /var/lib/apt/lists/*

# Build a reproducible wheelhouse from the hash-locked requirements.
COPY rootfs/opt/custom_broker/requirements.lock /tmp/requirements.lock
RUN python3 -m pip download --dest /wheels --require-hashes \
  -r /tmp/requirements.lock \
  && rm -f /tmp/requirements.lock

# Pin every source by commit; tags are mutable.
RUN set -e; \
  git clone https://github.com/eclipse-mosquitto/mosquitto.git /tmp/mosquitto; \
  git -C /tmp/mosquitto checkout --detach "${MOSQUITTO_COMMIT}"; \
  git clone https://github.com/albertogeniola/mosquitto-disconnections-plugin.git /tmp/mosquitto-disconnections-plugin; \
  git -C /tmp/mosquitto-disconnections-plugin checkout --detach "${DISCONNECTIONS_COMMIT}"; \
  git clone https://github.com/iegomez/mosquitto-go-auth.git /tmp/mosquitto-go-auth; \
  git -C /tmp/mosquitto-go-auth checkout --detach "${GO_PLUGIN_COMMIT}"; \
  test "$(git -C /tmp/mosquitto rev-parse HEAD)" = "${MOSQUITTO_COMMIT}"; \
  test "$(git -C /tmp/mosquitto-go-auth rev-parse HEAD)" = "${GO_PLUGIN_COMMIT}"

RUN set -e; \
  mkdir -p /tmp/mosquitto/plugins/disconnections; \
  cp -R /tmp/mosquitto-disconnections-plugin/src/* /tmp/mosquitto/plugins/disconnections; \
  # The 0.0.1 plugin also uses the Mosquitto 1.x compatibility headers.
  sed -i '/#include "mosquitto_broker.h"/d; /#include "mosquitto_plugin.h"/d; /#include "mqtt_protocol.h"/d' /tmp/mosquitto/plugins/disconnections/mosquitto_disconnections.c; \
  echo "add_subdirectory(disconnections)" >> /tmp/mosquitto/plugins/CMakeLists.txt; \
  cd /tmp/mosquitto; \
  cmake . \
    -D CMAKE_BUILD_TYPE=MinSizeRel \
    -D WITH_ADNS=OFF \
    -D WITH_DOCS=OFF \
    -D WITH_TESTS=OFF \
    -D WITH_TLS_PSK=OFF \
    -D WITH_WEBSOCKETS=ON \
    -D WITH_WEBSOCKETS_BUILTIN=ON \
    -D WITH_CLIENTS=OFF \
    -D WITH_BROKER=ON \
    -D WITH_PLUGINS=ON; \
  make -j"$(nproc)"; \
  make install

RUN set -e; \
  cd /tmp/mosquitto-go-auth; \
  export GOPROXY='https://proxy.golang.org,direct'; \
  # go-auth 3.0 still includes the Mosquitto 1.x compatibility headers, which
  # emit #warning on Mosquitto 2.1. The modern <mosquitto.h> already includes
  # broker_plugin.h and defines MOSQ_AUTH_PLUGIN_VERSION.
  sed -i '/#include <mosquitto_broker.h>/d; /#include <mosquitto_plugin.h>/d' auth-plugin.c; \
  make CFLAGS="-I/usr/local/include -fPIC" LDFLAGS="-shared -Wl,-unresolved-symbols=ignore-all"

# Stage only the runtime artifacts; build tools and sources stay behind.
RUN set -e; \
  mkdir -p /out/usr/local/sbin /out/usr/local/lib /out/usr/share/mosquitto /out/etc/mosquitto; \
  cp /usr/local/sbin/mosquitto /out/usr/local/sbin/; \
  cp -a /usr/local/lib/libmosquitto*.so* /out/usr/local/lib/; \
  cp /usr/local/lib/mosquitto_disconnections.so /out/etc/mosquitto/; \
  cp /tmp/mosquitto-go-auth/pw /out/usr/share/mosquitto/pw; \
  cp /tmp/mosquitto-go-auth/go-auth.so /out/etc/mosquitto/go-auth.so; \
  chmod 755 /out/usr/local/sbin/mosquitto /out/usr/share/mosquitto/pw; \
  chmod 644 /out/etc/mosquitto/go-auth.so /out/etc/mosquitto/mosquitto_disconnections.so

# ------------------------------------------------------------------------------
# Runtime: Debian trixie, Python 3.13, no compiler toolchain.
# ------------------------------------------------------------------------------
FROM ${BUILD_FROM} AS runtime

ARG BUILD_ARCH
ENV PIP_BREAK_SYSTEM_PACKAGES=1
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
WORKDIR /

RUN set -e; \
  for attempt in 1 2 3 4 5; do \
    if apt-get -o Acquire::ForceIPv4=true -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 -o Acquire::Retries=3 update; then break; fi; \
    if [ "$attempt" -eq 5 ]; then exit 1; fi; \
    echo "apt-get update failed (attempt $attempt), retrying..."; \
    sleep 10; \
  done; \
  apt-get -o Acquire::ForceIPv4=true -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 --no-install-recommends install -y \
  bash \
  ca-certificates \
  curl \
  dbus \
  libcjson1 \
  libdbus-1-3 \
  libffi8 \
  libglib2.0-0t64 \
  libssl3t64 \
  libsqlite3-0 \
  logrotate \
  nginx \
  openssl \
  python3 \
  python3-dbus \
  python3-pip \
  python3-setuptools \
  socat \
  sqlite3 \
  && addgroup --system mosquitto \
  && adduser --system --no-create-home --disabled-login --group mosquitto \
  && addgroup --system meross \
  && adduser --system --no-create-home --disabled-login --ingroup meross meross \
  && adduser meross mosquitto \
  && adduser www-data mosquitto \
  && apt-get clean \
  && rm -rf /var/lib/apt/lists/*

COPY --from=builder /out/ /
COPY --from=builder /wheels /wheels
COPY rootfs/opt/custom_broker/requirements.lock /tmp/requirements.lock
RUN python3 -m pip install --no-index --find-links /wheels --require-hashes \
  --no-build-isolation --ignore-installed -r /tmp/requirements.lock \
  && rm -rf /wheels /tmp/requirements.lock \
  && echo /usr/local/lib > /etc/ld.so.conf.d/local.conf \
  && ldconfig

# Catch incompatible Flask dependencies before publishing an image.
RUN python3 -c 'from flask import Flask; app = Flask("build_check"); app.add_url_rule("/", view_func=lambda: "ok"); response = app.test_client().get("/"); assert response.status_code == 200 and response.data == b"ok", (response.status_code, response.data)'

COPY rootfs /
COPY --chown=mosquitto:mosquitto --chmod=0755 rootfs/etc/mosquitto/certs /etc/mosquitto/

# s6-log drops to nobody before creating its service log directory. Bake the
# directories into the image so the first service start does not race cont-init.
# The base image keeps /etc with mode 2770. mosquitto drops privileges before
# loading go-auth, so it needs traverse permission to reach the plugin.
RUN chmod o+x /etc /etc/mosquitto

# Normalize the web root. Git does not preserve directory modes, and a local
# checkout may use a restrictive umask; nginx must be able to traverse /var
# and read the UI as www-data.
RUN chmod o+x /var && chmod -R a+rX /var/www

# The API, Local Agent and nginx master run as non-root users. Debian's base
# image keeps /usr, /usr/local and /opt root-only; expose traversal and read
# access without granting write access.
RUN chmod o+x /usr /usr/local /usr/local/bin /opt \
  && chmod 755 /usr/local/bin/*.sh \
  && chmod -R a+rX /opt/custom_broker /opt/utils /etc/nginx

RUN mkdir -p /var/log/api /var/log/broker /var/log/mosquitto /var/log/nginx \
  && chown nobody:nogroup /var/log/api /var/log/broker /var/log/mosquitto /var/log/nginx \
  && chmod 02755 /var/log/api /var/log/broker /var/log/mosquitto /var/log/nginx

# Fail the local build with a clear message when the Web UI was not built.
# CI and the Builder build it first; a bare checkout does not contain it.
RUN if [ ! -f /var/www/index.html ] || [ ! -f /var/www/assets/env.js ]; then \
      echo "ERROR: Web UI missing. Build it first: cd meross_local_broker/addon_web_ui && npm ci && npm run build" >&2; \
      exit 1; \
    fi

# Exercise the real API against disposable data as well as the Flask import check.
RUN cd /opt/custom_broker && python3 -m unittest test_http_api

RUN mkdir -p /var/run/mdns/meross-mqtt && mkdir -p /var/run/mdns/meross-http-api

RUN chmod +x /usr/local/bin/*.sh

# Works in both modes: the HTTPS listener is local to the container.
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD curl -kfsS https://127.0.0.1:2004/ca.crt >/dev/null || exit 1
