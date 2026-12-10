# Fixtures et non-régression par appareil

- **Statut** : normatif à partir de M1.
- **Objectif** : aucun profil existant ne change d’entité, de commande ou
  d’identité par accident.

## 1. Principe

Chaque appareil du corpus a une fixture de compilation, pas seulement les
appareils validés matériellement.

```text
tests/fixtures/devices/<type>/
├── ability.json
├── frames.jsonl
├── expected_entities.json
├── expected_commands.json
└── expected_unique_ids.json
```

## 2. Statuts

| Statut        | Source                          | Niveau de preuve |
| ------------- | ------------------------------- | ---------------- |
| `validated`   | D5, testeur, capture réelle     | fort             |
| `in-progress` | trace, issue, capture partielle | moyen            |
| `reported`    | issue, abilities rapportées     | faible           |
| `unsupported` | décision documentée             | —                |

## 3. Règles par statut

- `validated` : capture réelle, golden strict ;
- `in-progress` : abilities/trace connues, golden strict mais révisable avec
  preuve ;
- `reported` : abilities synthétiques, golden de couverture et d’identité, pas
  de validation matérielle ;
- `unsupported` : waiver explicite avec raison.

## 4. Gates CI

- tout appareil de `docs/SUPPORT.md` a une fixture ou un waiver ;
- toute modification de profil/module/capability recompile toutes les
  fixtures ;
- un diff d’entités, de commandes ou de `unique_id` exige une mise à jour
  explicite et une revue ;
- un appareil `validated` ne régresse pas sans revue bloquante ;
- un `in-progress`/`reported` peut évoluer, mais le diff est justifié par une
  preuve ;
- les fixtures tournent en CI et dans le preflight broker.

## 5. Contenu des goldens

- entités : clé, plateforme, canal, classifiers, métadonnées ;
- commandes : nom, namespace, payload compilé ;
- `unique_id` : identifiant stable attendu ;
- polling et namespaces consommés ;
- modules/capabilities actifs et provenance.

## 6. Mise à jour

Une fixture ne se met pas à jour pour faire passer la CI. La PR doit expliquer :

- la cause du diff ;
- la preuve (capture, issue, document) ;
- l’impact identité ;
- la validation matérielle, si disponible.

## 7. Références

- [Matrice de couverture](../specs/COVERAGE-MATRIX.md)
- [Tests de compatibilité](SCHEMA4-COMPATIBILITY.md)
- [Stratégie de test](TESTING.md)
