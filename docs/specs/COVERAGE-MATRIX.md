# Matrice de couverture et CI

- **Statut** : normatif à partir de M1.
- **Décisions** : [ADR 003](../architecture/ADR-003-capability-modules.md).
- **Schéma JSON** : `coverage-v1.schema.json`.

## 1. Objet

La matrice répond à une question vérifiable : chaque namespace et chaque
ability observés sont-ils couverts, explicitement non supportés, ou inconnus ?

Elle ne remplace pas la validation matérielle. Elle empêche les trous
silencieux.

## 2. Statuts

| Statut           | Sens                                                     |
| ---------------- | -------------------------------------------------------- |
| `covered`        | capability ou module propriétaire                        |
| `infrastructure` | moteur : `System.All`, `Ability`, `Bind`, `Digest`, etc. |
| `exception`      | activé par une exception de profil, avec preuve          |
| `unsupported`    | décision explicite, raison documentée                    |
| `unknown`        | aucune preuve                                            |
| `deprecated`     | legacy, en cours de retrait                              |

Une entrée a **un propriétaire principal** ; plusieurs profils peuvent la
référencer.

## 3. Sources

- manifeste signé (modules, capabilities, namespaces, abilities) ;
- catalogue de profils ;
- inventaire des namespaces ;
- traces et captures ;
- registre de validation matérielle.

Les documents de recherche ne sont pas une source runtime : ils alimentent
les données de couverture, pas le compilateur.

## 4. Format

Le rapport JSON contient :

```json
{
  "schema_version": 1,
  "engine": "3.0.0",
  "statuses": [
    {
      "namespace": "Appliance.Control.ElectricityX",
      "status": "covered",
      "owner": {
        "type": "capability",
        "name": "meross.cap.energy.electricityx",
        "version": "1"
      },
      "profiles": ["meross.mss310"],
      "evidence": null
    }
  ],
  "devices": [
    {
      "type": "mss310",
      "profile": "meross.mss310",
      "abilities": ["..."],
      "unknown": [],
      "status": "covered"
    }
  ],
  "summary": {
    "covered": 0,
    "infrastructure": 0,
    "exception": 0,
    "unsupported": 0,
    "unknown": 0,
    "deprecated": 0
  }
}
```

Le Markdown est généré depuis le JSON, jamais édité à la main.

## 5. Hash et signature

- hash SHA-256 d’un sous-ensemble canonique ;
- exclure `generated_at`, `catalog_revision` et champs volatils ;
- inclure le hash dans le manifeste moteur signé ;
- archiver le rapport avec la release ;
- le broker génère, l’intégration vérifie et expose en diagnostic.

## 6. Gates CI

- tout namespace/ability nouveau sans statut → échec ;
- namespace/ability d’un profil de production en `unknown` → échec ;
- capability déclarant un namespace absent de l’inventaire → erreur ;
- `unsupported` sans `reason` et `evidence` → échec ;
- diff de couverture sur chaque PR ;
- rapport JSON signé et archivé.

## 7. Vues

- **par namespace** : statut, propriétaire, profils/types ;
- **par appareil** : type, abilities, modules/capabilities, statut, inconnus ;
- **par famille** : couverture, exceptions, manques.

## 8. Outils

`tools/check_coverage.py` :

- charge manifeste, catalogue, inventaire et fixtures ;
- vérifie les statuts ;
- produit JSON + Markdown ;
- calcule le hash ;
- échoue selon les gates.

Exécuté en CI et dans le preflight broker.

## 9. Références

- [ADR 003](../architecture/ADR-003-capability-modules.md)
- [Contrat module/capability](CAPABILITY-MODULE-CONTRACT.md)
- [Fixtures appareils](../testing/DEVICE-FIXTURES.md)
