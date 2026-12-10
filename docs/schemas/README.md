# Schémas JSON — schéma 4

- `profile-v4.schema.json` — profil de l’appareil (moteur 3.0+).
- `module-v1.schema.json` — manifeste d’un entity module.
- `capability-v1.schema.json` — manifeste et contrat d’une capability.
- `engine-manifest-v1.schema.json` — manifeste moteur généré et signé.
- `coverage-v1.schema.json` — rapport de couverture.

Le schéma 3 reste dans [`../device-profiles.schema.json`](../device-profiles.schema.json)
et est marqué legacy.

## Validation

```bash
python - <<'PY'
import json
from jsonschema import Draft202012Validator
for path in ["docs/schemas/profile-v4.schema.json"]:
    Draft202012Validator.check_schema(json.load(open(path)))
PY
```

Les profils, manifestes et rapports générés sont validés en CI. Un profil
schéma 4 sans `profile.requires_engine: ">=3.0"` est refusé.

## Références

- [Schéma de profil 4](../specs/PROFILE-SCHEMA-4.md)
- [Contrat module/capability](../specs/CAPABILITY-MODULE-CONTRACT.md)
- [Compatibilité de release](../specs/RELEASE-COMPATIBILITY.md)
