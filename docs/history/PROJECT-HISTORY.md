# Meross Local Suite — historique des changements importants

**Français** · [English](PROJECT-HISTORY.en.md)

**Last verified:** 2026-12-06.

**Périmètre :** les trois dépôts `meross-local-broker`,
`meross-local-cloud` et `meross-local-pairer`.

## Méthode et limites

Cette synthèse s’appuie sur :

- les commits et tags des trois dépôts ;
- les changelogs broker, cloud et pairer ;
- `docs/ROADMAP.md`, `docs/SUPPORT.md` et les documents d’architecture ;
- les releases GitHub.

Les trois dépôts ont été initialisés le **2026-11-15**. L’historique antérieur
à cette date n’est pas couvert. Les dates ci-dessous sont celles des tags ou
des commits de référence. Les versions intermédiaires ne sont pas toutes
listées : ce document retient les étapes structurantes, pas chaque patch.

**Vérification au 2026-12-06 :** les dates du tableau des jalons ont été
recoupées avec les dates des tags Git. Les jalons HACS, F-Droid et captures
proviennent aussi de la mémoire projet et des documents de release.

## En résumé

Le projet est passé en trois semaines d’un fork local à une pile complète :

1. **appairage local** d’un appareil Meross ;
2. **broker MQTT/TLS** local avec API HTTPS et administration ;
3. **intégration Home Assistant** pilotée par un catalogue de profils signé ;
4. **télémétrie** générique : polling, horloge et énergie ;
5. **industrialisation** : Docker autonome, CI, releases, documentation et
   validation matérielle.

Le cœur architectural est stable depuis la version cloud **3.0.0** : le broker
fournit les profils, l’intégration crée les entités, et le pairer ne sert qu’à
l’appairage initial. Les évolutions suivantes ont surtout porté sur la
couverture des appareils, la télémétrie, la sécurité et la fiabilité.

## Chronologie

### 2026-11-15 — fork local et renommage

- Initialisation des trois dépôts.
- Renommage en **Meross Local Broker**, **Meross Local Cloud** et
  **Meross Local Pairer**.
- Premier appairage local sans compte Meross.
- Support initial du **MRS100**.
- Pairer **1.0.0** : première version stable, appairage vers un broker MQTT
  local, suppression de la dépendance `checkview`, préparation F-Droid.
- Cloud : base du fork, formulaire local et correction du flux mDNS.

### 2026-11-16 à 11-19 — première pile locale stable

- **Pairer 2.0.0** (2026-11-16) : passage local-only grand public ;
  appairage AP Wi-Fi et Bluetooth LE, HTTPS 2004, MQTT/TLS 2001, certificat
  épinglé, découverte mDNS, suppression du champ MFA inutile.
- **Cloud 2.0.0** (2026-11-18) : HTTPS et CA locale obligatoires ; suppression
  des options de contournement de certificat.
- **Broker 1.0.0** (2026-11-19) : première version stable ; HTTPS 2004 pour le
  LAN, 2003 réservé à l’ingress, CA locale épinglée, surface d’options réduite.

C’est la base du modèle « aucun compte Meross, aucun cloud Meross ».

### 2026-11-20 à 11-22 — bascule vers les profils

- Cloud **2.5.0-beta.1** puis **3.0.0-beta.1 à beta.4** : validation du backend
  de profils.
- **2026-11-20** : `profile_entities_only` est accepté après vérification
  fonctionnelle ; le tuning MRS100 est explicitement reporté à la fin.
- **Cloud 3.0.0** (2026-11-21) : suppression de `meross_iot`, du manager
  historique et des patches ; toutes les entités viennent du catalogue de
  profils du broker. `paho-mqtt` devient la seule dépendance runtime.
- **Broker 1.3.0** (2026-11-21) : catalogue D2b complet, 19 profils ;
  multiprises, capteurs, garage, purificateur, sprinkler, compteurs,
  thermostats, etc.
- **Cloud 3.1.0** (2026-11-21) : catalogue D2b côté intégration (moteur de
  profils 2.4), canaux dynamiques, `state.select`, `on_values`, sous-appareils.
- **Broker 1.4.0** (2026-11-22) : moteur de profils partagé avec l’intégration,
  API de tuning, page de tuning, capture, simulation et commandes typées.
- **Cloud 3.2.x** : mode `slider`/`box` des entités `number`, stabilité des
  volets, persistance d’état.
- **Cloud 4.0.0** (2026-11-22) : changement de domaine
  `meross_cloud` → `meross_local_cloud`, migration de config entry.
- Pairer 2.1.0 : vérification des mises à jour et identité visuelle unifiée.
- **F-Droid** (2026-11-21) : la merge request pairer `!58475` est fermée par
  le reviewer — template non suivi et dépôt maintenu depuis moins de trois
  mois. Resoumission prévue après le **2027-02-15**.

C’est la bascule architecturale majeure : le profil devient la source de vérité
des entités, plus le code spécifique par appareil.

### 2026-11-23 à 11-28 — durcissement et Docker

