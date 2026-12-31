# Schémas JSON — schéma 4

- `profile-v4.schema.json` — profil de l’appareil (moteur 3.0+).
- `module-v1.schema.json` — manifeste d’un entity module.
- `capability-v1.schema.json` — manifeste et contrat d’une capability.
- `engine-manifest-v1.schema.json` — schéma du manifeste moteur ; le manifeste
  produit par le builder du runtime broker actuel est inclus dans le catalogue
  signé, sans signature autonome.
- `coverage-v1.schema.json` — schéma de forme d’un rapport de couverture ;
  le calcul, la vérification sémantique et les gates C restent ouverts
  (A4/S4-7).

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

Les fixtures de profil/module/capability, le manifeste moteur produit et la
fixture `coverage-valid.json` sont validés en CI par des contrôles de forme et
des tests unitaires dédiés ; ces contrôles ne produisent pas un rapport
`coverage-v1` réel et ne prouvent pas la couverture sémantique. Un profil
schéma 4 sans `profile.requires_engine: ">=3.0"` est refusé.

## Références

- [Schéma de profil 4](../specs/PROFILE-SCHEMA-4.md)
- [Contrat module/capability](../specs/CAPABILITY-MODULE-CONTRACT.md)
- [Compatibilité de release](../specs/RELEASE-COMPATIBILITY.md)
