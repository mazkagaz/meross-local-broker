# ADR 001 — Moteur de profils partagé entre l’intégration et le broker

- **Statut** : accepté
- **Date** : 2026-11-22

## Contexte

Les profils d’appareils sont compilés deux fois : par l’intégration Home
Assistant pour créer les entités, et par le broker pour l’aperçu, la
simulation et le catalogue. Deux implémentations divergentes produiraient des
entités, des valeurs ou des commandes différentes pour le même profil, ce qui
rendrait la page de tuning trompeuse.

## Décision

Les modules purs du moteur (`compiler`, `constants`, `match`, `models`,
`paths`, `registry`, `runtime`) sont extraits dans un paquet canonique sans
dépendance Home Assistant. Le broker embarque une copie **octet pour octet**
dans `profile_engine/`, générée par `tools/sync_profile_engine.py`.

- La provenance (commit de l’intégration et hashes) est enregistrée dans
  `profile_engine/UPSTREAM.md`.
- La CI broker épingle le commit de l’intégration, vérifie la synchro des
  fichiers puis exécute les tests de parité.
- Les tests compilent tout le catalogue et rejouent des trames MRS100 de
  référence dans les deux artefacts.
- Les profils déclarent `requires_engine` pour refuser un moteur trop ancien.

## Conséquences

- Un seul comportement de compilation entre Home Assistant et le broker.
- Le broker reste autonome : aucune importation de l’intégration à
  l’exécution, aucune dépendance Home Assistant.
- Toute évolution du moteur passe par l’intégration, puis par une nouvelle
  exécution du script de synchronisation et la mise à jour du commit épinglé.
- Les types et la syntaxe du moteur doivent rester compatibles avec les
  environnements cibles du broker et de l’intégration.

## Fraîcheur du pin et auto-maintenance

La source de vérité de la fraîcheur est le contenu de `custom_components/meross_local_cloud/profiles` sur `main` du dépôt cloud, pas l'identité du commit de `main` ni un tag. Le pin vise le merge commit de `main` ayant amené le dernier changement du moteur ; la contrainte de merge commit de `tools/profile_engine_pin.py` exclut un squash-merge côté cloud.

Le contrôle de fraîcheur est exécuté par `python tools/profile_engine_pin.py --freshness --cloud <clone-cloud>` : dans le job `tests` de la CI broker, dans le workflow planifié quotidien `pin-freshness.yaml` (05:30 UTC) et dans le preflight local. Il compare les hashes des fichiers de `FILES` entre le pin et `origin/main`, vérifie que le répertoire `profiles/` ne contient aucun fichier inconnu hors `IGNORED_FILES` et vérifie l'auto-maintenance des fichiers de `FILES` (aucun import `from ..` ou `import ..` hors commentaire ou docstring). Un échec `PIN-STALE` liste les fichiers dérivés, inconnus, manquants ou non auto-contenus, indique le dernier commit moteur et affiche la remédiation `python tools/profile_engine_pin.py --apply --cloud-pr <numéro de la PR cloud>`.

`IGNORED_FILES` se limite à `__init__.py` (artefact d'empaquetage du cloud, le broker possède son propre `profile_engine/__init__.py`). `scheduler.py` a été déplacé hors de `profiles/` côté cloud (orchestration runtime propre à l'intégration, racine du paquet) à la résolution de https://github.com/mazkagaz/meross-local-cloud/issues/198 : il n'est plus dans `profiles/` ni dans `IGNORED_FILES`. `profiles/` ne contient que les modules du moteur partagé listés dans `FILES` (auto-contenus, copiés octet pour octet) ainsi que le wrapper `__init__.py` ; tout module propre à l'intégration vit hors de `profiles/`, et le contrôle de fraîcheur signale tout autre fichier comme « unknown ».

Le contrôle de parité octet pour octet `tools/sync_profile_engine.py --check` contre le commit épinglé reste bloquant et inchangé. Le contrôle de fraîcheur compare des hashes et n'échoue pas sur l'écart d'identité de commit ni sur la ligne `UPSTREAM.md`. `test_release_pins_match` (`RELEASE-COMPATIBILITY.md` §7) reste une sémantique distincte et n'est pas fusionné avec ce contrôle.

## Alternatives écartées

- **Dupliquer le moteur dans le broker** : dérive garantie et tests de parité
  impossibles à maintenir.
- **Importer l’intégration à l’exécution** : dépendance lourde à Home
  Assistant et couplage des cycles de livraison.
- **Sous-module Git** : complexité de build et de distribution pour un besoin
  de copie statique épinglée.
