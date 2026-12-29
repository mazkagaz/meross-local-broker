[English](https://github.com/mazkagaz/meross-local-broker/blob/main/meross_local_broker/CHANGELOG.md) · **Français**

# Changelog (français)

Historique français. La version anglaise courante est dans [CHANGELOG.md](https://github.com/mazkagaz/meross-local-broker/blob/main/meross_local_broker/CHANGELOG.md).

## 2.5.0 — cycle de vie du token de session, corrections de versions de profils et durcissement CI

### Cycle de vie du token de session

- porter le TTL absolu du token de session de 30 à **180 jours** (le TTL d’inactivité de 7 jours et l’intervalle de touch de 1 heure sont inchangés) ;
- ajouter `POST /v1/Auth/session` (authentifié) retournant `session_expires_at` et `session_idle_expires_at` en ISO 8601 UTC pour permettre à l’intégration d’alerter avant expiration ;
- ajouter `POST /_admin_/auth/revokeAll` (admin) pour révoquer d’un coup tous les tokens de session du compte local, et journaliser un événement `USER_TOKENS_REVOKED` ;
- rendre la lecture du token read-only et ajouter un helper de suppression en masse pour la révocation.

### Web UI

- ajouter un bouton **« Revoke all sessions »** sur la page compte (carte maintenance de l’agent) avec une boîte de confirmation ; il appelle `POST /_admin_/auth/revokeAll` et avertit que l’intégration et le pairer devront se reconnecter.

### Profil

- corriger les anomalies de version des profils `mss425f` / `meross.mss.v4s` et imposer le format de version `YYYY.MM.rev`.

### CI et outillage

- réactiver les blocs de vérification E2E dormants et protéger les heredocs Docker ;
- faire en sorte que le générateur de résumé de support rapporte un résumé d’appareils vide et retrouve son mode exécutable ;
- prendre en charge les PR de fork dans la CI (`base.sha` obsolète et secret Docker Hub manquant).

### Compatibilité

- les tokens de session vivent désormais jusqu’à **180 jours** au lieu de 30 ; l’expiration d’inactivité de 7 jours est inchangée ;
- `POST /v1/Auth/session` est consommé par l’intégration **5.5.0** pour l’alerte d’expiration ; les intégrations plus anciennes ne sont pas affectées ;
- appairage recommandé : broker **2.5.0** avec l’intégration **5.5.0**.

## 2.4.0 — moteur de profils 3.4.0, modules optionnels et mss.v4s

### Profil

- ajouter le profil générique `meross.mss.v4s` version `2027.1.0` pour les appareils `mss`, `mss2` et `mss3` ;
- exiger `Appliance.Control.ToggleX`, exposer l’interrupteur sur le canal 0 et garder `meross.toggle@3` obligatoire ;
- rendre `meross.energy@3` optionnel : puissance, tension, courant et consommation ne sont exposés que si `Appliance.Control.Electricity` est présent ;
- conserver les profils exacts prioritaires sur le profil générique et laisser inchangés les profils schéma 3 `mss`, `mss.optional`, `mss305`, `mss310`, `mss110` et `mss5`.

### Moteur de profils

- synchroniser le moteur partagé sur le moteur de profils **3.4.0** ;
- prendre en charge les modules optionnels du schéma 4 déclarés dans le profil (`optional: true` sur un module à templates liés) ;
- activer un module optionnel seulement si tous ses groupes de capabilities sélectionnent un candidat ; les abilities inconnues conservent la sélection optimiste ;
- réserver et consommer les identités des modules optionnels inactifs, les omettre de `compiled.modules` et de `module_behaviors`, et ignorer l’énergie dérivée ;
- refuser un module optionnel sur un builder ou un module mono-capability legacy et exiger `requires_engine >=3.4.0` dès que la clé est présente ;
- distinguer dans le cache de `ProfileCompiler` les abilities inconnues (`None`) d’un ensemble d’abilities vide explicite.

### Tests

- ajouter la couverture compilateur, parité, lint et runtime Docker des modules optionnels ;
- ajouter la couverture catalogue, matching, compilateur et parité broker/intégration de `meross.mss.v4s` avec et sans Electricity ;
- conserver les profils existants et les identités d’entités inchangés.

### Compatibilité

- le moteur 3.3 et les versions antérieures rejettent les profils qui utilisent la clé `optional` et ignorent `meross.mss.v4s` via `requires_engine >=3.4.0`, en conservant le repli schéma 3 ;
- les profils schéma 3 et schéma 4 existants compilent sans changement ;
- l’intégration cloud `5.4.0` embarque le même moteur et la couverture `meross.mss.v4s` ;
- association recommandée : broker **2.4.0** avec l’intégration cloud **5.4.0**.

## 2.3.2 — profil multiprise MSS425f

### Profil

- ajouter le profil `meross.mss425f` version `2026.12.18.1` pour la multiprise MSS425f ;
- exposer six interrupteurs nommés : `Master` sur le canal 0, `Outlet 1` à `Outlet 4` sur les canaux 1 à 4, et `USB` sur le canal 5 ;
- conserver `Appliance.Control.ToggleX` en PUSH uniquement, sans `GET`/`GETACK`, car un GET ToggleX redémarre l’appareil ;
- envoyer le SET ToggleX sous forme d’objet, sans `channel` racine ni liste ;
- conserver le profil historique `meross.mss425` inchangé.

### Compatibilité

- compatible avec les intégrations existantes utilisant le moteur de profils schéma 3 ;
- aucune identité d’entité ni aucun profil modifié pour les autres appareils ;
- l’intégration cloud `5.3.3` ajoute les fixtures et tests de couverture du profil MSS425f.

## 2.3.1 — lumière MXSH0 capacity 5 et repli

### Profil

- passer `meross.msxh0` au profil `2026.12.2` ;
- utiliser le mode natif `capacity: 5` avec `luminance: $brightness` pour RGB lorsque la luminosité est connue ;
- ajouter `set_rgb_fallback` en `capacity: 1` lorsque la luminosité est inconnue ;
- conserver `set_brightness`, `turn_on` et `turn_off` inchangés ;
- ajouter les fixtures de trames réelles pseudonymisées et les tests de capture MXSH0.

### Compatibilité

- mettre à jour l’intégration cloud avant de déployer ce profil ;
- une ancienne intégration peut lever `UnknownToken` avec le nouveau profil si la luminosité d’état MXSH0 est inconnue ;
- aucune entité de réservoir ou de niveau d’eau n’est ajoutée.

## 2.3.0 — moteur de profils 3.3.0 et alignement du plan de correction

### Moteur de profils

- identité `uid` dérivée uniquement de l’identité figée, indépendante du profil
  et du module ;
- manifestes complets des modules et capabilities avec les valeurs par défaut ;
- hash de contrat reproductible depuis le manifeste publié ;
- validation des manifestes générés contre les schémas JSON ;
- validation des options, priorités et égalités de capabilities ;
- builder et énergie via `EntityPlan`, avec rejet des collisions ;
- vérification de `min_engine`, des identités orphelines, des identités `raw`
  et de la plateforme liée ;
- application des exceptions de namespaces, des quirks, du filtrage firmware et
  de l’activation des modules ;
- rejet d’un `schema_version` inconnu, d’un `requires_engine` absent ou
  invalide, et d’un namespace consommé inconnu.

### Tests

- `uid` inclus dans les comparaisons de parité broker et intégration ;
- tests méta empêchant le retour du masquage de `uid` ;
- couverture du repli schéma 3 conservée.

### Portée

- aucun profil générique de famille n’est livré ;
- aucune migration de profil n’est effectuée ;
- H3/H4 restent hors périmètre ;
- la revue des profils est suivie séparément via PROF-1..PROF-4.

### Compatibilité

- les profils schéma 3 restent pris en charge ;
- les profils schéma 4 nécessitent le moteur correspondant ;
- aucun changement d’identité d’entité Home Assistant n’est attendu.

## 1.10.0 — Debian trixie, runtime non-root et rotation dans Configuration

- **Plateforme**
  - image basée sur **Debian trixie 13.8** et **Python 3.13.5** ;
  - construction **multi-stage** : compilateurs, sources et Go restent dans le
    builder ; l’image finale n’embarque plus la chaîne de compilation et passe
    d’environ 1,76 Go à 305 Mo ;
  - digests des images de base et commits Mosquitto/go-auth/disconnections
    épinglés ; Go fourni par trixie ;
  - `dbus-python` remplacé par le paquet Debian `python3-dbus` ;
    `asyncio-mqtt`, inutilisé, supprimé ;
- **Sécurité runtime**
  - API et Local Agent exécutés sous l’utilisateur `meross` ;
  - master et workers nginx sous `www-data` ;
  - Mosquitto sous `mosquitto` ;
  - s6 reste le superviseur root et prépare les ressources avant de réduire les
    privilèges ;
  - fichiers d’authentification go-auth déplacés dans `/data/auth`, lisibles par
    le groupe `mosquitto` ; l’API non-root peut les régénérer ;
  - droits de `/data`, de la base, du secret, des captures et des overrides
    alignés sur `meross` au démarrage ;
- **Journalisation**
  - horodatage natif de Mosquitto activé en supprimant le
    `log_timestamp false` final ; format par défaut du paquet conservé ;
- **Web UI**
  - le bouton « Rotate Local Agent secret » quitte Home et rejoint la carte
    **Local Agent** de la page Setup ; il reste masqué dans le wizard guidé ;
- **Tests**
  - vérifications fonctionnelles de l’UID effectif des quatre services ;
  - CI : **427 passed, 52 subtests**, couverture **83,49 %** ; E2E Docker,
    Supervisor, Standalone et builds amd64/aarch64 verts ;
- ACL `_agent` inchangée ; sa réduction et l’investigation des logs horodatés
  restent suivies séparément.

## 1.9.3 — secret persistant du Local Agent

- le mot de passe du Local Agent est créé une seule fois dans
  `/data/agent.secret` (`0600`) et réutilisé ; un redémarrage du seul agent ne
  casse plus l’authentification Mosquitto ;
- `auth.pw` est généré en `cont-init`, avant Mosquitto, au format PBKDF2
  attendu par go-auth ; le secret n’est plus passé en argument de commande ;
- `broker.sh` transmet `--password-file` et n’écrit plus de mot de passe
  aléatoire à chaque démarrage ;
- réparation automatique si le secret disparaît ou est invalide : recréation,
  redémarrage contrôlé de MQTT et cooldown anti-boucle ;
- rotation explicite depuis le WebUI (`/_admin_/agent/rotate-secret`) :
  arrêt de l’agent, nouvelle clé, redémarrage MQTT, redémarrage de l’agent ;
- `agent.secret` exclu des sauvegardes de l’add-on ; documentation Docker pour
  les sauvegardes et les permissions du volume ;
- ACL de l’agent inchangée dans cette version ; sa réduction reste prévue
  séparément ;
- migration sans réappairage : le secret est créé au premier démarrage après
  mise à jour ; un redémarrage complet est nécessaire si l’installation est
  déjà bloquée ;
- moteur de profils **2.7.0** inchangé ;
- tests broker : **420 passed, 1 skipped, 45 subtests**, couverture **83,50 %**.

## 1.9.2 — règles d’heure actives

- correction du `timeRule` envoyé aux appareils : la première entrée est
  désormais la dernière transition à ou avant l’instant courant, suivie des
  transitions futures sur 10 ans ;
- ajout d’une règle courante pour les fuseaux sans changement d’heure ;
- `needs_time_sync` vérifie la couverture de la règle active, son offset/DST,
  l’ordre des entrées et la prochaine transition : un appareil qui déclare le
  bon fuseau mais une liste future-only est corrigé ;
- test E2E Docker : le simulateur reproduit la liste future-only observée avec
  le MSS305 ([issue #52](https://github.com/mazkagaz/meross-local-cloud/issues/52))
  et vérifie que le broker renvoie une règle active ;
- MSS305 validé matériellement le 2026-12-04 (firmware 8.3.15) : mesures et
  énergie confirmées ;
- moteur de profils **2.7.0** inchangé ;
- tests broker : **403 passed, 1 skipped, 45 subtests**.

## 1.9.1 — sensor_fast à 5 secondes

- correction de la politique `sensor_fast` : interrogation toutes les **5 s**
  au lieu de 30 s, y compris lorsque `PUSH` est déclaré ;
- surcharge `polling.period_s` toujours prioritaire ;
- moteur de profils **2.7.0** inchangé ;
- tests broker : **370 passed, 1 skipped, 34 subtests**.

## 1.9.0 — télémétrie des profils, énergie et MSS305

- **Profils**
  - schéma v3 : classification `content` obligatoire pour chaque namespace ;
  - migration des 20 profils existants et ajout du profil MSS305 ;
  - validation des profils legacy v1/v2 avec avertissement ;
  - politique de polling dérivée de `content` : `sensor_fast` redemandé
    toutes les 30 s malgré `PUSH`, `control`/`state` pilotés par `PUSH`,
    surcharge possible par un bloc `polling:` explicite ;
  - suivi d’horloge par appareil : dérive lissée, avertissement à 2 s,
    synchronisation active après une dérive persistante supérieure à 5 s,
    timestamps nuls ou boot-relatifs ignorés, bloc `clock` de profil ;
  - énergie dérivée générique : total, jour et heure calculés par intégration
    trapézoïdale de la puissance, bloc `energy` de profil et persistance par
    identité d’appareil ;
  - profils MSS310 et MSS305 : mesure `sensor_fast`, bloc `energy` et profil
    MSS305 embarqué.
- **Home Assistant**
  - ajout de l’URL de documentation de l’add-on pour le lien « Visit page »
    de la page d’information.
- **Web UI**
  - téléchargements de captures, profils et logs : ancre ajoutée au DOM et
    révocation du blob différée de 10 secondes, pour laisser au WebView
    Android de l’application Home Assistant le temps de lire le fichier.
- **Tests**
  - feature-test gate : lien explicite entre chaque module modifié et ses
    tests, avec table de correspondance et exceptions documentées ;
  - couverture unitaire de `mdns_register.py` : arguments CLI, conversion TXT,
    enregistrement, mise à jour et désenregistrement ;
  - test fonctionnel du CLI avec un D-Bus simulé ;
  - suppression des imports inutilisés `sys` et `pkg_resources` ;
  - correction des liens inter-dépôts dans la documentation et les PR passées.

## 1.8.1

- **Broker MQTT**
  - suppression du chevauchement entre l’abonnement `#` et les topics
    spécifiques du Local Agent : les messages ne sont plus livrés deux fois
    et ne déclenchent plus de faux avertissements `replay` ;
  - client MQTT wildcard dédié, créé uniquement pendant une capture `wildcard` ;
  - acquittement de disponibilité avant que la capture ne soit considérée
    démarrée.
- **Tests**
  - vérification exacte des abonnements du Local Agent ;
  - tests du client wildcard, de l’acquittement et de la séparation des sources ;
  - contrôle E2E de l’absence de faux `replay` MQTT.

## 1.8.0

- **Broker MQTT**
  - paho-mqtt `1.x` → `2.2.0` avec l’API de callbacks V2 ;
  - SQLAlchemy `1.x` → `2.1.9`, compatibilité des bases SQLite existantes ;
  - Mosquitto `2.0.10` → `2.1.2` ;
  - go-auth `1.5.0` → `3.0.0`, construit avec Go `1.24.3` ;
  - cJSON requis par Mosquitto 2.1 et websockets intégrés ;
  - options de plugin migrées vers `plugin` / `plugin_opt_*` et backend files
    vers `files_password_path` / `files_acl_path` ;
  - fichiers `auth.pw` / `auth.acl` publiés atomiquement avec des permissions
    lisibles par l’utilisateur `mosquitto` après le drop de privilèges ;
  - racine web normalisée pour que nginx puisse la lire quel que soit l’umask
    du checkout local ;
  - includes Mosquitto 1.x retirés de go-auth et du plugin de déconnexion au
    build, supprimant leurs avertissements de compatibilité avec Mosquitto 2.1.
- **Web UI**
  - toolchain Node 24 et Angular 22.3.
- **Tests**
  - vérifications de version, de plugin et de syntaxe dans le smoke test Docker ;
  - test de configuration du build 4C.

## 1.7.16

- **Broker MQTT**
  - réponse à `Appliance.Control.Bind / SET` avec le `messageId` entrant et `CloudControl` ;
  - réponse au `Clock PUSH` en réutilisant le header entrant ;
  - acquittement du `ConsumptionConfig PUSH` avec le même payload.
- Compatibilité renforcée avec les firmwares Meross récents.
- Tests unitaires et E2E.

## 1.7.15

- **Sécurité et administration**
  - `panel_admin: true` explicite ;
  - page statique de l’UI fermée sur le port HTTPS 2004 hors CIDR Supervisor ;
  - `/v1` et `/ca.crt` restent disponibles sur 2004.
- **Logs**
  - les nouveaux logs source conservent UUID, MAC, IP, e-mails, userId et topics ;
  - les secrets restent masqués à la source ;
  - l’export de capture et le téléchargement redacted conservent la redaction complète.
- **Web UI**
  - icône `domino_mask` pour le téléchargement redacted.
- Tests unitaires, Angular et E2E.

## 1.7.14

- **Web UI**
  - icône de téléchargement brut corrigée (`file_download`) ;
  - nouveau bouton « Download redacted log » avec icône `masks` ;
  - téléchargement redacted via `?redacted=1` ;
  - l’affichage et le téléchargement brut restent inchangés.
- Tests API, Angular et E2E.

## 1.7.13

- **Web UI**
  - lignes de logs compactes sur les quatre onglets ;
  - suppression des blancs générés par le whitespace du template Angular ;
  - suppression du bouton de copie par ligne inutilisable ;
  - toolbar de logs resserrée.
- Tests Angular exécutés dans Chrome et tests E2E.
- Aucun changement d'API publique.

## 1.7.12

- **Web UI**
  - suppression des lignes de logs composées uniquement de codes ANSI ;
  - prise en charge des retours chariot seuls dans les logs ;
  - logs du broker compactés.
- Tests de styles unitaires et E2E.
- Aucun changement d'API publique.

## 1.7.11

- **Web UI**
  - header fixe maintenu au-dessus du contenu ;
  - panneau de capture sticky sous le header ;
  - onglets Material compatibles avec le sticky ;
  - logs compactés : lignes multilignes découpées et lignes vides supprimées ;
  - bouton de copie par ligne inutilisable supprimé ;
  - toolbar de logs resserrée.
- Tests de styles unitaires et E2E.
- Aucun changement d'API publique.

## 1.7.10

- **MRS100**
  - rétroéclairage exposé via `Appliance.Control.Light` ;
  - entité `switch.backlight` ;
  - entité `number.backlight_level` bornée 1–100 ;
  - mapping `stoppedBy` pour les attributs de mouvement ;
  - suppression de `stop_calibration` : la commande n’a aucun effet ;
  - suppression de `calibration_status` : statut stale après quelques heures ;
  - profil `mrs100` **2026.11.6**.
- Tests profils mis à jour.
- Aucun changement d'API publique.

## 1.7.9

- **Capture**
  - points de capture unifiés ;
  - frames `rx` explicites pour les publications device ;
  - sujets `/app/...` classés `app` ;
  - déduplication par message, topic, namespace et méthode ;
  - mode `all` limité aux routes connues ;
  - mode `wildcard` seul autorisé à capter les topics arbitraires ;
  - probe Raw fusionné dans les directions standard.
- Tests unitaires et E2E.
- Aucun changement d'API publique.

## 1.7.8

- **Capture**
  - mode opt-in **Capture all MQTT topics (#)** ;
  - abonnement temporaire au broker via `#`, enregistrement de tous les
    topics pendant la session ;
  - avertissement explicite sur les données potentiellement sensibles ;
  - instrumentation du probe Raw (`probe-tx`, `probe-rx`) ;
  - réponses `from=/_agent` visibles dans la capture.
- Tests unitaires, Angular et E2E.
- Aucun changement d'API publique.

## 1.7.7

- **Tuning**
  - onglet **Devices** renommé **Simple capture** ;
  - onglet **Advanced capture** autonome, avec sélecteur d’appareil ;
  - panneaux de capture compacts et sticky à gauche, un par onglet ;
  - trame JSON finale éditable, prioritaire sur les menus ;
  - `To` renseigné automatiquement à partir du device ;
  - onglet **Audit** supprimé ;
  - réponses Raw `from=/_agent` redirigées vers le canal app.
- Tests API, Angular et E2E.
- Aucun changement d'API publique.

## 1.7.6

- **Tuning**
  - Raw frame déplacé dans un onglet **Advanced** ;
  - champs `from`, `to` et en-tête JSON supplémentaires ;
  - envoi possible avec une origine `/_agent` ;
  - abonnement au canal push utilisateur pour les réponses agent ;
  - tests API, Angular et E2E.
- Aucun changement d'API publique.

## 1.7.5

- **Tuning**
  - nouvelle carte **Raw frame** : namespace, méthode et payload JSON libres ;
  - endpoint `POST /_admin_/tuning/devices/<uuid>/raw` ;
  - confirmation explicite pour `System.Factory`, `Config.Key` et `Config.Wifi` ;
  - cooldown, timeout, limite de payload et audit ;
  - les trames restent visibles dans la capture All MQTT topics.
- Tests API, Angular et Docker E2E.
- Aucun changement d'API publique.

## 1.7.4

- **MRS100**
  - `Appliance.RollerShutter.Config` est désormais déclaré
    `SET`/`SETACK`/`PUSH` : le firmware ne répond pas aux GET et publie sa
    configuration après calibration ;
  - les `Config PUSH` device sont persistés dans le cache broker
    `/v1/Device/rollerShutterConfig` ;
  - suppression du polling Config inutile.
- Profil `mrs100` **2026.11.5**.
- Tests unitaires et E2E sur les trames de calibration réelles.
- Aucun changement d'API publique.

## 1.7.3

- **Diagnostic capture**
  - carte globale « Diagnostic capture — all MQTT topics » sans sélection de
    device ;
  - capture des réponses device forwardées vers les topics `/app/...` ;
  - compteur de frames rafraîchi chaque seconde pendant la capture ;
  - affichage d'attente avant la première frame ;
  - Start/Draft/Download désactivés pendant une capture, Stop pendant une
    transition.
- **Capture**
  - export d'une session active arrêté automatiquement avec raison `export` ;
  - scope `device` ou `all` dans `session.json`.
- Tests Python, Angular et E2E.
- Aucun changement de profil, d'API publique ou d'intégration.

## 1.7.2

- **Capture**
  - export d'une session active : arrêt automatique avec raison `export` ;
  - `Download ZIP` désactivé pendant la capture et pendant Stop ;
  - Start/Draft désactivés pendant une capture ;
  - option **All MQTT topics** pour capturer les messages app, device et `_agent`
    vus par le broker agent ;
  - scope `device` ou `all` enregistré dans `session.json`.
- **Diagnostic**
  - logs `topic`, `namespace`, `method` et `messageId` pour `/_agent` et
    `Electricity` ;
  - logs des frames capturées et des frames ignorées.
- Tests Python, Angular et E2E.
- Aucun changement de profil, d'API ou d'intégration.

## 1.7.1

- **MSS310 — mesures corrigées**
  - les échelles sont maintenant appliquées dans `state.fields`, là où le
    runtime les utilise ;
  - tension brute `2218` → **221,8 V** (`0,1`) ;
  - courant brut `34` → **0,034 A** (`0,001`) ;
  - puissance brute `3177` → **3,177 W** (`0,001`) ;
  - profil `meross.mss310` version **2026.11.1**.
- **Énergie** : l'entité `consumption` est conservée ; la MSS310 est
  officiellement une prise avec mesure d'énergie, mais aucune trame de
  consommation réelle n'a encore été capturée.
- **Tests** : valeurs réelles de l'issue [#45](https://github.com/mazkagaz/meross-local-cloud/issues/45) rejouées (charge branchée et
  débranchée) ; **270 passed**, 1 skipped, 27 subtests ; lint profils 0 erreur.
- Aucun changement d'intégration, de paireur ou d'API.

## 1.7.0

- **Sécurité et robustesse MQTT**
  - rate limiting optionnel des connexions MQTT `custom` et `app`, désactivé
    par défaut ; les appareils `fmware:` sont toujours exemptés ;
  - login legacy réparé : l'upgrade utilise le secret MD5 effectif ;
  - redaction des tracebacks et de `stack_info` ;
  - cache du catalogue de profils signé par révision ;
  - activation optionnelle et expérimentale de l'intégrité MQTT stricte et
    du blocage des écritures appareil vers `/_agent`.
- **Capture**
  - header MQTT sanitisé dans `frames.jsonl` : `sign` et `messageId`
    supprimés, UUID redacté.
- **Admin et services**
  - auth de l'admin via l'en-tête `X-Admin-Auth` injecté par nginx ;
  - workers nginx en `www-data` ;
  - arrêt des services via `TERM`, sans confondre un redémarrage s6 avec un
    arrêt du conteneur ;
  - répertoires de logs et plugin Mosquitto accessibles après perte de
    privilèges ;
  - bornes YAML : 100 alias et 20 000 nœuds maximum.
- **Profils MSS**
  - suppression du `GET`/`GETACK` ToggleX qui redémarrait les MSS310 ;
  - commandes ON/OFF avec `togglex` objet ;
  - échelles MSS310 corrigées et entité énergie kWh ;
  - prise **MSS110** validée en firmware **2.2.4** (issue [#31](https://github.com/mazkagaz/meross-local-cloud/issues/31)) : SET
    `togglex` objet, PUSH tableau, aucun GET ni SETACK.
- **Web UI**
  - onglets Tuning/Logs lisibles sur thème sombre.
- Tests : **262 passed**, 1 skipped, 27 subtests ; lint des profils à 0
  erreur ; CI, Builder, Standalone, Supervisor et E2E Docker validés.

## 1.6.3

- Réponse aux notifications `Appliance.System.Clock` **PUSH** : si l’heure
  annoncée par l’appareil s’écarte de plus de 5 secondes de l’heure courante,
  le broker renvoie un `PUSH` Clock avec l’heure epoch.
- Les appareils démarrant sans NTP peuvent ainsi synchroniser leur horloge
  locale au lieu de rester sur un timestamp relatif au boot.
- Correctif générique, sans changement de profil ni d’API.
- Tests : **229 passed**, 1 skipped, 27 subtests.

## 1.6.2

- Profil MSL610 **2026.11.4** : luminosité avec `capacity: 4`, température de
  couleur avec `capacity: 6` et la luminosité courante. La couleur seule ne
  retombe plus à 1 %.
- Suppression de `GET`/`GETACK` pour Light et ToggleX : le scheduler ne poll
  plus le MSL610, ce qui supprime les timeouts observés après reload.
- Moteur de profils partagé **2.6.0** : jeton `$brightness`, provenance et
  chemins de synchronisation `meross_local_cloud/profiles` corrigés.
- Le profil exige l’intégration **4.0.7** (`requires_engine >=2.6`) ; les
  autres appareils restent compatibles avec les versions antérieures.
- Tests : **227 passed**, 34 subtests ; lint des profils à 0 erreur.

## 1.6.1

- Correctif de démarrage : la Web UI Angular 22 est de nouveau générée à la
  racine de `/var/www`, avec `assets/env.js` présent. L'image 1.6.0 plaçait
  les fichiers dans `/var/www/browser`, faisant échouer le cont-init et
  arrêtant le conteneur.
- Garde-fou CI ajouté sur la disposition de sortie du build Web UI.
- Nouveau job CI qui construit réellement l'image courante, vérifie son
  démarrage et la réutilise pour Standalone, E2E Docker et Supervisor.
- Aucun changement du profil MSL610 ni de l'API broker.

## 1.6.0

- Web UI migrée d'Angular 11 à **Angular 22.3** et Angular Material 22.
- Migration Material MDC, builder Angular `application`, suppression de
  `@angular/flex-layout` et remplacement de la librairie QR.
- Nettoyage de l'outillage dev legacy : Protractor, TSLint/codelyzer,
  Stylelint/HTMLHint, Hads et ngx-rocket retirés.
- `write:env` remplacé par un script local sans dépendance.
- Audit npm : **0 vulnérabilité**, y compris les dépendances de développement.
- 61 specs Karma validées sous Angular 22.
- Profil MSL610 et API broker inchangés.

## 1.5.2

- Profil bundled **`meross.msl610`** : luminosité, température de couleur et
  on/off via `Appliance.Control.ToggleX`.
- Température de couleur exposée par l'intégration **4.0.6** en mode
  `ColorMode.COLOR_TEMP` (2700–6500 K, échelle native 1–100).
- Tests golden frames MSL610 issus des captures de la télécommande :
  luminosité, chaud/froid/mix, mise en veille et `TriggerX`.
- Catalogue porté à **20 profils**.
- La minuterie `TriggerX` reste non exposée ; elle est enregistrée sans
  bloquer le profil.
- Aucun changement de schéma SQLite ; compatible broker 1.5.1.

## 1.5.1

- Datations unifiées en UTC : stockage naïf UTC dans SQLite, valeurs aware
  dans l'application, sérialisation tuning en ISO 8601 avec suffixe `Z`.
- Correction du calcul d'âge du cache Ability et des caches device de plus de
  24 h.
- Suppression des warnings broker : regex Meross, SQLAlchemy 1.4.54, CLI
  Supervisor `apps`, métadonnées Docker.
- Web UI validée sous Node 22 avec build Angular et 61 specs Karma.
- Tests : **221 passed, 1 skipped**, 33 subtests ; suite rejouée sous
  `Europe/Paris` et `America/New_York`.
- Aucun changement de schéma SQLite. Les anciennes valeurs de cache peuvent
  refléter l'ancien fuseau du processus et se rafraîchissent naturellement.
- Intégration **4.0.4+** inchangée ; pairer inchangé.

## 1.5.0

- Mode **autonome** pour Home Assistant Container (Docker sans Supervisor) :
  détection par absence de `SUPERVISOR_TOKEN` ou `MEROSS_STANDALONE=1` ;
  aucun appel `bashio::app.*` dans ce mode.
- Admin configurable (`ADMIN_BIND`, `ADMIN_PORT`, `ADMIN_ALLOW_CIDR`), boucle
  locale par défaut ; certificats avec SAN supplémentaires
  (`TLS_SAN_EXTRA`, `TLS_SAN_AUTO`) ; ports MQTT/HTTPS fixes 2001/2004.
- Bundle `deploy/` : `docker-compose.yml` (réseau hôte), `.env.example`,
  `install.sh` (volume, `.env`, attente du broker, valeurs d'intégration).
- Intégration **4.0.4+** : ports `2004`/`2001` préremplis dans le formulaire manuel.
- HEALTHCHECK sur `/ca.crt` ; tests des helpers autonomes.
- Parcours add-on inchangé.

## 1.4.8

- Profil MRS100 `2026.11.4` : nouvelle entité **Position** (`number` 0–100 %,
  curseur) juste avant les durées, et durées d’ouverture/fermeture en champ de
  saisie (`mode: box`, unité `s`, 10–120).
- Moteur de profils **2.5.1** : champ `mode: slider|box` sur les entités
  `number`, validé par le compilateur et le schéma. L’intégration 3.2.2 le
  mappe sur `NumberMode` ; les versions antérieures ignorent le champ.
- CI : pin de l’intégration 3.2.2 (`5ce5895`) et `UPSTREAM.md` régénéré.
- Tests : 198 passed, 1 skipped ; lint et parité moteur vérifiés.

## 1.4.7

- Correctif CI uniquement : le workflow de test épingle l’intégration **3.2.1**
  (`22e489b`) au lieu de 3.1.4, et `profile_engine/UPSTREAM.md` est régénéré
  avec ce commit et les hashes du moteur 2.5. La vérification de parité passe.
- Aucun changement fonctionnel par rapport à 1.4.6 ; image reconstruite pour
  publier un tag vert.

## 1.4.6

- Profil MRS100 `2026.11.3` : source auxiliaire `movement` sur le cover
  (`Appliance.RollerShutter.State`), champs réels `timestamp` et `stoppedBy`
  déclarés. L’icône du volet affiche les flèches haut/bas pendant le mouvement
  et un état ouvert/fermé/partiel à l’arrêt, sans entité supplémentaire.
- Moteur de profils **2.5** : le schéma et le compilateur acceptent `movement`
  sur une entité. Les anciens moteurs ignorent ce champ et continuent à lire la
  position.
- Recommandé avec l’intégration **3.2.0+** (3.2.1 conseillée) pour les icônes
  et l’installation manuelle des mises à jour de profil. Aucun changement
  d’API ; le catalogue livré change de version et déclenche donc le signal de
  mise à jour côté intégration.
- Tests : 198 passed, 1 skipped ; parité moteur et lint de profil vérifiés.

## 1.4.5

- Correctif capture : la session est autoritative sur disque
  (`current.json` + `session.json`) et partagée entre l’API et l’agent. Les
  trames de l’appareil capturé sont réellement enregistrées, y compris les
  PUSH d’une commande à l’interrupteur ; les autres appareils sont ignorés.
- Les limites de durée et de taille arrêtent la session côté enregistreur, et
  le statut affiché par l’API reflète les trames écrites par l’agent.
- Export **Download ZIP** (`GET /_admin_/tuning/capture/export`) :
  `session.json`, `frames.jsonl` et `draft.yaml` assainis, pour partager une
  capture.
- Tests : deux instances `CaptureManager` partageant le même répertoire,
  arrêt/redémarrage depuis le contrôleur et filtrage des autres appareils.

## 1.4.4

- Correctif Ability : la demande de l’agent repart avec `from: /_agent` (topic
  auquel l’agent est abonné) et le GETACK reçu sur ce topic est désormais
  traité et stocké (`Stored Appliance.System.Ability …`). La récupération
  automatique fonctionne donc réellement dès qu’un appareil est en ligne.
- Le traitement du GETACK sur le topic de publication est conservé via un
  helper partagé (stockage, canal volet, document vide ignoré).
- Tests : requête avec `from: /_agent`, stockage sur `/_agent`, document vide
  et origine inconnue ignorés.

## 1.4.3

- Ability : l’agent ne consomme plus le cooldown pour un appareil hors ligne,
  le réinitialise à la déconnexion et demande l’ability avec une origine app ;
  la récupération se fait donc dès la première publication après reconnexion.
- Tuning : rafraîchissement automatique des listes (polling 20 s) et rechargement
  de l’appareil sélectionné quand son profil apparaît ; le refresh manuel
  recharge aussi l’inventaire.
- Panneau principal : en mode avancé, colonne Profile avec la version appliquée
  et un badge Custom pour les surcharges.
- Matching partagé entre l’admin et le tuning ; aucun changement de profil.

## 1.4.2

- Tuning : bouton et endpoint **Refresh ability** qui demande le document de
  capacités à l’appareil avec une identité app (comme l’intégration) et le
  stocke ; les commandes apparaissent ensuite sans attendre l’agent.
- L’agent redemande l’ability quand le document stocké est vide ou corrompu,
  et n’enregistre plus un document vide.
- Aucun changement de profil ni d’API existante.

## 1.4.1

- L’agent demande `Appliance.System.Ability` quand le document manque ou date de
  plus de 24 h (cooldown 5 min) : le tuning associe désormais les profils qui
  déclarent des capacités requises (par exemple MRS100).
- Tuning : message inline quand aucun profil ne correspond ; révision et hashes
  tronqués avec tooltip et copie.
- Tuning : liste limitée aux profils détectés par défaut, avec recherche et
  option « Show all » persistée.
- Aucun changement de profil ni d’API.

## 1.4.0

- Moteur de profils partagé avec l’intégration : copie épinglée dans
  `profile_engine/`, provenance et contrôle de parité en CI.
- API de tuning sous `/_admin_` : inventaire, validation avec diff unifié,
  surcharges atomiques avec backup et verrou optimiste, export/import YAML/ZIP,
  restauration de backups et audit. Le catalogue livré reste en lecture seule.
- Aperçu : état d’un appareil (profil, entités, polling, cache volet),
  simulation de trames `GETACK`/`SETACK`/`PUSH` dans le moteur partagé et GET
  live en lecture seule limité aux namespaces du profil, avec cooldown,
  timeout et erreurs explicites. Capture start/stop/status/draft sous
  `/_admin_/tuning/capture`, brouillon renvoyé en YAML.
- Page de tuning dans l’UI broker (route `/tuning`, icône dans l’en-tête) :
  éditeur YAML CodeMirror 6 épinglé, validation continue avec diff,
  apply/rollback/backups, import/export, état d’instance, simulation, GET live,
  capture, commandes et audit.
- Commandes typées V2 : catalogue dérivé du profil (canaux, bornes, pas,
  `value_scale`), payload généré par substitution, confirmation à usage unique
  (60 s), une commande à la fois, cooldown, audit avec snapshots avant/après.
  Aucun payload brut, aucune écriture du YAML pour les actions d’instance.

## 1.3.1

- Profil MRS100 `2026.11.2` : `Appliance.RollerShutter.Adjust` n’est plus
  interrogé en GET (namespace SET-only) ; le statut vient du SETACK/PUSH de
  calibration.
- Associé à l’intégration 3.1.1, la position et le statut de calibration sont
  amorcés depuis le cache P3 et survivent aux reloads/redémarrages.
- Aucun changement d’API ; catalogue à 19 profils.

## 1.3.0

- Catalogue D2b complet (19 profils) : multiprises MSS425/MSP844, capteurs
  MS200/MS400/MS600, GS559, portes de garage MSG/RSG, purificateur MAP100,
  sprinkler MST100, compteurs EM/EM06, diffuseur MSXH0, HP110 et MTS9.
- Séparation MTS200/MTS300 et correction de l’échelle MTS300.
- Schéma profils : `channel: $channels`, `state.select` (liste ou objet),
  `on_values` et quirk `garage_door`.
- Les profils MSH300 et garage exigent le moteur d’intégration 2.4 :
  **l’intégration 3.1.0 est requise** avec ce broker.
- Aucun changement d’API ; routage ACK inchangé.

## 1.2.2

- D5.1 : les ACK de commande sont livrés uniquement sur le topic applicatif
  demandeur (`/app/<userId>-<appId>/subscribe`) ; l’option temporaire
  `legacy_user_topic_acks` et sa variable d’environnement sont supprimées.
- Les PUSH restent sur `/app/<userId>/subscribe`.

## 1.2.1

- Profils MRS100 et `mrs` corrigés d’après les trames réelles :
  `position`/`state`/`config`/`adjust` sont des listes ; les commandes
  Position, Config et Adjust utilisent un objet sous la clé du namespace.
- Volets : ouvrir/fermer/stop/position passent par
  `Appliance.RollerShutter.Position` (`100`, `0`, `-1`).
- Durées : lecture de `config[0].signalOpen/signalClose` et écriture
  `{"config":{"channel":…,"signalOpen":…}}`.
- Calibration : statut `adjust[0].status`, démarrage `value=1`, arrêt `value=2`.
- Aucun changement d’API ; l’intégration détecte la nouvelle révision du
  catalogue et se recharge.

## 1.2.0

- API de profils : `/v1/Device/profiles/rev`, `/profiles` et
  `/profiles/pubkey`, catalogue signé Ed25519, révision et source par profil.
- Surcharges `/data/device_profiles` (remplacement ou ajout), rechargement
  admin avec diff `added/removed/changed` et détection automatique à la
  lecture du catalogue.
- Capture de trames par appareil : sessions bornées, secrets retirés,
  identifiants pseudonymisés, brouillon de profil.
- Endpoint `/v1/Device/rollerShutterConfig` pour le cache volet côté
  intégration.
- Contrats API v1 et validation des réponses/fixtures.
- Le broker n’importe plus `meross_iot` (enums/exceptions locaux).

## 1.1.3

- Journaux DEBUG du routage : enregistrement `messageId → topic de réponse`,
  méthode/namespace des publications d'appareil et topics de livraison.
- Obfuscation automatique des journaux : UUID, MAC, IP, emails, identifiants
  d'application et secrets (`sign`, `key`, `token`, `password`, `Basic`)
  remplacés par des pseudonymes stables (clé aléatoire persistée dans
  `/data/log_redaction.key`).

## 1.1.2

- Correctif du routage des ACK : les appareils répondent avec
  `header.from = /appliance/<uuid>/publish`, pas avec le topic applicatif. Le
  broker mémorise désormais, par `messageId`, le topic de réponse de la requête
  d'origine (validé comme appartenant au propriétaire) et y délivre l'ACK.
  Le mode temporaire `legacy_user_topic_acks` s'applique à ce routage.

## 1.1.1

- Routage des réponses d'appareil : en plus de `/app/<userId>/subscribe`, une
  publication dont le `header.from` est un topic applicatif
  (`/app/<userId>-<appId>/subscribe`) est aussi délivrée sur ce topic, comme le
  fait le cloud Meross. Les clients standard (merossclient) reçoivent ainsi
  leurs ACK. Seul le topic du propriétaire de l'appareil est accepté.
- Nouvelle option temporaire `legacy_user_topic_acks` (défaut `true`) pour
  désactiver la copie des ACK sur le topic utilisateur pendant les tests. Elle
  sera supprimée avec le nettoyage D5.1.

## 1.1.0

- Catalogue de profils d'appareils (lecture seule) : profils livrés MRS100,
  mss310 et msl120, validation JSON Schema au démarrage, révision SHA-256
  stable. Un profil invalide est exclu sans bloquer l'add-on.
- Nouvelles routes signées `POST /v1/Device/profiles/rev` et
  `POST /v1/Device/profiles`.
- Dépendances épinglées `PyYAML==6.0.2` et `jsonschema==4.23.0`.
- Documentation et messages alignés sur la version stable 1.0.0 ; version
  locale du panneau web alignée (le CI la reprend de `config.yaml`).

## 1.0.0

Première version stable du fork. Les évolutions depuis le fork, les
changements cassants et la procédure de mise à jour sont récapitulés dans
[RELEASE_NOTES.md](../RELEASE_NOTES.md).

- HTTPS 2004 obligatoire pour les clients LAN ; le port 2003 reste réservé à
  l'ingress du Supervisor.
- CA locale valide et épinglée par l'intégration ; options de contournement
  supprimées.
- Surface d'options réduite à `advertise`, `debug_mode`, `device_timezone`,
  `mqtt_integrity_mode` et `reinit_db`.
- Compatible avec Meross Local Cloud 2.3.2 et Meross Local Pairer 2.0.8.

## 0.0.1-alpha106

- Nettoyage de la surface publique avant la version stable :
  - suppression de `enable_https` (HTTPS 2004 toujours actif, seul port LAN
    annoncé en mDNS) ;
  - suppression de `auto_regenerate_legacy_ca` (une CA legacy ou invalide est
    toujours régénérée) ;
  - suppression de l'option interne morte `expose_admin_api` ;
  - `debug_mode` ne fait plus que passer les journaux en `DEBUG` : debugpy, le
    mode debug Flask et la dépendance `debugpy` sont retirés ;
  - le mode d'intégrité MQTT `off` (non exposé dans le schéma) est retiré.
- Traductions complétées pour `mqtt_integrity_mode` et texte mDNS corrigé.
- Documentation entièrement revue (README, DOCS, TESTING, BUILDING, MRS100,
  MODIFICATIONS) et notes de version consolidées dans `RELEASE_NOTES.md`.
- En-têtes de modification Apache 2.0 ajoutés aux fichiers issus de l'upstream.

## 0.0.1-alpha105

- Panneau web, page Journaux : les champs de recherche et de niveau passent à
  gauche, juste après les boutons ; le compteur reste à droite. La barre
  d'outils passe à la ligne au lieu de déborder sur les petits écrans.

## 0.0.1-alpha104

- Panneau web : un clic sur une diode ouvre une page **Journaux** pleine page
  à quatre onglets, positionnée sur le service cliqué, avec flèche Retour.
  Recherche avec surlignage, filtre par niveau, copie des lignes visibles,
  téléchargement du journal complet, pause/suivi et retour à la ligne.
- Seul l'onglet affiché interroge l'API : changer d'onglet ou quitter la page
  arrête le flux précédent.

## 0.0.1-alpha103

- Déconnexion d'un appareil oublié : l'événement
  `$SYS/client-disconnections` est ignoré proprement quand l'appareil n'existe
  plus en base. L'agent ne lève plus `Device … was not present into the database` après un oubli.

## 0.0.1-alpha102

- Correctif : la purge des unbinds en attente relisait `device_uuid` sur la
  ligne qu'elle venait de supprimer. SQLAlchemy levait alors
  `ObjectDeletedError` et l'agent journalisait `Periodic device refresh failed` après chaque oubli. Les valeurs sont lues avant la suppression et
  la purge est sérialisée par le verrou de l'agent. L'Unbind était déjà publié
  correctement ; seule la journalisation échouait.

## 0.0.1-alpha101

- Oubli d'un appareil (`/v1/Device/delete` et suppression depuis le panneau
  web) : le broker met l'événement en file et l'agent publie un
  `Appliance.Control.Unbind` sur `/app/<userId>/subscribe`, signé avec la clé
  du propriétaire. L'intégration Home Assistant supprime alors l'appareil et
  ses entités au lieu de laisser des entités fantômes.
- La publication est tentée à la (re)connexion de l'agent et à chaque cycle
  de rafraîchissement (60 s) ; une entrée sans propriétaire est simplement
  abandonnée. Le délai maximal entre la suppression et la disparition des
  entités Home Assistant est donc de 60 secondes (ou immédiat à la reconnexion
  de l'agent).

## 0.0.1-alpha100

- Le port **2003** (HTTP) n'est plus exposé sur le LAN : il est réservé à
  l'ingress du Supervisor (défense en profondeur par ACL nginx) et son mapping
  hôte est supprimé. Les clients LAN doivent utiliser **HTTPS 2004**.
- mDNS : `http_port` n'est plus publié ; le SRV `_meross-api._tcp` pointe sur
  le port HTTPS.
- Documentation mise à jour (ingress, HTTPS obligatoire côté LAN).

## 0.0.1-alpha99

- TLS : la CA locale est désormais valide (`basicConstraints=critical,CA:TRUE`,
  `keyUsage=keyCertSign,cRLSign`) et peut être vérifiée par les clients. Les
  anciennes CA invalides sont détectées et régénérées automatiquement, avec
  sauvegarde dans `/data/mqtt/certs.bak-*` (option `auto_regenerate_legacy_ca`).
- Le certificat serveur inclut les adresses IPv4 LAN dans ses SAN et n'est
  re-signé que lorsque ces adresses changent. La vérification du nom d'hôte
  devient possible.
- La passphrase de la CA est aléatoire et stockée dans
  `/data/mqtt/certs/ca.pass` (600) ; plus de passphrase codée en dur.
- Migration : un reset du certificat épinglé (pairer, import manuel) est
  nécessaire une fois.

## 0.0.1-alpha98

- Démarrage : l'agent ne sonde plus le port 2001 en TCP brut
  (`bashio::net.wait_for`). Cette sonde fermait la connexion avant la poignée
  de main TLS, ce qui faisait journaliser à Mosquitto
  `unexpected eof while reading` à chaque démarrage. L'agent retente désormais
  sa vraie connexion TLS (1 s d'intervalle, 60 s max) jusqu'à ce que Mosquitto
  soit prêt.

## 0.0.1-alpha97

- ACL MQTT : un appareil peut publier les réponses de commande sur les topics
  de l'application propriétaire (`/app/<userId>/subscribe` et
  `/app/<userId>-<appId>/subscribe`). Sans cette autorisation, les ACK étaient
  rejetés en 403 et l'intégration Home Assistant expirait sur
  `Appliance.System.Ability`. L'écriture reste limitée aux topics de
  l'utilisateur qui possède l'appareil.

## 0.0.1-alpha96

- nginx transmet `X-Forwarded-Proto` et Flask utilise `ProxyFix` : l'API
  annonce désormais `https://…:2004` derrière le listener TLS, au lieu de
  `http://…:2004`. Corrige la connexion de l'intégration Home Assistant, qui
  appelait `/v1/log/user` en clair sur le port chiffré (400 renvoyé par nginx).

## 0.0.1-alpha95

- nginx attend que l'API écoute sur `127.0.0.1:2002` (60 s max) avant de
  démarrer, évitant les 502 transitoires et les fausses erreurs au démarrage.
  s6 n'utilise pas systemd : l'ordre est assuré par une attente de disponibilité.

## 0.0.1-alpha94

- Empêche la mise en cache de l'interface (`Cache-Control: no-store`) : les
  mises à jour de l'UI (diodes, logs) sont visibles sans vidage manuel du cache.
- L'état des diodes analyse 500 lignes de logs par service au lieu de 200,
  afin de conserver plus longtemps une erreur transitoire.

## 0.0.1-alpha93

- Les diodes d'état des services reflètent désormais les logs : **grise** si
  les logs sont vides, **verte** si le service tourne sans incident,
  **orange** si des warnings sont présents, **rouge** si une erreur est
  présente. `/_admin_/services` expose `logStatus` (analyse des 200 dernières
  lignes).

## 0.0.1-alpha92

- Corrige l'appel à `supervisor_network.py` (`Permission denied`) : le script
  est exécuté via `python3` et dispose du bit exécutable. Le TXT mDNS `host`
  est de nouveau renseigné, rétablissant la découverte automatique.

## 0.0.1-alpha91

- L'API tourne sous **Waitress** au lieu du serveur de développement Flask :
  plus d'avertissement « development server », et plus de logs de requête par
  défaut.
- Ajout de `hassio_api` : l'add-on peut interroger les interfaces réseau du
  Supervisor et publier l'adresse LAN dans les TXT mDNS. La découverte
  automatique du broker fonctionne à nouveau.
- Si aucune adresse LAN n'est trouvée, le motif est journalisé.

## 0.0.1-alpha90

- Autorise l'agent interne à lire les topics concrets
  `/appliance/<uuid>/publish|subscribe` et `/_nat_/<id>` utilisés par les
  contrôles de livraison MQTT, en plus des wildcards d'abonnement. Corrige les
  403 `username=_agent ... acc=1` et rétablit la réception des messages appareil.
- Le login `_agent` attendu par le backend HTTP n'est plus journalisé en erreur.

## 0.0.1-alpha89

- Corrige `auth_opt_log_level` : la valeur reconnue par go-auth est `warn`
  (et non `warning`). Les codes 403 ne sont plus répétés au niveau `info` ;
  les refus ACL restent journalisés une fois par l'API avec le topic et `acc`.

## 0.0.1-alpha88

- Remplace `bashio::addon.port` par `bashio::app.port` dans les services API et
  MQTT (supprime l'avertissement de dépréciation).
- Déclare `auth_opt_hasher pbkdf2`, supprimant l'avertissement go-auth
  « unknown or empty hasher ».
- Autorise les appareils à publier leurs messages `/_agent` et vérifie la
  signature de ces messages comme les publications d'appareil.

## 0.0.1-alpha87

- Corrige les refus ACL MQTT lors des désabonnements (`acc=8`) : ils suivent
  désormais la politique de lecture. Chaque type de refus est journalisé une
  fois avec utilisateur, clientid, topic et acc, au lieu de saturer les logs.
- Réduit le bruit : les requêtes `/_devs_/acl` ne sont plus journalisées par
  Werkzeug et go-auth passe au niveau `warning`.
- Panneau web : fenêtre de logs revue avec copie par ligne, copie complète,
  pause, retour à la ligne, téléchargement et défilement intelligent.

## 0.0.1-alpha86

- `devList` renvoie `bindTime` sous forme d'entier (0 si inconnu), supprimant
  les avertissements `Provided bind_time is not int neither datetime` de
  `meross_iot` dans l'intégration Home Assistant.

## 0.0.1-alpha85

- Corrige la connexion des clients qui envoient l'horodatage de signature en
  nombre JSON (pairer Android et `meross_iot`) : le contrôle de type ajouté en
  alpha82 rejetait ces requêtes avec « Key verification failed ». Les deux
  formats, nombre et chaîne, sont désormais acceptés.

## 0.0.1-alpha84

- Corrige l'accès au panneau et à la configuration du compte local : le backend
  n'exige plus les en-têtes d'identité ingress sur `/_admin_`, qui bloquaient
  les requêtes du panneau. nginx conserve la restriction au Supervisor.

## 0.0.1-alpha83

- Corrige l'ACL MQTT de l'intégration Home Assistant : le topic de réponse
  `/app/<userId>-<appId>/subscribe` est désormais autorisé en lecture pour le
  compte concerné. Sans cela, les accusés de réception des commandes envoyées
  via l'intégration n'étaient plus reçus.

## 0.0.1-alpha82

Sécurité de l'API, des sessions et du broker MQTT.

- Journaux expurgés et niveau INFO par défaut : plus de tokens, corps de
  requêtes, mots de passe ou hashes d'appareils. Les logs détaillés restent
  disponibles en `debug_mode`.
- Débogage strictement local : debugpy écoute uniquement sur `127.0.0.1` et le
  port 10001 n'est plus publié.
- API d'administration limitée à l'ingress Home Assistant, avec vérification
  des en-têtes d'identité HA. Exposition publique possible uniquement avec
  `debug_mode` et `expose_admin_api`.
- CORS désactivé par défaut ; réponses d'erreur génériques côté client.
- Sessions : tokens stockés uniquement hachés (SHA-256), expiration absolue de
  30 jours et inactivité de 7 jours, sans refresh token. Toutes les sessions
  existantes sont invalidées : le pairer et l'intégration doivent se
  reconnecter. Les erreurs de jeton conservent le format Meross
  (`CODE_TOKEN_ERROR`) avec un motif précis (`token_invalid`, `token_expired`,
  `token_idle_expired`) pour rester compatibles avec `meross_iot`.
- Protection contre le brute force : limitation des échecs de connexion par IP
  et par compte, avec `Retry-After`.
- Mots de passe de compte hachés avec **Argon2id** ; les anciens hashes sont
  vérifiés une dernière fois puis migrés automatiquement à la connexion.
- MQTT : chaque appareil est limité à ses propres topics et chaque compte
  applicatif à ses appareils. Vérification de signature, fraîcheur et
  anti-rejeu des publications, avec la nouvelle option
  `mqtt_integrity_mode` : `observe` par défaut (journalisation), `enforce`
  pour rejeter les messages invalides.

## 0.0.1-alpha81

- Present the broker as compatible with Meross devices in general instead of
  focusing on the MRS100, and invite users to report test results and request
  specific integrations.
- Describe Bluetooth LE pairing instead of firmware 7/8 in the setup guidance.
- Drop the obsolete "LAN-only broker" integration mode from the setup and
  documentation: the integration only supports the local broker.
- Restore the brown coffee icon on the About page.

## 0.0.1-alpha80

- Fix switching between Setup and Pair devices: the section now follows route
  data instead of being fixed when the page first opens.
- Follow the Home Assistant theme inside ingress by importing the parent
  theme variables (header, cards, text, dark mode). Standalone installs keep
  the HA default colours as fallbacks.
- Devices no longer stay UNKNOWN after a broker restart. Online statuses are
  reset during container init, before mosquitto accepts connections, so the
  ONLINE status set by device authentication is no longer overwritten by the
  broker agent.
- Add-on documentation and option descriptions now cover the HTTPS API on
  port 2004 (enabled by default), HTTP on 2003, and the `enable_https` option.

## 0.0.1-alpha79

- Re-publish the alpha78 Web UI with the final theme polish: Home Assistant
  header and card variables, default HA colours as fallbacks, readable active
  toolbar icons and redirects for the old URLs. Earlier alpha78 images were
  built before these last commits.

## 0.0.1-alpha78

- Replace the three-dot menu with three toolbar icons: Setup, Pair devices and
  About.
- Merge the Home Assistant instructions into the Setup page and move the
  device pairing procedure to the Pair devices page, with a link to the
  official pairer user guide.
- Follow the Home Assistant theme variables (surfaces, text, primary/accent,
  warning and error colours) with standalone fallbacks.
- Colour warning and error lines in the service log dialog and add a Copy
  button.

## 0.0.1-alpha77

- Paired devices page: show the repository banner, add meaningful device
  icons (roller shutters vs. plugs), rename "Assign name" to "Rename", and
  hide the subdevice table when no subdevice is paired.
- Replace the standalone service status page with four compact status tiles
  on the devices page. Each tile shows a green/red LED and opens a closable
  live log window for that service when clicked.
- The guided setup only appears on a broker without a local account. After
  that, the menu exposes four separate setup blocks: broker access, pairer
  app, device pairing and Home Assistant.
- Add a standard/advanced toggle to the devices table. Standard mode hides the
  UUID, MAC address and user id; the choice is remembered.
- Expand the About page with the banner, principles, attributions, source
  links and an optional coffee link.

## 0.0.1-alpha76

- Replace the deprecated `bashio::addon.ingress_entry`, `ingress_port` and
  `ip_address` calls with `bashio::app.*`, removing the repeated deprecation
  warnings from the add-on log.

## 0.0.1-alpha75

- The API mDNS service now carries TXT records with the usable LAN data:
  `host` (comma-separated Home Assistant IPv4 addresses from the Supervisor),
  `http_port` and `https_port` (host-mapped ports, or 0 when HTTPS is
  disabled). The pairing app can prefill a reachable endpoint instead of
  relying on the add-on's Docker hostname.

## 0.0.1-alpha74

- Device names are now unique (case-insensitive). Both the authenticated
  `POST /v1/Device/name` endpoint and the Web UI rename action refuse a name
  already used by another device; renaming a device to its own name is allowed.
- The Web UI rename validates the name (non-empty, at most 128 characters).
- Devices without an online status no longer make the admin/Web UI device
  serialization fail.

## 0.0.1-alpha73

- Add the authenticated `POST /v1/Device/name` endpoint so the pairing app can
  set the device display name during pairing. The name is validated (non-empty,
  at most 128 characters) and stored in the broker device list.

## 0.0.1-alpha72

- The Web UI device and subdevice tables now refresh automatically every
  10 seconds, so a device forgotten (or added) from the pairing app disappears
  without a page reload.

## 0.0.1-alpha71

- Add an HTTPS listener on port **2004**, sharing the CA and server
  certificate already used by the MQTT/TLS listener on port 2001. Port 2003
  stays available in plain HTTP for Home Assistant ingress and existing
  clients.
- The listener is controlled by the new `enable_https` add-on option
  (default `true`). Turning it off removes only the HTTPS server block;
  MQTT/TLS on 2001 and HTTP on 2003 are unchanged.
- Serve the local CA at `/ca.crt` on both listeners so clients can import or
  pin it. Compare the fingerprint out of band before trusting it.
- New certificates carry `homeassistant.local`, `localhost` and `127.0.0.1`
  in their subject alternative names. Existing certificates are kept; delete
  `/data/mqtt/certs` (or the add-on data) to regenerate them.

## 0.0.1-alpha70

- Forgotten devices are now revoked, not just deleted: the broker refuses their
  MQTT login with the credentials they still hold, so a forgotten device cannot
  reconnect by itself.
- Add the authenticated `POST /v1/Device/claim` endpoint. After a successful
  re-pairing, the pairing app calls it to lift the revocation; the device keeps
  the same UUID, so Home Assistant entity identities and automations survive a
  forget/re-pair cycle.

## 0.0.1-alpha69

- Add the authenticated `POST /v1/Device/delete` endpoint, so the Android
  pairing app can forget a device owned by the logged-in local account.

## 0.0.1-alpha68

- Keep devices marked online in the HTTP device list when they are connected
  to the local broker. The firmware-reported `system.online.status` can be 0
  when a device is not bound to the Meross cloud, which previously made Home
  Assistant entities unavailable even though MQTT was connected.

## 0.0.1-alpha67

- Add the standard back arrow in the header of Setup, Service status and About
  so these pages return to the paired-devices page.

## 0.0.1-alpha66

- Service logs are decoded with replacement instead of failing with a 500
  when a log contains non-UTF-8 bytes (e.g. nginx binary data).

## 0.0.1-alpha65

- Add **Forget device** to the device menu: removes the device, its channels,
  subdevices and roller-shutter state from the broker database.
- Regenerate the add-on icon from the transparent logo artwork.

## 0.0.1-alpha64

- Fix remaining product-name inconsistencies: the Home Assistant sidebar panel,
  service descriptions and event messages now say **Meross Local Broker**.

## 0.0.1-alpha63

- Refer to the Home Assistant integration as **Meross Local Cloud** in the
  wizard and the installation guide, and document the local-login flow.

## 0.0.1-alpha62

- Rename the add-on to **Meross Local Broker** and add the new banner and icon.
- Remove MRS100 from user-facing titles.

## 0.0.1-alpha61

- Clarify add-on options with names and descriptions in the configuration tab.
- Simplify the Web UI: the device and subdevice tiles are the only front page;
  Setup, Service status and About move to a `...` menu in the top-right.
- Remove the language selector while only English is available.

## 0.0.1-alpha60

- Refer to the Android pairing app as **Meross Local Pairer** in the Web UI
  and documentation.

## 0.0.1-alpha59

- The About page now shows the add-on version declared in `config.yaml`.
  The build workflow copies that version into the Web UI package before
  building, so the displayed value can no longer drift (#10).

## 0.0.1-alpha58

- Fix the upgrade path for accounts created with alpha56 or earlier: their
  password was double-hashed by the admin panel. The first successful login
  now repairs the stored hash transparently, so no account is locked out.

## 0.0.1-alpha57

- Local-only account configuration: remove the Meross Link toggle and the
  cloud federation path. The add-on never contacts or stores Meross cloud
  credentials.
- Clarify the account form: "Login (email or username)", local account only.
- Point the setup wizard to Local Pairer (GitHub Releases) and to the
  `mazkagaz/meross-local-cloud` HACS integration instead of the legacy Play Store app.

## 0.0.1-alpha56

- Fix add-on startup: `get_option` no longer aborts under `set -e` when an
  option is `false` or missing. This repairs `40-api.sh` and `60-nginx.sh`
  exits during container init.

## 0.0.1-alpha55

- Migrate CI to the maintained `home-assistant/builder` composable actions (2026.09.0).
- Build only amd64 and aarch64; the 32-bit architectures are no longer supported by the builder.
- Keep the Web UI build before the Docker image build.

## 0.0.1-alpha54

- Premier commit du fork MRS100.
- Découverte du canal volet roulant (digest `System.All`, ability
  `RollerShutter.State`, ou type MRS100).
- Persistance de `Appliance.RollerShutter.Config` et réapplication après
  reconnexion/`System.All`, comme le cloud Meross.
- Cache de `RollerShutter.Position/State`, `RollerShutter.Adjust` et
  `Appliance.System.Ability`.
- `devList` expose l'ability et les métadonnées `rollerShutter`.
- Corrections Python 3 (import `hashlib`, suppression d'`asyncore`).

## 0.0.1-alpha53

- Fix the alpha52 startup crash by upgrading Flask to 3.1.3, Werkzeug to 3.1.8, and Flask-CORS to 6.0.5.
- Preserve signed form requests and explicit MQTT authentication denials with Flask 3's stricter JSON handling.
- Check Flask imports and request handling during image builds to catch dependency incompatibilities before release.

## 0.0.1-alpha52

- Push the timezone and DST rules (`Appliance.System.Time`) to devices whose reported timezone is empty or
  different from the configured one, as the Meross cloud does on every connection. Without it, power-metering
  plugs (e.g. mss310, mss210p) keep reporting 0 V / 0 A / 0 W and an empty consumption history ([#42](https://github.com/albertogeniola/ha-meross-local-broker/issues/42)).
  New optional `device_timezone` setting, defaulting to the Home Assistant timezone.
- The agent now polls `Appliance.System.All` every 60 seconds from devices whose info is stale. Devices
  reconnecting after a broker restart publish nothing on their own, so without this poll their online status
  (and the timezone check above) never refreshed.
- Fix CICD bulding pipeline

## 0.0.1-alpha46

- Dropped support for armhf platform
- Improved s6 restart procedure
- Updated dependency with meross_iot low level library
- Add new endpoint to support latest version of MerossIot library version

## 0.0.1-alpha45

- Fix meross link parameter being ingored at configuration phase
