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

## Session token lifecycle

- `POST /v1/Auth/signIn` issues a token stored **hashed** (SHA-256); several
  valid tokens may coexist for the single local account.
- Lifetimes: an absolute cap of **180 days** (`TOKEN_ABSOLUTE_TTL`) and an
  **idle** expiry after **7 days** without use (`TOKEN_IDLE_TTL`);
  `last_used_at` is refreshed at most once per hour (`TOKEN_TOUCH_INTERVAL`).
  Whichever limit is reached first invalidates the token: `apiStatus 1022`
  (`token_expired` / `token_idle_expired`) over HTTP 200, and the token is
  deleted.
- Raising the cap does not change already-issued tokens: each keeps its
  stored `absolute_expires_at`.
- `POST /v1/Profile/logout` revokes the presented token;
  `POST /_admin_/auth/revokeAll` (admin `X-Admin-Auth` auth) revokes **all**
  HTTP tokens of the local account. HTTP scope only: MQTT key, paired devices
  and admin ingress are unchanged; every HTTP client (integration, Web UI,
  pairer) must re-authenticate.
- `POST /v1/Auth/session` (authenticated, signed envelope) returns in `data`:
  - `session_expires_at`: absolute expiry of the current token;
  - `session_idle_expires_at`: `last_used_at + 7 d`, **informational**
    (no alert is triggered on this value).

  Both instants are serialized as **ISO 8601 UTC** with the `+00:00` offset
  (e.g. `2027-06-23T03:14:42+00:00`). An already-expired token is refused
  (`1022`) by the decorator before reaching the handler: the endpoint never
  returns a past date.

## Catalog and schema 4

- The catalog keeps `schema_version: 2`; schema 4 is a **profile** schema, not
  a catalog schema.
- The `profiles.json` response may contain schema 3 and schema 4 profiles.
- Every schema 4 profile carries `profile.requires_engine: ">=3.0"`; a 4.1.x
  integration skips it instead of compiling it partially.
- The engine manifest exposes modules and capabilities; their entries
  carry a `contract_hash`. The catalog, including the manifest, is
  Ed25519-signed. The optional `coverage_hash` parameter is not populated by
  the broker’s current manifest builder; additive fields received and
  re-exported are not thereby validated. The signature proves the integrity
  of the signed payload, not semantic coverage. Coverage calculation and verification
  remain the target of the C workstream (A4/S4-7), detailed in the
  [coverage matrix](COVERAGE-MATRIX.md);
- No new endpoint is required in M1: fields are additive and optional in
  contract v1.
- An older integration keeps receiving schema 3 profiles served by broker 2.0.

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
- `POST /v1/Auth/session` serializes its two instants as ISO 8601 UTC with
  the `+00:00` offset (not the `Z` suffix).
- Meross endpoints (`devList`, `_admin_/events`) keep their HTTP GMT date
  format; the `fromTimestamp`/`toTimestamp` filters remain UTC epochs.
- The API must never expose a naive date or a local time.

## Locations

- Schemas: `meross_local_broker/rootfs/opt/custom_broker/contracts/`
- Broker validation: `test_http_api.py`, `test_profiles.py`
- Cross-repository comparison: `tests/test_contracts.py` in the integration
- Detailed index: `contracts/README.md`
