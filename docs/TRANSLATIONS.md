# Documentation translations

French is the canonical documentation language. English is the published
default for international readers.

## Layout

- English lives at the canonical path: `README.md`, `info.md`, `docs/...`.
- French lives in a sibling file: `README.fr.md`, `info.fr.md`,
  `docs/....fr.md`.
- Each pair starts with a language switcher:
  `**English** · [Français](file.fr.md)` /
  `[English](file.md) · **Français**`.

## Keeping pairs in sync

Every pair is listed in [`translations.json`](translations.json) with the
SHA-256 of both files.

1. Edit the French canonical file.
2. Translate the English counterpart in the same change and review it.
3. Record the new hashes:
   ```bash
   python tools/check_docs_translations.py --update
   ```
4. Commit both files and the manifest update.

CI runs `python tools/check_docs_translations.py` and fails when a pair is
missing, a file changed without refreshing its hash, or the two sides drift.

Use the [translation glossary](TRANSLATION-GLOSSARY.md) for terminology.

## Generated compatibility tables

The six README compatibility tables (broker, cloud and pairer; English and
French) are generated from [`versions.yaml`](versions.yaml). Do not edit the
text between `<!-- BEGIN VERSION TABLE -->` and `<!-- END VERSION TABLE -->`.

Update the component labels or compact compatibility notes in
`versions.yaml`, then regenerate the tables:

```bash
python tools/generate_versions.py --write \
  --cloud-root ../meross-cloud --pairer-root ../meross-local-pairer
```

`python tools/generate_versions.py --check` fails when a table is stale or a
version no longer matches its manifest or Gradle file.

## Scope

- User-facing documentation is translated first: README, quick start,
  installation, tuning, troubleshooting, compatibility.
- Design, ADR and historical release notes may stay in French initially; do
  not retro-translate old changelog entries.
- The normative `PROFILE-AUTHORING` and `API-CONTRACTS` specifications have
  English companion files; other design documents remain French.
- Legal documents (`LICENSE`, `NOTICE`, `LEGAL`) are not translated: the
  original text prevails.

## En bref (français)

Le français reste la source de référence ; l’anglais est publié par défaut.
Toute modification française doit être accompagnée de la version anglaise.
`--update` enregistre les empreintes et la CI échoue en cas de dérive.
