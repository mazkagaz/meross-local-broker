**English** · [Français](https://github.com/mazkagaz/meross-local-broker/blob/main/meross_local_broker/CHANGELOG.fr.md)

# Changelog

English add-on changelog. Entries before 1.10.0 remain in
[CHANGELOG.fr.md](https://github.com/mazkagaz/meross-local-broker/blob/main/meross_local_broker/CHANGELOG.fr.md).

## 1.10.0 — Debian trixie, non-root runtime and Setup rotation

### Platform

- image based on **Debian trixie 13.8** and **Python 3.13.5**;
- **multi-stage build**: compilers, sources and Go stay in the builder; the
  runtime image no longer carries the build toolchain and drops from about
  1.76 GB to 305 MB;
- base-image digests and the Mosquitto, go-auth and disconnections commits are
  pinned; Go is provided by trixie;
- `dbus-python` replaced by Debian `python3-dbus`; unused `asyncio-mqtt`
  removed.

### Runtime security

- API and Local Agent run as `meross`;
- nginx master and workers run as `www-data`;
- Mosquitto runs as `mosquitto`;
- s6 remains the root supervisor and prepares resources before dropping
  privileges;
- go-auth files moved to `/data/auth`, readable by the `mosquitto` group; the
  non-root API can regenerate them;
- ownership of `/data`, the database, the agent secret, captures and profile
  overrides is aligned with `meross` at startup.

### Logging

- native Mosquitto timestamps enabled by removing the final
  `log_timestamp false`; the package default format is kept.

### Web UI

- the **Rotate Local Agent secret** button moved from Home to the **Local
  Agent** card on the Setup page; it remains hidden in the guided wizard.

### Tests

- functional checks for the effective UID of all four services;
- CI: **427 passed, 52 subtests**, coverage **83.49%**; Docker E2E, Supervisor,
  Standalone and amd64/aarch64 builds passed.

The `_agent` ACL is unchanged; ACL reduction and timestamped Mosquitto log
investigation are tracked separately.
