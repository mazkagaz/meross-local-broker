[English](CONTRIBUTING.md) · **Français**

# Contribuer

Merci de contribuer à Meross Local. Les contributions les plus utiles sont les
retours matériels, les profils d’appareils, les corrections de documentation et
les tests reproductibles.

## Signaler un appareil ou un problème

### Rapport matériel

Pour un appareil dont le profil est déjà livré, utilisez le formulaire
[Device report](https://github.com/mazkagaz/meross-local-cloud/issues/new?template=device-report.yml).
Il demande le modèle, le firmware, les versions broker/intégration, les
namespaces testés, le résultat et la disponibilité d’une capture.

Avant d’ouvrir un rapport, vérifiez la
[matrice des appareils](docs/SUPPORT.md).

### Bug ou demande de fonctionnalité

Utilisez les templates GitHub du dépôt
[meross-local-cloud](https://github.com/mazkagaz/meross-local-cloud/issues).
Pour un bug, joignez les logs **redacted** et précisez la version broker,
l’intégration, Home Assistant et le mode d’installation.

## Contribuer un profil d’appareil

Un profil décrit un appareil, ses namespaces, ses entités et son polling. C’est
une donnée, pas du code exécuté. Le contrat de format est
[PROFILE-AUTHORING](docs/specs/PROFILE-AUTHORING.md) ; le format de capture est
décrit dans [CAPTURE-FORMAT](docs/specs/CAPTURE-FORMAT.md).

À partir de M1, un nouveau profil peut utiliser le
[schéma 4](docs/specs/PROFILE-SCHEMA-4.md). Il déclare alors des modules et des
capabilities, et doit fournir une fixture de compilation avec ses goldens
(entités, commandes, `unique_id`). Le schéma 3 reste accepté en legacy.

### 1. Vérifier le catalogue

Cherchez le modèle dans `device_profiles/` et dans
[SUPPORT.md](docs/SUPPORT.md). Si un profil existe déjà, un rapport matériel
suffit souvent ; n’ajoutez pas un doublon.

### 2. Capturer sans données sensibles

- utilisez la page **Tuning** du WebUI et lancez une capture sur l’appareil
  concerné ;
- limitez la capture au strict nécessaire ; n’utilisez `#` que si les topics
  sont inconnus ;
- téléchargez la version **redacted** pour joindre une capture à une issue ;
- ne publiez jamais de mot de passe, token, clé MQTT, identifiant de compte ou
  capture non expurgée ;
- pour les journaux du pairer, n’exportez rien avant que l’expurgation complète
  soit disponible ; en attendant, utilisez uniquement les logs auto-nettoyés.

### 3. Générer un brouillon

La page Tuning permet de générer un brouillon de profil depuis une capture.
Vérifiez les namespaces, les champs, les canaux et les commandes avant de le
conserver.

### 4. Tester en surcharge locale

Placez le profil dans `/data/device_profiles/<profile-id>.yaml`, puis utilisez
la page Tuning pour valider et recharger le catalogue. Un profil ne doit jamais
être ajouté directement à `/data` sans validation.

### 5. Intégrer au dépôt

- ajoutez le profil dans
  `meross_local_broker/rootfs/opt/custom_broker/device_profiles/` ;
- utilisez `schema_version: 3` et déclarez `content` pour chaque namespace ;
- respectez les règles de polling, d’horloge et d’énergie de
  [PROFILE-TELEMETRY](docs/design/PROFILE-TELEMETRY.md) ;
- ne mettez pas de statut de validation dans le YAML du profil : le registre
  de validation est séparé.

### 6. Ajouter les preuves de test

Depuis `meross_local_broker/rootfs/opt/custom_broker` :

```bash
../../../../.venv/bin/python profile_lint.py
../../../../.venv/bin/python -m pytest -q
```

Ajoutez ou adaptez les tests de parité, les fixtures de frames et, si le
scénario le justifie, un test fonctionnel Docker. Les commandes détaillées sont
dans [TESTING](docs/testing/TESTING.md).

### 7. Mettre à jour le registre de validation

Le statut matériel ne se modifie pas à la main dans SUPPORT :

1. modifiez `docs/validation/devices.yaml` ;
2. régénérez les tables :

```bash
python3 tools/generate_support.py --write
python3 tools/generate_support.py --check
```

Ajoutez le modèle, le firmware, la date et l’issue quand ils existent. Les
statuts disponibles sont `validated`, `reported`, `in_progress` et `untested`.

### 8. Ouvrir la pull request

- une PR par sujet ;
- décrivez le modèle, le firmware, la capture et les tests exécutés ;
- liez l’issue ou le rapport matériel ;
- mettez à jour `docs/ROADMAP.md` si le changement modifie une fonctionnalité,
  sinon ajoutez la ligne `Roadmap: none` au corps de la PR ;
- ne joignez pas de secrets ni de captures non expurgées.

## Bonnes premières contributions

- **Valider un profil existant** : installez le broker, testez les entités et
  ouvrez un Device report avec les résultats.
- **Compléter la documentation** : corrections, exemples, traductions.
- **Ajouter un golden frame** à un scénario déjà capturé.
- **Vérifier un firmware** : comparez les namespaces et les valeurs observées
  avec le profil livré.

Les mainteneurs peuvent marquer ces sujets avec `good first issue` lorsqu’ils
sont suffisamment cadrés.

Parcourir les [good first issues ouvertes](https://github.com/mazkagaz/meross-local-broker/issues?q=is%3Aopen+label%3A%22good+first+issue%22) de ce
dépôt, ou les listes de [l’intégration](https://github.com/mazkagaz/meross-local-cloud/issues?q=is%3Aopen+label%3A%22good+first+issue%22) et du
[pairer](https://github.com/mazkagaz/meross-local-pairer/issues?q=is%3Aopen+label%3A%22good+first+issue%22).

## Contrôles avant push

Installez le hook suivi une fois par clone :

```bash
python3 tools/install_hooks.py
```

Le hook `pre-push` exécute les contrôles de documentation, de lint des profils
et de parité des fixtures/pin décrits dans
[PREFLIGHT](docs/guides/PREFLIGHT.md). Lancez
`python3 tools/preflight.py --fix` après une modification du registre de
validation, des options, des versions ou des blocs traduits générés.

## Tests et style

- tests unitaires et fonctionnels avant toute PR de comportement ;
- les contrôles CI sont décrits dans
  [TESTING](docs/testing/TESTING.md) et
  [CI-POLICY](docs/testing/CI-POLICY.md) ;
- les documents techniques sont en français ; le README et les notes de
  version publiques sont maintenus en anglais/français selon la politique du
  dépôt.
