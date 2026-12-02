# check=skip=InvalidDefaultArgInFrom
# BUILD_FROM is always supplied by the Home Assistant builder with the
# architecture-specific base image. A default here would be wrong for multi-arch.
ARG BUILD_FROM
FROM $BUILD_FROM

# Build arguments
ARG BUILD_ARCH

# Versions
ENV HIVEMQ='b2043e7fcbd5897a3799869d42c6202122221fbc' \
  MOSQUITTO='2.1.2' \
  MOSQUITTO_GO_COMMIT='3.0.0' \
  MOSQUTTO_DISCONNECT='0.0.1' \
  GOVERSION=1.24.3 \
  PIP_BREAK_SYSTEM_PACKAGES=1

# Set shell
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# Set workdir
WORKDIR /usr/src

# Install base dependencies. GitHub runners occasionally fail to resolve
# deb.debian.org; retry instead of silently falling back to stale indexes.
# hadolint ignore=DL3003
RUN set -e; \
  for attempt in 1 2 3 4 5; do \
    if apt-get -o Acquire::Retries=3 update; then break; fi; \
    if [ "$attempt" -eq 5 ]; then exit 1; fi; \
    echo "apt-get update failed (attempt $attempt), retrying..."; \
    sleep 10; \
  done; \
  apt-get --no-install-recommends install -y \
  build-essential \
  git \
  cmake \
  pkg-config \
  libssl-dev \
  libffi-dev \
  libcjson-dev \
  libsqlite3-dev \
  python3-dev \
  dbus \
  bash \
  sqlite3 \
  curl \
  socat \
  openssl \
  python3 \
  python3-setuptools \
  python3-pip \
  nginx \
  xsltproc \
  logrotate \
  libglib2.0-0 \
  libglib2.0-dev \
  libdbus-1-dev \
  && pip3 install --retries 5 --timeout 60 wheel

# Setup GO source # export GOARM=7 ;
RUN mkdir -p /tmp/go \
  && export GOOS=linux \
  && if [ "${BUILD_ARCH}" = "armhf" ]; then \
    export GOBIN_GOARCH=armv6l ; \
    export GOARCH=arm ; \
    export GOARM=6 ; \
    ln -s /lib/ld-linux.so.3 /lib/ld-linux-armhf.so.3 ; \
  elif [ "${BUILD_ARCH}" = "armv7" ]; then \
    export GOBIN_GOARCH=armv6l ; \
    export GOARCH=arm ; \
    export GOARM=7 ; \
  elif [ "${BUILD_ARCH}" = "aarch64" ]; then \
    export GOBIN_GOARCH=arm64 ; \
    export GOARCH=arm64 ; \
  elif [ "${BUILD_ARCH}" = "i386" ]; then \
    export GOBIN_GOARCH=386 ; \
    export GOARCH=386 ; \
  elif [ "${BUILD_ARCH}" = "amd64" ]; then \
    export GOBIN_GOARCH=amd64 ; \
    export GOARCH=amd64 ; \
  else \
    echo 'NOT VALID BUILD'; exit 1; \
  fi \
  && curl https://dl.google.com/go/go${GOVERSION}.${GOOS}-${GOBIN_GOARCH}.tar.gz --output /tmp/go/go.tar.gz \
  && tar -C /usr/local -xzf /tmp/go/go.tar.gz \
  && export PATH=$PATH:/usr/local/go/bin \
  && git clone --branch "v${MOSQUITTO}" --depth=1 https://github.com/eclipse/mosquitto.git /tmp/mosquitto \
  && git clone --branch "v${MOSQUTTO_DISCONNECT}" --depth=1 https://github.com/albertogeniola/mosquitto-disconnections-plugin.git /tmp/mosquitto-disconnections-plugin \
  && mkdir -p /tmp/mosquitto/plugins/disconnections \
  && cp -R /tmp/mosquitto-disconnections-plugin/src/* /tmp/mosquitto/plugins/disconnections \
  # The 0.0.1 plugin also uses the Mosquitto 1.x compatibility headers.
  && sed -i '/#include "mosquitto_broker.h"/d; /#include "mosquitto_plugin.h"/d; /#include "mqtt_protocol.h"/d' /tmp/mosquitto/plugins/disconnections/mosquitto_disconnections.c \
  && echo "add_subdirectory(disconnections)" >> /tmp/mosquitto/plugins/CMakeLists.txt \
  && cd /tmp/mosquitto \
  && cmake . \
  -D CMAKE_BUILD_TYPE=MinSizeRel \
  -D WITH_ADNS=OFF \
  -D WITH_DOCS=OFF \
  -D WITH_TESTS=OFF \
  -D WITH_TLS_PSK=OFF \
  -D WITH_WEBSOCKETS=ON \
  -D WITH_WEBSOCKETS_BUILTIN=ON \
  -D WITH_CLIENTS=OFF \
  -D WITH_BROKER=ON \
  -D WITH_PLUGINS=ON \
  && make install \
  && mkdir -p /usr/share/mosquitto /etc/mosquitto \
  && cp /usr/local/lib/mosquitto_disconnections.so /etc/mosquitto/mosquitto_disconnections.so \
  && cd /tmp \
  && git clone --depth 1 --branch "${MOSQUITTO_GO_COMMIT}" \
  https://github.com/iegomez/mosquitto-go-auth.git \
  && export GOPROXY='https://proxy.golang.org,direct' \
  && cd mosquitto-go-auth \
  # go-auth 3.0 still includes the Mosquitto 1.x compatibility headers, which
  # emit #warning on Mosquitto 2.1. The modern <mosquitto.h> already includes
  # broker_plugin.h and defines MOSQ_AUTH_PLUGIN_VERSION.
  && sed -i '/#include <mosquitto_broker.h>/d; /#include <mosquitto_plugin.h>/d' auth-plugin.c \
  && make CFLAGS="-I/usr/local/include -fPIC" LDFLAGS="-shared -Wl,-unresolved-symbols=ignore-all" \
  && cp /tmp/mosquitto-go-auth/pw /usr/share/mosquitto/pw \
  && cp /tmp/mosquitto-go-auth/go-auth.so /usr/share/mosquitto/go-auth.so \
  && mkdir -p /etc/mosquitto \
  && cp /tmp/mosquitto-go-auth/go-auth.so /etc/mosquitto/go-auth.so \
  && chmod 644 /etc/mosquitto/go-auth.so \
  && chmod +x /usr/share/mosquitto/pw \
  && addgroup --system mosquitto \
  && adduser --system --no-create-home --disabled-login --group mosquitto \
  && apt-get clean \
  && rm -fr \
  /etc/nginx \
  /opt/mosquitto.conf \
  /opt/acl \
  /tmp/*

# Copy the requirements.txt file and install the listed packages
COPY rootfs/opt/custom_broker/requirements.txt requirements.txt
RUN pip3 install --retries 5 --timeout 60 -r requirements.txt

# Catch incompatible Flask dependencies before publishing an image.
RUN python3 -c 'from flask import Flask; app = Flask("build_check"); app.add_url_rule("/", view_func=lambda: "ok"); response = app.test_client().get("/"); assert response.status_code == 200 and response.data == b"ok", (response.status_code, response.data)'

WORKDIR /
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
