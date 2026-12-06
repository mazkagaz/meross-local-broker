**English** · [Français](API-CONTRACTS.md)

# API contract specification

Contract version: **1**.

The objects described here are the `data` payloads of authenticated responses.
The broker validates them in its tests; the integration embeds an identical
copy and CI compares the two repositories.

## Covered endpoints

| Contract                     | Endpoint                              | Purpose                     |
| ---------------------------- | ------------------------------------- | --------------------------- |
| `signin.json`                | `POST /v1/Auth/signIn`                | session, token, MQTT key    |
| `devlist.json`               | `POST /v1/Device/devList`             | devices, channels, ability  |
| `profiles_rev.json`          | `POST /v1/Device/profiles/rev`        | profile revision and count  |
| `profiles.json`              | `POST /v1/Device/profiles`            | signed catalog              |
| `pubkey.json`                | `POST /v1/Device/profiles/pubkey`     | Ed25519 public key          |
| `roller_shutter_config.json` | `POST /v1/Device/rollerShutterConfig` | roller-shutter config cache |

## Evolution rules

- Compatible additions only: an optional field or a new enumeration value.
- Any breaking change increments the contract version and requires a
  coordinated broker + integration release.
- The `contracts/fixtures/*.json` fixtures must remain identical in both
  repositories.

## Dates

- Instants are stored as **naive UTC** in SQLite and handled as **aware UTC**
  by the application. The `UTCDateTime` type performs the conversion.
- Tuning and admin endpoints serialize dates as ISO 8601 UTC with the `Z`
  suffix.
- Meross endpoints (`devList`, `_admin_/events`) keep their HTTP GMT date
  format; the `fromTimestamp`/`toTimestamp` filters remain UTC epochs.
- The API must never expose a naive date or a local time.

## Locations

- Schemas: `meross_local_broker/rootfs/opt/custom_broker/contracts/`
- Broker validation: `test_http_api.py`, `test_profiles.py`
- Cross-repository comparison: `tests/test_contracts.py` in the integration
- Detailed index: `contracts/README.md`
