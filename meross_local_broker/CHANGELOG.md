**English** · [Français](https://github.com/mazkagaz/meross-local-broker/blob/main/meross_local_broker/CHANGELOG.fr.md)

# Changelog

English add-on changelog. Entries before 1.10.0 remain in
[CHANGELOG.fr.md](https://github.com/mazkagaz/meross-local-broker/blob/main/meross_local_broker/CHANGELOG.fr.md).

## 2.5.0 — session token lifecycle, profile version fixes and CI hardening

### Session token lifecycle

- extend the session token absolute TTL from 30 to **180 days** (the 7-day idle TTL and the 1-hour touch interval are unchanged);
- add `POST /v1/Auth/session` (authenticated) returning `session_expires_at` and `session_idle_expires_at` in ISO 8601 UTC so the integration can alert before expiry;
- add `POST /_admin_/auth/revokeAll` (admin) to revoke every session token of the local account at once, and log a `USER_TOKENS_REVOKED` event;
- make the token lookup read-only and add a bulk-delete helper backing the revocation.

### Web UI

- add a **« Revoke all sessions »** button on the account page (agent maintenance card) with a confirmation dialog; it calls `POST /_admin_/auth/revokeAll` and warns that the integration and the pairer must log in again.

### Profile

- correct the `mss425f` / `meross.mss.v4s` profile version anomalies and enforce the `YYYY.MM.rev` version format.

### CI and tooling

- reactivate the dormant E2E check blocks and guard the Docker heredocs;
- make the support summary generator report an empty device summary and restore its executable mode;
- support fork pull requests in CI (stale `base.sha` and missing Docker Hub secret).

### Compatibility

- session tokens now live up to **180 days** instead of 30; the 7-day idle expiry is unchanged;
- `POST /v1/Auth/session` is consumed by integration **5.5.0** for the expiry alert; older integrations are unaffected;
- recommended pairing: broker **2.5.0** with integration **5.5.0**.

## 2.4.0 — profile engine 3.4.0, optional modules and mss.v4s

### Profile

- add the generic `meross.mss.v4s` profile version `2027.1.0` for `mss`, `mss2` and `mss3` devices;
- require `Appliance.Control.ToggleX`, expose the switch on channel 0 and keep `meross.toggle@3` required;
- make `meross.energy@3` optional: power, voltage, current and consumption are exposed only when `Appliance.Control.Electricity` is present;
- keep exact profiles matched before the generic profile and keep the schema 3 `mss`, `mss.optional`, `mss305`, `mss310`, `mss110` and `mss5` profiles unchanged.

### Profile engine

- sync the shared engine on profile engine **3.4.0**;
- support schema 4 optional modules declared in the profile (`optional: true` on a template-bound module);
- activate an optional module only when all its capability groups select a candidate; unknown abilities keep the optimistic selection;
- reserve and consume identities of inactive optional modules, omit them from `compiled.modules` and `module_behaviors`, and skip derived energy;
- reject optional modules on builders or legacy mono-capability modules and require `requires_engine >=3.4.0` whenever the key is present;
- keep `ProfileCompiler` cache entries distinct for unknown abilities (`None`) and an explicit empty ability set.

### Tests

- add optional-module compiler, parity, lint and Docker runtime coverage;
- add `meross.mss.v4s` catalog, matching, compiler and broker/integration parity coverage with and without Electricity;
- keep existing profiles and entity identities unchanged.

### Compatibility

- engine 3.3 and earlier reject profiles that use the `optional` key and skip `meross.mss.v4s` through `requires_engine >=3.4.0`, keeping the schema 3 fallback;
- existing schema 3 and schema 4 profiles compile unchanged;
- cloud integration `5.4.0` carries the same engine and the `meross.mss.v4s` coverage;
- recommended pairing: broker **2.4.0** with cloud integration **5.4.0**.

## 2.3.2 — MSS425f power strip profile

### Profile

- add `meross.mss425f` profile version `2026.12.18.1` for the MSS425f power strip;
- expose six named switches: `Master` on channel 0, `Outlet 1`–`Outlet 4` on channels 1–4, and `USB` on channel 5;
- keep `Appliance.Control.ToggleX` PUSH-only with no `GET`/`GETACK`, because ToggleX GET resets the device;
- send ToggleX SET as an object without a root `channel` or list;
- keep the legacy `meross.mss425` profile unchanged.

### Compatibility

- compatible with existing integrations using the schema 3 profile engine;
- no entity identity or profile change for other devices;
- cloud integration `5.3.3` adds the MSS425f profile coverage fixtures and tests.

## 2.3.1 — MXSH0 light capacity 5 and fallback

### Profile

- bump `meross.msxh0` to profile version `2026.12.2`;
- use native `capacity: 5` with `luminance: $brightness` for RGB when brightness is known;
- add `set_rgb_fallback` with `capacity: 1` when brightness is unknown;
- keep `set_brightness`, `turn_on` and `turn_off` unchanged;
- add sanitized real-frame regression fixtures and MXSH0 capture tests.

### Compatibility

- update the cloud integration before deploying this profile;
- older integrations using the new profile can raise `UnknownToken` when the MXSH0 state brightness is unknown;
- no tank or water-level entity is added.

## 2.3.0 — profile engine 3.3.0 and correction-plan alignment

### Profile engine

- derive entity identity from the frozen identity only, independent of profile
  and module;
- publish complete module and capability manifests with entity defaults;
- make contract hashes reproducible from the published manifest;
- validate generated manifests against the JSON schemas;
- validate module and capability options, priorities and ties;
- route builder and energy entities through `EntityPlan` and reject collisions;
- enforce `min_engine`, orphan identities, `raw` identities and linked
  platform checks;
- apply namespace exceptions, module quirks, firmware runtime filtering and
  module activation;
- reject unknown `schema_version`, missing or invalid `requires_engine`, and
  unknown consumed namespaces.

### Tests

- include `uid` in broker and integration parity comparisons;
- add meta tests preventing the return of `uid` masking;
- keep schema 3 fallback coverage.

### Scope

- no generic family profile is shipped;
- no profile migration is performed;
- H3/H4 remain out of scope;
- the profile review is tracked separately as PROF-1..PROF-4.

### Compatibility

- existing schema 3 profiles remain supported;
- schema 4 profiles require the matching engine;
- no Home Assistant entity identity change is expected from this release.

## 2.2.2 — schema 4 profile preview fix

- load the schema 4 validator in the tuning preview and import path;
- allow MRS100 schema 4 overrides to be validated before activation;
- no production profile is activated in this patch.

## 2.2.1 — M3.1 preparation fixes

- allow schema 4 family builders to compile without an ability set, so tuning
  and diagnostics see the declared entities;
- make local profile overrides win over bundled profiles at the same match
  tier;
- no production profile is activated in this patch.

## 2.2.0 — schema 4 family pilot: light, cover and dormant modules

### Profile engine

- sync the shared engine with integration **5.2.0** and engine **3.2.0**;
- add schema 4 multi-source state, movement, dependent commands, runtime modules and subdevices;
- add light, cover, thermostat, garage and hub capabilities and entity modules;
- publish the exact **MSL610** schema 4 profile;
- keep MRS100, thermostat, garage and hub profiles in fixtures only;
- keep schema 3 profiles and generic profiles as the fallback.

### Compatibility

- integration **5.2.0** activates the MSL610 schema 4 profile;
- integration **5.1.0** skips the M3 profiles and continues on schema 3;
- MSS, light and family entity keys, platforms, channels, classifiers and `unique_id` values are unchanged;
- no data migration is required.

### Tests

- broker suite: **490 passed, 1 skipped, 50 subtests**;
- schema 3/schema 4 parity for all six M3 family fixtures;
- Docker E2E, Supervisor, Standalone, Image, Web UI, Docs and Quality CI green.

## 2.1.0 — schema 4 MSS energy pilot

### Profile engine

- sync the shared engine with integration **5.1.0** and engine **3.1.0**;
- add `meross.cap.energy.electricity`, `electricityx`, `consumptionx` and `consumptionh`;
- add the `meross.energy` entity module with power, voltage, current, consumption and derived energy outputs;
- add the exact schema 4 profiles `meross.mss310.v4`, `meross.mss305.v4` and `meross.mss110.v4`;
- keep schema 3 profiles in the catalog as the fallback for older integrations and rollback;
- select v4 profiles through `match.priority`; the generic `mss` profile remains on schema 3.

### Compatibility

- integration **5.1.0** activates the v4 MSS profiles;
- integration **5.0.0** skips them and continues on schema 3;
- MSS110 is switch-only because its capture has no `Electricity`; MSS305 has no consumption entity;
- MSS entity keys, platforms, channels, classifiers and `unique_id` values are unchanged;
- no data migration is required.

### Tests

- broker suite: **488 passed, 1 skipped, 49 subtests**;
- schema 3/schema 4 EntitySpec parity for MSS110, MSS305 and MSS310;
- Docker E2E, Supervisor, Standalone, Image, Web UI, Docs and Quality CI green.

## 2.0.0 — schema 4 socle: shared capabilities, engine 3.0 and manifest

### Profile engine

- sync the shared engine with integration **5.0.0**;
- add the schema 4 capability registry and `meross.cap.onoff.togglex`;
- add the entity-module registry and the `meross.toggle` pilot;
- add the schema 4 pilot compiler and engine 3.0 dispatch;
- load schema 4 profiles from the catalog and serve the generated engine manifest.

### Compatibility

- schema 3 profiles keep their existing compiler, entities and `unique_id` values;
- no production schema 4 profile is activated in this release;
- integration **5.0.0** is recommended; integration **4.1.7** remains compatible in schema 3 mode;
- no data migration is required; updating the add-on is enough;
- broker 2.0 serves schema 3 and schema 4 catalogs.

### Tests

- broker suite: **481 passed, 1 skipped, 46 subtests**;
- Docker E2E, Supervisor, Standalone, Image, Web UI, Docs and Quality CI green;
- schema 4 engine functional test included in Docker E2E.

## 1.10.9 — cover and garage modules, update-notification fix

### Profile engine

- sync the shared profile engine with the integration 4.1.7 line;
- add the dormant `meross.cover` and `meross.garage` behavior modules;
- remove the unfinished `meross.light.dnd` module;
- carry the directional integration-update detection: legacy profiles such as
  `mss_optional` no longer request an integration update.

### Compatibility

- no production profile activates the new modules; device behavior is unchanged;
- integration **4.1.7** is recommended; integration **4.1.6** remains compatible;
- no data migration is required; updating the add-on is enough.

### Tests

- broker suite: **468 passed, 1 skipped, 46 subtests**;
- engine parity with the integration: **8 passed, 30 subtests**;
- Docker E2E, Supervisor, Standalone, Image, Web UI, Docs and Quality CI green.

## 1.10.8 — generic MSS energy and mss.optional retirement

### Device profile

- the generic `meross.mss` profile now uses the **`meross.energy`** module;
- optional power, voltage, current, consumption and derived energy entities
  are exposed only when `Appliance.Control.Electricity` is advertised;
- without Electricity, `mss` still exposes only the switch;
- exact `mss305` and `mss310` profiles remain unchanged and higher priority.

### Migration

- `meross.mss.optional` is now legacy-only with `requires_engine: "<2.8"`;
- integrations running engine **2.8+** ignore it and use `meross.mss`;
- existing MSS entities keep the same Home Assistant `unique_id` because their
  platform, channel and historical classifiers are unchanged; only optional
  energy entities may be added;
- no data migration is performed by the broker.

### Compatibility

- integration **4.1.5 or newer** is recommended;
- broker **1.10.7** remains compatible with existing profiles;
- no other profile or catalog behavior change.

### Tests

- broker suite: **459 passed, 1 skipped, 46 subtests**;
- profile lint and engine parity: OK;
- Docker E2E, Supervisor, Standalone, Image, Web UI, Docs and Quality CI green.

## 1.10.7 — controlled hub discovery

### Hub module

- add the built-in **`meross.hub@1`** module;
- allow discovery only through templates already declared by the profile;
- support controlled discovery on hub sensor and bind namespaces;
- create runtime subdevices for discovered registered types;
- ignore unknown subdevice types and never remove discovered subdevices automatically;
- no production profile, catalog entity or polling change.

### Compatibility

- integration **4.1.5 or newer** is recommended for dynamic hub entities;
- broker **1.10.6** remains compatible for existing profiles;
- no data migration; updating the add-on is enough.

### Tests

- broker suite: **458 passed, 1 skipped, 46 subtests**;
- profile lint and engine parity: OK;
- Docker E2E, Supervisor, Standalone, Image, Web UI, Docs and Quality CI green.

## 1.10.6 — profile behavior module engine

### Profile engine

- shared profile engine updated to **2.8.0**;
- closed typed behavior-module registry;
- signed engine and module manifest in the catalog;
- module runtime integration for deterministic entities and calendar support;
- built-in **`meross.energy@1`** and **`meross.thermostat@1`** modules.

### Compatibility

- no broker profile, catalog entity or polling change;
- existing profiles compile and behave exactly as before;
- integration **4.1.4 or newer** is recommended for the 2.8.0 module contract;
- no data migration; updating the add-on is enough.

### Tests

- broker suite: **456 passed, 1 skipped, 46 subtests**;
- profile lint and engine parity: OK;
- Docker E2E, Supervisor, Standalone, Image, Web UI, Docs and Quality CI green.

## 1.10.5 — optional MSS electricity profile

### Device profile

- add **`meross.mss.optional`**, gated by `requires_engine: ">=2.7.1"`;
- selected for generic MSS devices advertising both ToggleX and Electricity;
- explicit `match.priority: 10`, above the generic `meross.mss` profile;
- optional power, voltage, current, consumption and derived energy entities;
- the Electricity payload, optional entities and energy block are gated by
  `requires.abilities`;
- `meross.mss`, `meross.mss305` and `meross.mss310` remain unchanged;
- older integrations skip the new profile and keep using `meross.mss`.

### Compatibility

- no migration; updating the add-on is enough;
- integration **4.1.3 or newer** is required to select the optional profile;
- MSS620 and other generic MSS variants are not yet hardware-validated:
  default Meross scales are exposed, and MSP-4 will validate capture, abilities
  and electrical payloads.

### Tests

- broker suite: **448 passed, 1 skipped, 46 subtests**;
- optional profile selection and fallback covered;
- exact `mss310` precedence covered;
- compilation with and without Electricity covered;
- profile lint: 0 error, 0 warning.

## 1.10.4 — profile capability foundation

### Profile engine

- the shared profile engine is synchronized from integration **4.1.3** and
  moves to **2.7.1**;
- profiles can declare `requires.abilities` on entities, namespaces, energy
  and subdevice templates;
- optional declarations are filtered before entity creation and polling;
- profiles can declare an explicit `match.priority` tie-break;
- the schema accepts the new declarations.

### Compatibility

- no broker profile, catalog or entity changes in this release;
- existing profiles compile and behave exactly as before;
- this release prepares MSP-3, where a capability-gated `mss` profile can be
  introduced without breaking older integrations.

### Tests

- broker suite: **442 passed, 1 skipped, 45 subtests**;
- profile lint: 0 error, 0 warning;
- Docker E2E, Supervisor, Standalone, Image, Web UI, Docs and Quality CI green.

No data migration. Updating the add-on is enough. Integration **4.1.3 or
newer** is recommended for the shared profile-engine contract.

## 1.10.3 — MSXH0 profile and capture lifecycle

### Device profile

- the **MSXH0** spray namespace now accepts both the PUSH list and the GETACK
  object;
- the spray switch is mapped to `onoff`, so it follows the device state;
- a new `spray_mode` number exposes mode `0` (off), `1` (continuous) and
  `2` (intermittent);
- light commands now send `onoff: 1` and the required `capacity` (RGB `1`,
  luminance `4`), so colour and brightness changes are applied.

### Capture

- capture duration `0` or `null` means no time limit;
- the size limit is configurable, defaults to 100 MB and is capped at 2 GB;
- capture stops before the free-disk reserve is exhausted, with no fixed frame
  cap;
- the status exposes elapsed time, frame count, current size and limits;
- **Stop & download** replaces separate Stop and Download actions;
- a successful export deletes the capture, and unexported captures are removed
  when the broker starts. Captures are diagnostic data, not persistent
  storage.

### Tests

- broker suite: **437 passed, 1 skipped, 45 subtests**;
- Angular suite: **80 SUCCESS**;
- cloud suite: **656 passed**;
- profile lint: 0 error, 0 warning;
- image build, Docker E2E, Supervisor, Standalone and Web UI CI green.

No data migration. Updating the add-on is enough. The integration must be
**4.1.2 or newer**; no new integration release is required for this profile.

## 1.10.2 — Local Agent TLS serialization fix

### Reliability

- the Local Agent now gives paho a dedicated network thread with
  `loop_start()`; the periodic device-refresh thread only queues frames and
  can no longer write into the same TLS socket as the network loop;
- the main thread supervises the paho network thread and restarts the agent if
  that thread stops;
- this fixes the recurring `_agent` TLS drops reported as
  `decryption failed or bad record mac`, `bad record type`,
  `record layer failure` or `Protocol error`.

### Tests

- broker suite: **433 passed, 1 skipped, 45 subtests**;
- concurrent-frame regression test: 400 frames published from 8 threads
  through a real TLS MQTT server, with every frame checked;
- Docker E2E rejects TLS record errors and `Client broker ... Protocol error`;
- image build, Docker E2E, Supervisor and Standalone CI green.

No profile or data migration change. Updating the add-on is
enough.

## 1.10.1 — complete log downloads

### Diagnostics

- the service log endpoint now accepts `?full=1` and returns the complete
  current log instead of the 100-line display tail;
- the Web UI **Download full log** and **Download redacted log** buttons fetch
  the complete current log; live display polling keeps the short tail;
- redaction is still applied to the complete redacted download.

### Tests

- broker suite: **428 passed, 1 skipped, 45 subtests**;
- Angular suite: **78 SUCCESS**;
- Docker smoke test appends 120 lines and verifies the full download exceeds
  the 100-line display tail;
- image build, Docker E2E, Supervisor and Standalone CI green.

No profile or data migration change. Updating the add-on is
enough.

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
