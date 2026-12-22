**English** · [Français](PROFILE-AUTHORING.md)

# Device profile authoring guide

> **Schema 3 — legacy guide.** Schema 4 is described in
> [PROFILE-SCHEMA-4](PROFILE-SCHEMA-4.md). It introduces entity modules,
> shared capabilities, signed exceptions and module-scoped quirks. Schema 3
> remains compilable until M4.

A profile describes a Meross device type: identity, namespaces, entities and
polling. It is **data**, never executed code.

## Locations

- Bundled (canonical) profiles:
  `meross_local_broker/rootfs/opt/custom_broker/device_profiles/`.
- Schema: `device_profiles/schema.json` (a copy of
  [device-profiles.schema.json](../device-profiles.schema.json)).
- Documentation examples: [profiles/](../profiles/).

## Checking a profile

```bash
cd meross_local_broker/rootfs/opt/custom_broker
../../../../.venv/bin/python profile_lint.py
```

For a file or directory:

```bash
python3 profile_lint.py --schema device_profiles/schema.json \
  /path/to/my-profile.yaml
```

The linter checks the JSON schema, profile ID uniqueness, entity key
uniqueness, platforms, hubs and the presence of referenced namespaces.

**Schema v3 — mandatory `content`.** Each namespace declares a `content`
value (`constant`, `info`, `config`, `control`, `state`, `sensor_fast`,
`sensor_slow`, `history`). Sensor polling no longer depends only on the
presence of `PUSH`:

| `content`     | Polling policy                                  |
| ------------- | ----------------------------------------------- |
| `constant`    | One read, then no polling                       |
| `info`        | 600 s period                                    |
| `config`      | 300 s period                                    |
| `control`     | 60 s period if `PUSH` is absent, otherwise PUSH |
| `state`       | 60 s period if `PUSH` is absent, otherwise PUSH |
| `sensor_fast` | 5 s period, even when `PUSH` is declared        |
| `sensor_slow` | 300 s period                                    |
| `history`     | 300 s period                                    |

An explicit `polling:` block remains authoritative, field by field, for
exceptional cases. Architecture, clock and energy decisions are described in
[PROFILE-TELEMETRY](../design/PROFILE-TELEMETRY.md).

### Clock

Clock tracking is enabled by default. A profile can tune or disable it for a
device whose timestamps are not usable:

```yaml
clock:
  enabled: true # false disables all active synchronization
  warn_after_s: 2 # diagnostic threshold
  sync_after_s: 5 # synchronization threshold after sustained drift
  tolerance_samples: 3
```

The broker ignores null or boot-relative timestamps and only synchronizes
after several consistent samples.

### Derived energy

A profile can declare total, daily and hourly energy derived from a power
entity:

```yaml
energy:
  source: power
  total: { key: energy_total, name: "Total energy" }
  today: { key: energy_today, name: "Energy today" }
  hour: { key: energy_hour, name: "Energy this hour" }
```

The source must be a `sensor` entity declared in the profile. Outputs are
created as `energy` sensors in kWh. Accumulation uses trapezoidal integration
and remains keyed by the device's stable identity.

## Structure

```yaml
schema_version: 3
profile:
  id: meross.example
  version: "2026.11.0"
  requires_engine: ">=2.0"
match:
  kind: device # device | hub | any
  type: [mss310]
  abilities:
    all: [Appliance.Control.ToggleX]
payloads:
  Appliance.Control.ToggleX:
    methods: [GET, SET, GETACK, SETACK, PUSH]
    content: control
    polling: # optional: overrides the policy derived from content
      strategy: default # default | smart | once | chunked
      period_s: 30
      push: true
entities:
  - key: switch
    platform: switch
    state:
      namespace: Appliance.Control.ToggleX
      channel: $channel
      fields: { onoff: "togglex[0].onoff" }
    commands:
      turn_on:
        namespace: Appliance.Control.ToggleX
        payload:
          { channel: $channel, togglex: [{ channel: $channel, onoff: 1 }] }
```

`profile.version` follows the **YYYY.MM.rev** convention: year (4 digits),
month (2 digits) and revision (integer). The year.month pair identifies the
profile release; `rev` starts at `0` and increments with each revision of the
profile within that same month (e.g. `2026.12.0`, then `2026.12.1`). This
format is enforced by `profile_lint.py` and the JSON schemas.

## Entities

