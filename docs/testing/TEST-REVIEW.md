# Revue des tests — broker, intégration, pairer

**Date :** 2026-12-02  
**Statut :** revue terminée, actions reportées dans les roadmaps des trois dépôts.

## Périmètre et méthode

- inventaire statique des fichiers et fonctions de test ;
- lecture des workflows CI et des gates (feature tests, roadmap, docs) ;
- mesure de la couverture broker en local, source seule ;
- lecture du rapport JaCoCo existant du pairer ;
- lecture du seuil de couverture et des exclusions de l'intégration ;
- aucun test cloud/pairer réexécuté, aucune analyse de flakiness sur l'historique.

## Synthèse

| Dépôt       | Fichiers de test |                              Tests | Couverture                               | Garde-fous                                               |
| ----------- | ---------------: | ---------------------------------: | ---------------------------------------- | -------------------------------------------------------- |
| Broker      |               34 |                                322 | 80 % lignes (mesure locale)              | Unitaires, E2E Docker réel, gates CI, roadmap, docs      |
| Intégration |               39 |                     ~239 fonctions | Seuil CI 85 %, avec exclusions           | Unitaires, 7 fichiers fonctionnels, HACS/hassfest, gates |
| Pairer      |               27 | 63 (54 unitaires + 9 instrumentés) | 21,9 % lignes / 15,7 % branches (JaCoCo) | Unitaires, émulateur, lint, JaCoCo, gates                |

Les trois dépôts ont une vraie base de tests. Les faiblesses principales sont les
gates de tests contournables, des seuils de couverture incohérents, l'absence de
tests post-merge et une validation matérielle non automatisée.

## Broker

### Points forts

- 322 tests, dont un E2E Docker avec vrai broker MQTT/TLS, simulateur MRS100,
  Home Assistant, tuning et capture.
- Les réponses de session `Bind` / `Clock` / `ConsumptionConfig` sont vérifiées.
- Sécurité couverte : authentification, intégrité MQTT, redaction, rate limit,
  TLS/CA.
- Profils, compilateur, signatures et captures MRS100/MSS110/MSS310/MSL610.

### Couverture faible ou nulle

| Module                                                           | Couverture |
| ---------------------------------------------------------------- | ---------: |
| `mdns_register.py`                                               |        0 % |
| `model/shared.py`                                                |        0 % |
| `profile_engine/registry.py`                                     |       30 % |
| `s6.py`                                                          |       40 % |
| `blueprints/hub.py`                                              |       52 % |
| `supervisor_network.py`                                          |       59 % |
| `profile_engine/compiler.py`                                     |       66 % |
| `broker_agent.py`                                                |       73 % |
| `authentication.py`, `db_helper.py`, `profile_engine/runtime.py` |       75 % |
| `blueprints/devs.py`                                             |       79 % |

`s6.py`, `supervisor_network.py` et une partie de `mdns_register.py` sont des
chemins d'entrypoint/supervision partiellement couverts par les jobs CI.

### CI

- `Tests` ne tourne que sur PR avec `code == true`.
- Sur `main`, les tests sont `skipped` ; seuls `Docs`, `Changes`, `Version` et le
  gate tournent.
- `E2E Docker`, `Image`, `Supervisor`, `Standalone` et `Web UI` sont
  conditionnels.
- Le gate final accepte les jobs `skipped`.

### Faiblesses de test

- Le gate « feature tests » vérifie seulement qu'un fichier unitaire et un
  fichier fonctionnel ont changé. Il ne vérifie ni la couverture, ni le lien
  avec le code modifié.
- La migration paho 2 a satisfait le volet fonctionnel avec une assertion de
  version dans `run.sh`, pas avec un nouveau comportement testé.
- Les greps de style Web UI dans `run.sh` sont fragiles et ne testent pas un
  comportement.

## Intégration

### Points forts

- ~239 fonctions de test, dont 7 fichiers fonctionnels.
- Bonne couverture du moteur de profils : compilateur (78 tests), entités (43),
  runtime (34), matching (24), registre (21), chemins (16).
- Tests D5, contrats broker, config flow, TLS, diagnostics, réparations,
  redaction.
- CI avec seuil 85 %, HACS, hassfest et gate de tests fonctionnels.

### Limites

- Le seuil 85 % exclut les plateformes d'entités (`cover.py`, `light.py`,
  `switch.py`, `sensor.py`, etc.) et tout `vendor/`.
- `Tests` ne tourne que sur PR avec `code == true` ; sur `main`, il est
  `skipped`.
- Les tests fonctionnels utilisent des profils/familles simulés ; pas d'appareil
  réel.
