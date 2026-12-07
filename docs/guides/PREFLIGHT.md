# Contrôles avant push

Les contrôles de documentation et de parité de profils coûtaient cher
lorsqu’ils n’étaient découverts qu’en CI. Un preflight unique les exécute
maintenant avant le push.

## Installation, une fois par clone

```bash
python3 tools/install_hooks.py
```

Le hook `pre-push` appelle `tools/preflight.py`. Il peut être contourné avec
`git push --no-verify`, à réserver aux urgences.

## Ce que le preflight vérifie

- tables `SUPPORT.md` et `SUPPORT.fr.md` générées ;
- résumés de support des trois dépôts ;
- hashes de traduction dans `docs/translations.json` ;
- tables de versions, documentation des options et tables de compatibilité ;
- lint de tous les profils broker ;
- égalité octet pour octet entre les profils broker et les fixtures cloud ;
- présence du profil courant dans le commit broker épinglé par les workflows
  cloud.

## Documentation générée

Après une modification du registre de validation, des options, des versions ou
d’une traduction :

```bash
python3 tools/preflight.py --fix
```

Le preflight réécrit les blocs générés et les hashes, puis il faut committer
les fichiers produits. Ne jamais modifier à la main les blocs délimités par
les marqueurs `BEGIN` / `END`.

## Profil broker modifié

1. finaliser et committer le profil broker ;
2. pousser le commit broker ;
3. dans le cloud, synchroniser les fixtures puis mettre à jour le pin des
   workflows vers le commit broker :
   ```bash
   cd ../meross-cloud
   python3 tools/preflight.py --sync-fixtures
   ```
4. éditer le pin dans `.github/workflows/ci.yaml` et
   `.github/workflows/release.yaml` ;
5. relancer `python3 tools/preflight.py` jusqu’à `preflight: OK` ;
6. pousser et fusionner dans l’ordre broker puis cloud.

Le preflight échoue volontairement si les fixtures ou le pin ne correspondent
pas : c’est le contrôle qui empêche un profil et son commit de référence de
diverger.

## Raccourcis

```bash
python3 tools/preflight.py                  # vérification complète
python3 tools/preflight.py --fix            # régénérer les documents
python3 tools/preflight.py --sync-fixtures  # copier les profils vers le cloud
python3 tools/preflight.py --skip-cross-repo
```

`--skip-cross-repo` ne vérifie que le dépôt courant ; il ne doit pas servir à
contourner une divergence de fixtures ou de pin.
