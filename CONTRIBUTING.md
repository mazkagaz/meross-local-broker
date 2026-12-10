**English** · [Français](CONTRIBUTING.fr.md)

# Contributing

Thank you for contributing to Meross Local. The most useful contributions are
real-hardware reports, device profiles, documentation fixes and reproducible
tests.

## Reporting a device or a problem

### Hardware report

For a device whose profile is already shipped, use the
[Device report](https://github.com/mazkagaz/meross-local-cloud/issues/new?template=device-report.yml)
form. It asks for the model, firmware, broker/integration versions, tested
namespaces, result and capture availability.

Before opening a report, check the
[supported-device matrix](docs/SUPPORT.md).

### Bug or feature request

Use the GitHub templates in the
[meross-local-cloud](https://github.com/mazkagaz/meross-local-cloud/issues)
repository. For a bug, attach **redacted** logs and include the broker,
integration and Home Assistant versions plus the installation mode.

## Contributing a device profile

A profile describes a device, its namespaces, entities and polling. It is data,
not executable code. The format contract is
[PROFILE-AUTHORING](docs/specs/PROFILE-AUTHORING.en.md); the capture format is
described in [CAPTURE-FORMAT](docs/specs/CAPTURE-FORMAT.md).

From M1 onward, a new profile may use
[schema 4](docs/specs/PROFILE-SCHEMA-4.md). It then declares modules and
capabilities, and must provide a compilation fixture with its goldens
(entities, commands, `unique_id`). Schema 3 remains accepted as legacy.

### 1. Check the catalog

Look for the model in `device_profiles/` and in
[SUPPORT.md](docs/SUPPORT.md). If a profile already exists, a hardware report
is often enough; do not add a duplicate.

### 2. Capture without sensitive data

- use the WebUI **Tuning** page and start a capture for the device;
- keep the capture as narrow as possible; use `#` only when the topics are
  unknown;
- download the **redacted** version when attaching a capture to an issue;
- never publish passwords, tokens, MQTT keys, account identifiers or
  unredacted captures;
- for pairer logs, do not export anything before full obfuscation is
  available; until then, use only the self-cleaned logs.

### 3. Generate a draft

The Tuning page can generate a profile draft from a capture. Check the
namespaces, fields, channels and commands before keeping it.

### 4. Test as a local override

Place the profile in `/data/device_profiles/<profile-id>.yaml`, then use the
Tuning page to validate and reload the catalog. Never add a profile directly
to `/data` without validation.

### 5. Integrate it into the repository

- add the profile under
  `meross_local_broker/rootfs/opt/custom_broker/device_profiles/`;
- use `schema_version: 3` and declare `content` for every namespace;
- follow the polling, clock and energy rules in
  [PROFILE-TELEMETRY](docs/design/PROFILE-TELEMETRY.md);
- do not put validation status in the profile YAML: the validation registry
  is separate.

### 6. Add test evidence

From `meross_local_broker/rootfs/opt/custom_broker`:

```bash
../../../../.venv/bin/python profile_lint.py
../../../../.venv/bin/python -m pytest -q
```

Add or adapt parity tests, frame fixtures and, when the scenario warrants it, a
Docker functional test. Detailed commands are in
[TESTING](docs/testing/TESTING.md).

### 7. Update the validation registry

Do not edit the hardware status manually in SUPPORT:

1. edit `docs/validation/devices.yaml`;
2. regenerate the tables:

```bash
python3 tools/generate_support.py --write
python3 tools/generate_support.py --check
```

Add the model, firmware, date and issue when available. The supported statuses
are `validated`, `reported`, `in_progress` and `untested`.

### 8. Open the pull request

- one pull request per topic;
- describe the model, firmware, capture and tests performed;
- link the issue or hardware report;
- update `docs/ROADMAP.md` when the change modifies a feature, otherwise add
  the exact line `Roadmap: none` to the PR body;
- do not attach secrets or unredacted captures.

## Good first contributions

- **Validate an existing profile**: install the broker, exercise the entities
  and open a Device report with the results.
- **Improve documentation**: fixes, examples and translations.
- **Add a golden frame** to an already captured scenario.
- **Check a firmware**: compare the namespaces and observed values with the
  shipped profile.

Maintainers can mark these with `good first issue` once they are sufficiently
scoped.

Browse the open [good first issues](https://github.com/mazkagaz/meross-local-broker/issues?q=is%3Aopen+label%3A%22good+first+issue%22) in this
repository, or the [integration](https://github.com/mazkagaz/meross-local-cloud/issues?q=is%3Aopen+label%3A%22good+first+issue%22) and
[pairer](https://github.com/mazkagaz/meross-local-pairer/issues?q=is%3Aopen+label%3A%22good+first+issue%22) lists.

## Checks before pushing

Install the tracked hook once per clone:

```bash
python3 tools/install_hooks.py
```

The pre-push hook runs the documentation, profile-lint and cross-repository
fixture/pin checks described in [PREFLIGHT](docs/guides/PREFLIGHT.md). Run
`python3 tools/preflight.py --fix` after changing the validation registry,
options, versions or translated generated blocks.

## Tests and style

- add unit and functional tests before any behaviour-changing pull request;
- CI checks are described in [TESTING](docs/testing/TESTING.md) and
  [CI-POLICY](docs/testing/CI-POLICY.md);
- technical documents remain in French; the README and public release notes
  follow the repository's bilingual/English policy.