- MSS305 : tests ajoutés et validation matérielle confirmée le 2026-12-04
  ([#52](https://github.com/mazkagaz/meross-local-cloud/issues/52)) ; MSS310 :
  validation matérielle en cours
  ([#45](https://github.com/mazkagaz/meross-local-cloud/issues/45)).
- `D5-VALIDATION.md` est encore à la version 3.1.4, avec seulement MSS110 cochée.

## Pairer

### Points forts

- 54 tests unitaires et 9 tests instrumentés.
- Couverture des couches pures : protocole BLE, pairing, TLS, découverte broker,
  stockage sécurisé, biométrie, cycle de vie UI.
- CI : tests unitaires, lint, assemble debug/release, JaCoCo, smoke instrumenté
  sur émulateur.
- Gate unitaire + instrumenté et garde-fou roadmap.

### Limites

- Couverture réelle : 21,9 % lignes, 15,7 % branches, avec un plancher JaCoCo à
  21 %.
- Tests instrumentés sur émulateur uniquement ; aucun appareil réel en CI.
- Parcours UI, stockage, erreurs BLE et cas dégradés peu couverts.
- Aucun test de famille d'appareil réelle ; le MRS100 reste la référence
  manuelle.
- Même gate path-based que les autres dépôts.

## Transversal

1. **Gates de tests contournables** : vérification de chemins, pas de couverture
   ni de pertinence. Un test cosmétique suffit.
2. **Seuils incohérents** : 80 % mesurés côté broker, 85 % avec exclusions côté
   intégration, 21 % côté pairer.
3. **Tests PR-only** : aucun test sur `main` après fusion.
4. **Validation matérielle non automatisée** : angle mort pour MSS305/MSS310 et
   les autres familles ; `D5-VALIDATION.md` est obsolète.
5. **Tests d'intégration réels** : le broker a un E2E réel ; l'intégration et le
   pairer reposent sur des simulations/émulateurs.
6. **Tests fragiles** : greps de style centralisés et étiquetés, assertions de
   version documentées comme contrats de packaging (T-B6) ; quelques sleeps
   restent dans l'E2E.

## Actions de roadmap

Les identifiants ci-dessous sont repris dans les roadmaps.

| ID   | Priorité | Action                                                                                                                 |
| ---- | -------- | ---------------------------------------------------------------------------------------------------------------------- |
| T-B1 | P0       | Renforcer le gate de tests : couverture différentielle ou lien test/module                                             |
| T-B2 | P0       | Tester ou supprimer `mdns_register.py` (0 %)                                                                           |
| T-B3 | P1       | Couvrir les chemins d'erreur de `broker_agent`, `db_helper`, `authentication`, `profile_engine/compiler` et `registry` |
| T-B4 | P1       | Ajouter un passage de tests post-merge sur `main` ou une merge queue                                                   |
| T-B5 | P2       | Uniformiser les seuils et rapports de couverture entre les trois dépôts                                                |
| T-B6 | P2       | Remplacer ou étiqueter les tests fragiles (style Web UI, versions)                                                     |
| T-C1 | P0       | Renforcer le gate de tests de l'intégration                                                                            |
| T-C2 | P0       | Mettre à jour `D5-VALIDATION.md` et la matrice de validation matérielle                                                |
| T-C3 | P1       | Revoir les exclusions de couverture des plateformes d'entités                                                          |
| T-C4 | P1       | Ajouter les tests MSS305 quand le support arrive ([#52](https://github.com/mazkagaz/meross-local-cloud/issues/52))     |
| T-C5 | P1       | Valider MSS310 sur matériel réel ([#45](https://github.com/mazkagaz/meross-local-cloud/issues/45))                     |
| T-C6 | P1       | Ajouter un passage de tests post-merge ou une merge queue                                                              |
| T-P1 | P0       | Relever progressivement le plancher JaCoCo (21,9 % lignes / 15,7 % branches)                                           |
| T-P2 | P0       | Renforcer le gate de tests du pairer                                                                                   |
| T-P3 | P1       | Couvrir pairing, BLE, TLS et stockage sécurisé                                                                         |
| T-P4 | P1       | Définir une matrice de validation matérielle                                                                           |
| T-P5 | P1       | Ajouter un passage de tests post-merge ou une merge queue                                                              |
| T-P6 | P2       | Documenter les limites émulateur et les tests fragiles                                                                 |

## Limites

- Couverture broker mesurée localement ; couvertures intégration et pairer issues
  des seuils CI et du rapport JaCoCo existant, sans réexécution complète.
- Les tests cloud/pairer n'ont pas été relancés.
- Aucune analyse de flakiness sur l'historique CI.
