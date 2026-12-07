# Building the add-on

## Local image (amd64)

The Angular Web UI is built by CI before the Docker image. A local image build
**requires the UI to be generated first**; otherwise the Dockerfile now stops
with an explicit error. Use **Node 24**, as CI does:

```bash
cd meross_local_broker/addon_web_ui
npm ci
npm run build          # output: ../rootfs/var/www
cd ../..
test -f meross_local_broker/rootfs/var/www/index.html
test -f meross_local_broker/rootfs/var/www/assets/env.js
```

Do not commit the generated `rootfs/var/www` files. The Dockerfile checks both
required files before the image is built.

```bash
docker build \
  --build-arg BUILD_ARCH=amd64 \
  --build-arg BUILD_FROM=ghcr.io/home-assistant/amd64-base-debian:trixie@sha256:2b66f602129ba806d85039dbf8f6d045c0e41dbceb0c8ed03bf03d591a4e9d80 \
  -t local/meross_local_broker meross_local_broker
```

Cross-build for arm64:

```bash
docker buildx build --platform linux/arm64 \
  --build-arg BUILD_ARCH=aarch64 \
  --build-arg BUILD_FROM=ghcr.io/home-assistant/aarch64-base-debian:trixie@sha256:fb623ddfc47d5b447b069562115b25c863e7bf4a48e545749e2301fc42f609a1 \
  -t local/meross_local_broker:arm64 meross_local_broker --load
```

The build compiles Mosquitto and its Go auth plugin; it takes time.

## Local Home Assistant add-on

Copy **the `meross_local_broker` folder** (the one with `config.yaml`) as a
direct child of `/addons/`:

```
/addons/meross_local_broker/config.yaml
/addons/meross_local_broker/Dockerfile
/addons/meross_local_broker/rootfs/...
```

Then: Settings → Add-ons → Add-on Store → ⋮ → Check for updates. The add-on
appears under Local add-ons and Supervisor builds it.

## GitHub / GHCR

1. Push the repository to GitHub with your normal Git workflow. The manifests
   already contain the final repository URLs; no placeholder configuration
   script is required.
2. GitHub → Actions: the builder workflows have `packages: write` and publish
   `ghcr.io/<user>/{arch}-meross_local_broker`.
3. GitHub → Packages → each arch image → Package settings → **Public**.
4. Add the repository URL in HA → Settings → Apps → App store → Repositories.

## Tests

The Dockerfile runs `test_http_api` as a build gate. Locally, install the
pinned requirements and run the whole suite:

```bash
python3 -m venv .venv
.venv/bin/pip install -r meross_local_broker/rootfs/opt/custom_broker/requirements_ci.txt
cd meross_local_broker/rootfs/opt/custom_broker
../../../../.venv/bin/python -m pytest -q
```

Expected: **428 passed, 1 skipped, 45 subtests passed**.

HACS cannot install add-ons; the companion
[Meross Local Cloud integration](https://github.com/mazkagaz/meross-local-cloud) is a
separate repository.
