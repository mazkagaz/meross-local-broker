# Meross Local Suite — history of important changes

**English** · [Français](PROJECT-HISTORY.md)

**Last verified:** 2026-12-06.

**Scope:** the three repositories `meross-local-broker`,
`meross-local-cloud` and `meross-local-pairer`.

## Method and limits

This synthesis is based on:

- commits and tags in the three repositories;
- the broker, cloud and pairer changelogs;
- `docs/ROADMAP.md`, `docs/SUPPORT.md` and the architecture documents;
- GitHub releases.

The three repositories were initialized on **2026-11-15**. History before that
date is not covered. Dates below are tag or reference-commit dates. Not every
intermediate version is listed: this document keeps the structural milestones,
not every patch.

**Verification on 2026-12-06:** the milestone table dates were cross-checked
against Git tag dates. The HACS, F-Droid and capture milestones also come from
project memory and release documents.

## At a glance

In three weeks, the project went from a local fork to a complete stack:

1. **local pairing** of a Meross device;
2. local **MQTT/TLS broker** with an HTTPS API and administration;
3. **Home Assistant integration** driven by a signed profile catalog;
4. generic **telemetry**: polling, clock and energy;
5. **industrialization**: standalone Docker, CI, releases, documentation and
   hardware validation.

The core architecture has been stable since cloud **3.0.0**: the broker serves
profiles, the integration creates entities, and the pairer only handles initial
pairing. Later work mainly focused on device coverage, telemetry, security and
reliability.

## Timeline

### 2026-11-15 — local fork and rename

- Initialization of the three repositories.
- Rename to **Meross Local Broker**, **Meross Local Cloud** and
  **Meross Local Pairer**.
- First local pairing without a Meross account.
- Initial **MRS100** support.
- Pairer **1.0.0**: first stable version, pairing to a local MQTT broker,
  removal of the `checkview` dependency, F-Droid preparation.
- Cloud: fork baseline, local setup form and mDNS flow fix.

### 2026-11-16 to 11-19 — first stable local stack

- **Pairer 2.0.0** (2026-11-16): mainstream local-only release; Wi-Fi AP and
  Bluetooth LE pairing, HTTPS 2004, MQTT/TLS 2001, pinned certificate, mDNS
  discovery, removal of the useless MFA field.
- **Cloud 2.0.0** (2026-11-18): HTTPS and local CA mandatory; certificate
  bypass options removed.
- **Broker 1.0.0** (2026-11-19): first stable version; HTTPS 2004 for the LAN,
  2003 reserved for ingress, pinned local CA, reduced option surface.

This is the foundation of the “no Meross account, no Meross cloud” model.

### 2026-11-20 to 11-22 — move to profiles

- Cloud **2.5.0-beta.1**, then **3.0.0-beta.1 to beta.4**: profile backend
  validation.
- **2026-11-20**: `profile_entities_only` is accepted after functional checks;
  MRS100 tuning is explicitly deferred to the end.
- **Cloud 3.0.0** (2026-11-21): removal of `meross_iot`, the legacy manager and
  patches; all entities come from the broker profile catalog. `paho-mqtt`
  becomes the only runtime dependency.
- **Broker 1.3.0** (2026-11-21): complete D2b catalog, 19 profiles; power
  strips, sensors, garage doors, purifier, sprinkler, energy meters,
  thermostats, etc.
- **Cloud 3.1.0** (2026-11-21): D2b catalog on the integration side (profile
  engine 2.4), dynamic channels, `state.select`, `on_values`, subdevices.
- **Broker 1.4.0** (2026-11-22): profile engine shared with the integration,
  tuning API, tuning page, capture, simulation and typed commands.
- **Cloud 3.2.x**: `slider`/`box` mode for `number` entities, cover stability,
  state persistence.
- **Cloud 4.0.0** (2026-11-22): domain change from `meross_cloud` to
  `meross_local_cloud`, config-entry migration.
- Pairer 2.1.0: update check and unified visual identity.
- **F-Droid** (2026-11-21): pairer merge request `!58475` is closed by the
  reviewer — template not followed and repository maintained for less than
  three months. Resubmission is planned after **2027-02-15**.

This is the major architectural shift: the profile becomes the source of truth
for entities, instead of device-specific code.

### 2026-11-23 to 11-28 — hardening and Docker

- Cloud **4.0.3**: redacted diagnostics (`user_email`, `user_id`).
- Cloud **4.0.4** (2026-11-26): **Home Assistant Container** support, manual
  form with prefilled ports, paho loading fix.