- Cloud **4.0.3** : diagnostics expurgés (`user_email`, `user_id`).
- Cloud **4.0.4** (2026-11-26) : support **Home Assistant Container**,
  formulaire manuel avec ports préremplis, correction du chargement paho.
- Cloud **4.0.6 / 4.0.7** : MSL610, température de couleur, luminosité et
  couleur fiables ; persistance du mouvement des volets.
- Cloud **4.0.8** (2026-11-28) : avertissement non bloquant sur un changement
  de CA, compatibilité avec les API de registre HA antérieures, corrections de
  transport et de cycle de vie.
- Broker **1.5.0** (2026-11-26) : mode **autonome Docker** sans Supervisor,
  admin configurable, bundle `deploy/`, healthcheck.
- Broker **1.6.0** (2026-11-26) : Web UI Angular 22.3, 0 vulnérabilité npm.
- Broker **1.6.1 à 1.6.3** : profils MSL610, MSS110, corrections MQTT.
- Broker **1.7.0** (2026-11-29) : sécurité MQTT, redaction, capture sanitisée,
  auth admin via nginx, MSS110 validée firmware 2.2.4, corrections MSS310.
- Pairer **2.2.0** : Android 7.0 minimum, navigation et Gradle modernisés.
- Pairer **2.3.0** (2026-11-28) : HTTPS obligatoire, confirmation du broker
  mDNS avec empreinte, AES-256-GCM et Keystore, validation stricte des
  credentials.
