# Profile telemetry test matrix

This matrix closes PT-9 by mapping the profile telemetry decisions and actions
to their automated tests. Hardware validation remains separate (PT-I4).

Canonical architecture: [PROFILE-TELEMETRY](../design/PROFILE-TELEMETRY.md).

## Matrix

| Decision / behaviour                                                                       | Broker coverage                                                          | Integration coverage                                                                  | Status |
| ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------- | ------ |
| Schema v3 requires `content` for every namespace, including subdevices                     | `test_profile_lint.py` (`schema_v3_*`, `bundled_profiles_use_schema_v3`) | `test_profile_compiler.py` (content matrix)                                           | done   |
| Legacy v1/v2 profiles remain loadable with a warning                                       | `profile_lint.py`, `test_profile_lint.py`                                | compiler legacy defaults                                                              | done   |
| `content` maps to strategy/period/push                                                     | broker `test_profile_engine_parity.py`                                   | `test_profile_compiler.py` (`test_content_polling_matrix`, overrides)                 | done   |
| `sensor_fast` is polled despite `PUSH`; `control`/`state` stay push-driven                 | broker parity check                                                      | `test_profile_scheduler.py`, `test_energy_functional.py`                              | done   |
| Explicit `polling:` overrides content per field                                            | broker compiler tests                                                    | `test_profile_compiler.py`                                                            | done   |
| Mixed namespaces batch initially, then only periodic sensors repeat                        | —                                                                        | `test_profile_scheduler.py::test_mixed_content_polls_only_sensor_after_initial_batch` | done   |
| Refresh re-arms one-shot namespaces for reconnect/commands                                 | —                                                                        | `test_profile_scheduler.py::test_refresh_rearms_one_shot_namespaces`                  | done   |
| Broker clock offset is smoothed per device                                                 | `test_clock_sync.py`                                                     | —                                                                                     | done   |
| Broker warns above 2 s and syncs after sustained 5 s drift                                 | `test_broker_agent_clock.py`, `test_clock_sync.py`                       | —                                                                                     | done   |
| Boot-relative/zero timestamps are ignored for drift                                        | `test_clock_sync.py`, `test_broker_agent_clock.py`                       | `test_clock_diagnostics.py`                                                           | done   |
| Broker owns active Clock PUSH; timezone/ConsumptionConfig preserved                        | `test_broker_agent_clock.py`, `test_broker_agent_timezone.py`            | functional no-active-sync check in `test_scheduler_ack_functional.py`                 | done   |
| Integration exposes drift, usable timestamp and fallback                                   | —                                                                        | `test_clock_diagnostics.py`, `test_diagnostics.py`                                    | done   |
| Energy is derived from power by trapezoidal integration                                    | broker parity check                                                      | `test_profile_runtime.py`                                                             | done   |
| Gap handling and local day/hour reset                                                      | broker parity check                                                      | `test_profile_runtime.py`, `test_energy_functional.py`                                | done   |
| Energy persists across snapshot/restore and profile version changes                        | —                                                                        | `test_runtime_store.py`, `test_broker_adapter_availability.py`                        | done   |
| Energy is purged with a removed device (unbind/repair)                                     | —                                                                        | `test_broker_adapter_availability.py`, `test_repairs.py`, `test_energy_functional.py` | done   |
| MSS310/MSS305 profiles compile with `sensor_fast` and energy                               | `test_profiles.py`, `test_http_api.py`, `test_profile_engine_parity.py`  | `test_profile_compiler.py`, `test_profile_parity.py`, `test_mqtt_bus_functional.py`   | done   |
| MSS305 is a bundled profile and no longer falls back to generic `mss`                      | `test_profiles.py`, `mss305.yaml`                                        | `test_profile_match`/catalog tests, MSS305 bus test                                   | done   |
| Degraded paths: invalid content, unknown energy source, invalid timestamp, unknown profile | `test_profile_lint.py`                                                   | `test_profile_compiler.py`, `test_clock_diagnostics.py`, `test_runtime_store.py`      | done   |
| Shared engine stays byte-identical                                                         | `test_profile_engine_parity.py`                                          | broker CI engine sync                                                                 | done   |

## Commands

Broker:

```bash
cd meross_local_broker/rootfs/opt/custom_broker
python -m pytest -q
python profile_lint.py
```

Integration:

```bash
cd /home/miam/meross/live/meross-cloud
python -m pytest -q
```

Docker:

```bash
cd /home/miam/meross/live/meross-local-broker
BROKER_IMAGE=... CLOUD_ROOT=../meross-cloud bash tests/docker/run.sh
```

## Not automated

| Item                                     | Validation                                                                     |
| ---------------------------------------- | ------------------------------------------------------------------------------ |
| MSS310/MSS305 real hardware measurements | MSS305 validated 2026-12-04; MSS310 still tracked by PT-I4 and tester captures |
| Real clock drift on each firmware        | broker logs + PT-I4                                                            |
| Energy totals across a real HA reinstall | PT-I4 and user validation                                                      |

Cross-repo test paths are intentionally documented here; use the full GitHub
URLs in issue or PR comments:

- broker tests: `mazkagaz/meross-local-broker`
- integration tests: `mazkagaz/meross-local-cloud`