- Cloud **4.0.6 / 4.0.7**: MSL610, color temperature, reliable brightness and
  color; cover movement persistence.
- Cloud **4.0.8** (2026-11-28): non-blocking warning on a CA change,
  compatibility with older HA registry APIs, transport and lifecycle fixes.
- Broker **1.5.0** (2026-11-26): **standalone Docker** mode without Supervisor,
  configurable admin, `deploy/` bundle, healthcheck.
- Broker **1.6.0** (2026-11-26): Angular 22.3 Web UI, 0 npm vulnerabilities.
- Broker **1.6.1 to 1.6.3**: MSL610 and MSS110 profiles, MQTT fixes.
- Broker **1.7.0** (2026-11-29): MQTT security, redaction, sanitized capture,
  admin auth through nginx, MSS110 validated on firmware 2.2.4, MSS310 fixes.
- Pairer **2.2.0**: Android 7.0 minimum, modernized navigation and Gradle.
- Pairer **2.3.0** (2026-11-28): HTTPS mandatory, mDNS broker confirmation with
  fingerprint, AES-256-GCM and Keystore, strict credential validation.
- **HACS** (2026-11-26): the default-listing PR
  [hacs/default#14768](https://github.com/hacs/default/pull/14768) is merged;
  the integration becomes discoverable without a custom repository.

### 2026-11-29 to 12-02 — MRS100 validation and security

- Cloud **4.0.9** (2026-11-30): MRS100 backlight, level 1–100, movement,
  target and `stoppedBy`.
- Pairer **2.4.0** (2026-11-29): Java 17, OkHttp 5, real Wi-Fi and BLE
  validation.
- Pairer **2.5.0** (2026-11-29): biometric lock, Keystore session key,
  multi-BSSID Wi-Fi security.
- Pairer **2.5.1** (2026-12-02): robustness fixes.
- **Captures** (2026-11-30): decision to keep the accepted legacy UUID
  history, but pseudonymize future captures.
- Broker **1.8.0** (2026-12-02): paho-mqtt 2.2.0, SQLAlchemy 2.1.9,
  Mosquitto 2.1.2, go-auth 3.0.0, Node 24.
- Broker **1.7.x**: series of MRS100, MSS310, profile and UI fixes.

### 2026-12-03 to 12-06 — telemetry and reliability

- **Broker 1.9.0** (2026-12-03): profile schema **v3**, mandatory `content`,
  polling policy, clock tracking, generic total/day/hour energy, persistence,
  **MSS305** profile.
- **Cloud 4.1.0** (2026-12-03): profile telemetry, MSS305, clock diagnostics,
  persistent energy.
- **Broker 1.9.1 / Cloud 4.1.1** (2026-12-03): `sensor_fast` at 5 s.
- **Broker 1.9.2** (2026-12-04): active time rules and resynchronization.
- **Broker 1.9.3** (2026-12-05): persistent Local Agent secret and rotation.
- **Broker 1.10.0** (2026-12-05): Debian trixie, Python 3.13, non-root runtime,
  smaller multi-stage image, rotation in Configuration.
- **Broker 1.10.1** (2026-12-05): complete log downloads.
- **MSS305 validated on hardware** (2026-12-04, firmware 8.3.15).
- **Broker 1.10.2** (2026-12-05): Local Agent TLS serialization fix
  (`loop_start()`, paho thread supervision), validated for 54 minutes without
  an `_agent` drop.
- **Cloud 4.1.2** (2026-12-06): automatic profile-backend retry after a HAOS
  startup where the broker is not ready yet.
- **First external contribution** (2026-12-06): cloud PR
  [#98](https://github.com/mazkagaz/meross-local-cloud/pull/98) by
  `jamesyshd19-cmyk` is merged; it closes good first issue
  [#92](https://github.com/mazkagaz/meross-local-cloud/issues/92) and documents
  removing/re-adding a Home Assistant entry.
- Docs: generated compatibility tables, support catalog, HACS pages,
  contributor path, good first issues.
- **EM06P / Refoss**: research dossier outside the repository, documentation
  only; no support and no code.

## Structural decisions

### 1. Complete local stack

Three components, one chain:

- the **pairer** associates the device with the local broker;
- the **broker** carries MQTT/TLS, the HTTPS API, profiles and administration;
- the **integration** carries the Home Assistant entities.

No Meross account or Meross cloud service is required for daily operation.

### 2. Profiles as the source of truth

Since cloud 3.0.0, a device without a profile creates no entities: an explicit
repair issue is raised. The catalog is signed, versioned and shared between the
broker and the integration. The profile engine is pinned and compared in CI.

### 3. Generic telemetry

Schema v3 requires `content` for each namespace. Polling is derived from
content (`sensor_fast` 5 s, `sensor_slow`/`history` 300 s, `control`/`state`
driven by PUSH). Clock and energy are handled generically, with persistence
keyed by stable identity.

### 4. Local security

- HTTPS 2004 and MQTT/TLS 2001;
- local CA pinned by the integration and the pairer;
- broker admin restricted to ingress or a local loopback;
- non-root services, modernized Mosquitto/go-auth;
- log and diagnostic redaction;
- Local Agent on a dedicated network thread since 1.10.2.

### 5. Two installation modes

- Home Assistant OS / Supervised add-on;
- standalone Docker broker for Home Assistant Container, with local admin and
  fixed MQTT/HTTPS ports.

### 6. Validation and releases

- shipped profile ≠ hardware validation;
- support matrix kept separate from the catalog;
- unit, functional and Docker/Supervisor E2E tests, coverage gate;
- automatic GitHub releases on tag;
- EN/FR user documentation, technical documentation in French.

## Version milestones

| Date       | Broker | Cloud  | Pairer        | Milestone                               |
| ---------- | ------ | ------ | ------------- | --------------------------------------- |
| 2026-11-15 | alpha  | 1.3.13 | 1.0.0         | local fork, rename, MRS100              |
| 2026-11-16 | —      | —      | 2.0.0         | local-only pairer, Wi-Fi/BLE            |
| 2026-11-18 | —      | 2.0.0  | —             | HTTPS/CA mandatory                      |
| 2026-11-19 | 1.0.0  | —      | —             | first stable broker                     |
| 2026-11-21 | 1.3.0  | 3.0.0  | 2.1.0         | profiles mandatory, D2b catalog         |
| 2026-11-22 | 1.4.0  | 4.0.0  | —             | shared engine, tuning, HA domain        |
| 2026-11-26 | 1.5.0  | 4.0.4  | —             | standalone Docker, HA Container         |
| 2026-11-28 | —      | 4.0.8  | 2.3.0         | CA warning, encrypted pairer            |
| 2026-11-29 | 1.7.0  | —      | 2.4.0 / 2.5.0 | MQTT security, MSS110, biometrics       |
| 2026-11-30 | —      | 4.0.9  | —             | MRS100 backlight/movement               |
| 2026-12-02 | 1.8.0  | —      | 2.5.1         | paho 2, Mosquitto 2.1, pairer hardening |
| 2026-12-03 | 1.9.0  | 4.1.0  | —             | schema v3, telemetry, MSS305            |
| 2026-12-05 | 1.10.2 | —      | —             | non-root, logs, TLS fix                 |
| 2026-12-06 | —      | 4.1.2  | —             | recovery after HAOS restart             |

## Status at 2026-12-06

| Component           | Version    |
| ------------------- | ---------- |
| Meross Local Broker | **1.10.2** |
| Meross Local Cloud  | **4.1.2**  |
| Meross Local Pairer | **2.5.1**  |

Hardware support:

- **MRS100**: reference device, validated;
- **MSS110**: validated on firmware 2.2.4;
- **MSL610**: validated;
- **MSS305**: validated on firmware 8.3.15;
- **MSS310**: in progress, real consumption capture and hardware confirmation
  still pending;
- **MSS510X / MSG100**: community feedback, not reproduced internally;
- **other families**: profiles shipped, hardware validation not done.

The broker catalog contains **21 profiles**. The support matrix and the catalog
are generated and checked in CI.

## Open points

- MSS310 hardware validation (#45);
- EM06P/Refoss: documentation only, no support decision;
- HACS: verify feed and marketplace icon propagation;
- F-Droid: resubmit after 2027-02-15;
- CI-5: reduce CI preparation costs;
- UX-1: MQTT mismatch counter and observation period before
  `mqtt_integrity_enforce`.

## Main sources

- Broker: `meross_local_broker/CHANGELOG.md` and `.fr.md`, tags `v1.0.0` to
  `v1.10.2`, `docs/ROADMAP.md`, `docs/SUPPORT.md`.
- Cloud: `CHANGELOG.md`, tags `v1.3.13` to `v4.1.2`.
- Pairer: `CHANGELOG.md`, tags `v0.1.0` to `v2.5.1`.
- Documentation: `docs/architecture`, `docs/design/PROFILE-TELEMETRY.md`,
  `docs/operations/RELEASING.md`, `docs/testing`.

This document is a synthesis: each repository changelog remains the exhaustive
version-by-version reference.