Common fields: `key`, `platform`, `name`, `channel`, `device`
(`hub`/`subdevice`), `device_class`, `entity_category`, `unit`, `min_value`,
`max_value`, `step`, `state`, `movement`, `commands`, `capabilities`, `quirks`.
Entries in `state.fields` are either a path (`"togglex[0].onoff"`) or an
object `{ path, scale, offset }` for per-field scaling.
`on_values: [23, 25]` turns the raw value into a boolean (membership in the
list), useful for sensor state codes.
`movement` (engine 2.5+) is a second state source compiled into the same
entity, without a separate Home Assistant entity. The MRS100 uses it to drive
the cover icon from `RollerShutter.State`; earlier engines ignore this field
and keep reading `state`.
`mode` (`number` entities only, engine 2.5+) selects the Home Assistant
presentation: `slider` (default) or `box` (input field with arrows). Avoid
forcing the same presentation on every value of a device.
`legacy_classifiers` preserves an entity's historical identifier when moving
to profile entities.

- Simple platforms (`cover`, `switch`, `light`, `sensor`, `binary_sensor`,
  `number`, `button`, `select`): `state`/`commands`.
- Complex platforms (`climate`, `fan`, `humidifier`, `calendar`,
  `media_player`, `siren`, `update`): strict sub-schema, with `capabilities`
  required for `climate` and `fan`.

Tokens allowed in payloads: `$channel`, `$value`, `$id` (subdevices only) and
`$brightness` (`light` entities only, engine 2.6+). No expressions, no
templates.

`$brightness` injects the entity's raw 0–100 brightness into a command. A
color command that uses it requires a known brightness, or one supplied by the
Home Assistant call; otherwise the integration refuses the action without
sending a `SET`. The MSL610 profile uses `requires_engine: ">=2.6"` to prevent
an earlier engine from applying a color command at 1 %.

## Multiple channels

An entity can be cloned for each channel exposed by the device:

```yaml
profile:
  requires_engine: ">=2.3"
entities:
  - key: outlet
    platform: switch
    channel: $channels
    name: "Outlet $channel_number"
    state:
      namespace: Appliance.Control.ToggleX
      channel: $channel
      select: { path: togglex, key: channel }
      fields: { onoff: onoff }
```

- `channel: $channels` marks a template; the integration creates one entity
  per channel discovered in the descriptor (`digest`, with a fallback to the
  type).
- `state.select` selects the list item whose `key` equals the entity's
  channel; `state.fields` paths are relative to that item. This avoids relying
  on array order.
- `name` accepts `$channel` (index) and `$channel_number` (index + 1).
- Commands keep `$channel`, substituted when sent.
- `requires_engine: ">=2.3"`: earlier engines ignore the profile instead of
  creating an incomplete entity.
- Channel templates are not accepted in `subdevices`.
- `state.select` also accepts a single object (older firmware) in addition to
  a list.
- Quirk `garage_door`: `is_closed` reads the `open` field (1 = open) and does
  not expose a position.

## Polling

Each namespace can declare:

- `strategy`: `default` (no poll when PUSH), `smart` (periodic with limiting),
  `once` (constant state), `chunked` (large payloads);
- `period_s`: period;
- `push`: a PUSH removes the periodic poll;
- `response_size`: estimate for batching.

## Hubs and subdevices

```yaml
match:
  kind: hub
  type: [msh300]
entities: []
subdevices:
  - match:
      type: [ms100]
    payloads:
      Appliance.Hub.Sensor.TempHum:
        methods: [GETACK, PUSH]
    entities:
      - key: temperature
        platform: sensor
        device: subdevice
        state:
          namespace: Appliance.Hub.Sensor.TempHum
          fields: { value: "temperature" }
```

Each template is compiled into a Home Assistant device with `via_device` and a
stable identity.

## Schema evolution

- `schema_version` is a **major** version: only incompatible changes increment
  it.
- Schema **4** is described in [PROFILE-SCHEMA-4](PROFILE-SCHEMA-4.md); it
  requires engine 3.0 and `requires_engine: ">=3.0"`.
- Schema 3 remains frozen and compilable in legacy mode until M4.
- Adding an optional field, a platform, an enumeration value or a capability
  does not change the version.
- `profile.requires_engine` indicates the required features.
- `x-*` keys are preserved; unknown core fields are rejected.
- A field is never reused with another meaning.

## Validation cycle

1. Capture frames (advanced mode) → draft.
2. Complete the profile and run `profile_lint.py`.
3. Test on the device (entities, commands, polling).
4. Enable it as a local override, then propose a PR for the bundled catalog.

Complete example, from capture to validated override:
[Add a feature without coding — MRS100 example](../guides/OVERRIDE-MRS100-MOVEMENT.md).

## Development references

Profiles and golden frames are based on
[meross_lan](https://github.com/krahabb/meross_lan) (**MIT**): protocol,
descriptors, vendored `merossclient` (pinned commit) and `emulator_traces/`
traces for families without a local capture. This is not a runtime dependency:
it is a design and validation tool. Hardware testers remain essential for each
family.

## Security

A profile never contains a secret, URL, certificate or shell command. Hooks are
typed names provided by the engine.