- **HACS** (2026-11-26) : la PR de listing par défaut
  [hacs/default#14768](https://github.com/hacs/default/pull/14768) est
  fusionnée ; l’intégration devient découvrable sans dépôt personnalisé.

### 2026-11-29 à 12-02 — validation MRS100 et sécurité

- Cloud **4.0.9** (2026-11-30) : rétroéclairage MRS100, niveau 1–100,
  mouvement, cible et `stoppedBy`.
- Pairer **2.4.0** (2026-11-29) : Java 17, OkHttp 5, validation réelle Wi-Fi
  et BLE.
- Pairer **2.5.0** (2026-11-29) : verrouillage biométrique, clé de session
  Keystore, sécurité Wi-Fi multi-BSSID.
- Pairer **2.5.1** (2026-12-02) : correctifs de robustesse.
- **Captures** (2026-11-30) : décision de conserver l’historique UUID ancien
  accepté, mais de pseudonymiser les futures captures.
- Broker **1.8.0** (2026-12-02) : paho-mqtt 2.2.0, SQLAlchemy 2.1.9,
  Mosquitto 2.1.2, go-auth 3.0.0, Node 24.
- Broker **1.7.x** : série de correctifs MRS100, MSS310, profils et UI.

### 2026-12-03 à 12-06 — télémétrie et fiabilité

- **Broker 1.9.0** (2026-12-03) : schéma de profils **v3**, `content`
  obligatoire, politique de polling, suivi d’horloge, énergie générique
  total/jour/heure, persistance, profil **MSS305**.
- **Cloud 4.1.0** (2026-12-03) : télémétrie des profils, MSS305, diagnostic
  d’horloge, énergie persistante.
- **Broker 1.9.1 / Cloud 4.1.1** (2026-12-03) : `sensor_fast` à 5 s.
- **Broker 1.9.2** (2026-12-04) : règles d’heure actives et resynchronisation.
- **Broker 1.9.3** (2026-12-05) : secret Local Agent persistant et rotation.
- **Broker 1.10.0** (2026-12-05) : Debian trixie, Python 3.13, runtime
  non-root, image multi-stage réduite, rotation dans Configuration.
- **Broker 1.10.1** (2026-12-05) : téléchargement complet des logs.
- **MSS305 validée matériellement** (2026-12-04, firmware 8.3.15).
- **Broker 1.10.2** (2026-12-05) : correction de la sérialisation TLS du Local
  Agent (`loop_start()`, supervision du thread paho), validée 54 minutes sans
  drop `_agent`.
- **Cloud 4.1.2** (2026-12-06) : reprise automatique du backend de profils
  après un démarrage HAOS où le broker n’est pas encore prêt.
- **Première contribution externe** (2026-12-06) : la PR cloud
  [#98](https://github.com/mazkagaz/meross-local-cloud/pull/98) de
  `jamesyshd19-cmyk` est fusionnée ; elle ferme la good first issue
  [#92](https://github.com/mazkagaz/meross-local-cloud/issues/92) et documente
  la suppression/réajout d’une entrée Home Assistant.
- Docs : tables de compatibilité générées, catalogue de support, pages HACS,
  parcours contributeur, bonnes premières contributions.
- **EM06P / Refoss** : dossier de recherche hors dépôt, documentation
  uniquement ; aucun support ni code.

## Décisions structurantes

### 1. Pile locale complète

Trois composants, une seule chaîne :

- le **pairer** associe l’appareil au broker local ;
- le **broker** porte MQTT/TLS, l’API HTTPS, les profils et l’administration ;
- l’**intégration** porte les entités Home Assistant.

Aucun compte Meross ni service cloud Meross n’est nécessaire au fonctionnement
quotidien.

### 2. Profils comme source de vérité

Depuis cloud 3.0.0, un appareil sans profil ne crée pas d’entités : une
réparation explicite est levée. Le catalogue est signé, versionné et partagé
entre broker et intégration. Le moteur de profils est épinglé et comparé en CI.

### 3. Télémétrie générique

Le schéma v3 impose `content` par namespace. Le polling est dérivé du contenu
(`sensor_fast` 5 s, `sensor_slow`/`history` 300 s, `control`/`state` pilotés
par PUSH). L’horloge et l’énergie sont traitées génériquement, avec
persistance par identité stable.

### 4. Sécurité locale

- HTTPS 2004 et MQTT/TLS 2001 ;
- CA locale épinglée par l’intégration et le pairer ;
- admin broker réservé à l’ingress ou à une boucle locale ;
- services non-root, Mosquitto/go-auth modernisés ;
- redaction des logs et diagnostics ;
- Local Agent en thread réseau dédié depuis 1.10.2.

### 5. Deux modes d’installation

- add-on Home Assistant OS / Supervised ;
- broker autonome Docker pour Home Assistant Container, avec admin locale et
  ports MQTT/HTTPS fixes.

### 6. Validation et releases

- profils livrés ≠ validation matérielle ;
- matrice de support séparée du catalogue ;
- tests unitaires, fonctionnels, E2E Docker/Supervisor, gate de couverture ;
- releases GitHub automatiques sur tag ;
- documentation EN/FR pour les utilisateurs, documentation technique en
  français.

## Jalons de version

| Date       | Broker | Cloud  | Pairer        | Jalon                                      |
| ---------- | ------ | ------ | ------------- | ------------------------------------------ |
| 2026-11-15 | alpha  | 1.3.13 | 1.0.0         | fork local, renommage, MRS100              |
| 2026-11-16 | —      | —      | 2.0.0         | pairer local-only, Wi-Fi/BLE               |
| 2026-11-18 | —      | 2.0.0  | —             | HTTPS/CA obligatoires                      |
| 2026-11-19 | 1.0.0  | —      | —             | première stable broker                     |
| 2026-11-21 | 1.3.0  | 3.0.0  | 2.1.0         | profils obligatoires, catalogue D2b        |
| 2026-11-22 | 1.4.0  | 4.0.0  | —             | moteur partagé, tuning, domaine HA         |
| 2026-11-26 | 1.5.0  | 4.0.4  | —             | Docker autonome, HA Container              |
| 2026-11-28 | —      | 4.0.8  | 2.3.0         | avertissement CA, pairer chiffré           |
| 2026-11-29 | 1.7.0  | —      | 2.4.0 / 2.5.0 | sécurité MQTT, MSS110, biométrie           |
| 2026-11-30 | —      | 4.0.9  | —             | rétroéclairage/mouvement MRS100            |
| 2026-12-02 | 1.8.0  | —      | 2.5.1         | paho 2, Mosquitto 2.1, durcissement pairer |
| 2026-12-03 | 1.9.0  | 4.1.0  | —             | schéma v3, télémétrie, MSS305              |
| 2026-12-05 | 1.10.2 | —      | —             | non-root, logs, correctif TLS              |
| 2026-12-06 | —      | 4.1.2  | —             | reprise après redémarrage HAOS             |

## État au 2026-12-06

| Composant           | Version    |
| ------------------- | ---------- |
| Meross Local Broker | **1.10.2** |
| Meross Local Cloud  | **4.1.2**  |
| Meross Local Pairer | **2.5.1**  |

Support matériel :

- **MRS100** : référence, validée ;
- **MSS110** : validée firmware 2.2.4 ;
- **MSL610** : validée ;
- **MSS305** : validée firmware 8.3.15 ;
- **MSS310** : en cours, capture de consommation et confirmation matérielle
  encore attendues ;
- **MSS510X / MSG100** : retour communautaire, non reproduit en interne ;
- **autres familles** : profils livrés, validation matérielle non faite.

Le catalogue broker contient **21 profils**. La matrice de support et le
catalogue sont générés et contrôlés en CI.

## Points ouverts

- validation matérielle MSS310 (#45) ;
- EM06P/Refoss : documentation uniquement, aucune décision de support ;
- HACS : vérifier la propagation du feed et de l’icône marketplace ;
- F-Droid : resoumission après 2027-02-15 ;
- CI-5 : réduction des coûts de préparation CI ;
- UX-1 : compteur de mismatches MQTT et période d’observation avant
  `mqtt_integrity_enforce`.

## Sources principales

- Broker : `meross_local_broker/CHANGELOG.md` et `.fr.md`, tags `v1.0.0` à
  `v1.10.2`, `docs/ROADMAP.md`, `docs/SUPPORT.md`.
- Cloud : `CHANGELOG.md`, tags `v1.3.13` à `v4.1.2`.
- Pairer : `CHANGELOG.md`, tags `v0.1.0` à `v2.5.1`.
- Documentation : `docs/architecture`, `docs/design/PROFILE-TELEMETRY.md`,
  `docs/operations/RELEASING.md`, `docs/testing`.

Ce document est une synthèse : le changelog de chaque dépôt reste la référence
exhaustive version par version.
