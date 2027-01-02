# Meross Local Broker — Roadmap

**Last verified:** 2027-01-02
**Current version:** 2.5.0

## Artefacts 2.2.2

Les images broker `2.2.2` publiées avant l’ajout de cosign ne sont pas
signées. Le prochain build broker publié depuis `main` sera signé et vérifié.
Aucun re-tag ni rebuild de `2.2.2` n’est prévu.

## Déjà livré

Cette section est une synthèse. L’historique exhaustif reste dans le changelog et les releases GitHub.

- architecture locale broker + API + intégration ;
- sécurité MQTT/TLS, CA locale, tokens hachés, Argon2id et intégrité MQTT ;
- catalogue de profils YAML, surcharges, révision et signature Ed25519 ;
- Web UI d’administration, capture MQTT unifiée et page de tuning ;
- prise en charge MRS100, MSS110, MSL610 et MSXH0 ; MSS310 et MSS620 en cours ;
- rétroéclairage et cible MRS100 ;
- logs admin avec identifiants bruts et secrets masqués ;
- téléchargement redacted ;
- séquence de session MQTT `Bind` / `Clock` / `ConsumptionConfig` ;
- règles de fuseau horaire actives (dernière transition passée + horizon 10 ans) et resynchronisation des appareils dont la liste est invalide ;
- MSS305 validé matériellement (firmware 8.3.15) ;
- secret du Local Agent persistant, réparation automatique et rotation depuis le WebUI ;
- services applicatifs non-root (API, Local Agent, nginx, Mosquitto), s6 restant superviseur root ;
- téléchargement des logs courants complets depuis le WebUI ;
- durcissement des accès au broker et releases jusqu’à **2.1.0** ;
- socle M1 : moteur 3.0, schéma 4, capabilities et manifeste, sans activation production ;
- pilote M2 : moteur 3.1, profils MSS110/MSS305/MSS310 en schéma 4, énergie et repli schéma 3 ; releases **5.1.0 / 2.1.0** ;
- correctif de sérialisation TLS du Local Agent, validé sans drop `_agent` sur 54 minutes ;
- Web UI sous Angular 22.3 et Node 24.

Voir [le changelog](../meross_local_broker/CHANGELOG.md) et les [releases](https://github.com/mazkagaz/meross-local-broker/releases).

Status values: `done`, `in-progress`, `planned`, `blocked`, `deferred`.

| Phase                                | Status      | Scope                                                      | Validation / notes                                                                                                                                                                                                                                                                                |
| ------------------------------------ | ----------- | ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 — Security baseline                | done        | Logs, CORS, admin auth, ingress-only administration        | Covered by broker tests and CI                                                                                                                                                                                                                                                                    |
| 2 — Tokens and MQTT integrity        | done        | Hashed sessions, Argon2id, signature/freshness/anti-replay | Covered by broker tests and CI                                                                                                                                                                                                                                                                    |
| 3 — Ingress and HTTPS                | done        | HTTP 2003 ingress-only, HTTPS 2004 for LAN, CA trust       | Integration and pairer trust the CA                                                                                                                                                                                                                                                               |
| 4A — paho-mqtt 2.x                   | done        | Broker, bridge, tuning and E2E simulator migration         | [PR #106](https://github.com/mazkagaz/meross-local-broker/pull/106), CI run 46825223574                                                                                                                                                                                                           |
| 4B — SQLAlchemy 2.x                  | done        | Database/session layer and existing SQLite data            | [PR #108](https://github.com/mazkagaz/meross-local-broker/pull/108), CI run 46886580405                                                                                                                                                                                                           |
| 4C — Mosquitto 2.1.2 + go-auth 3.0.0 | done        | MQTT broker build, auth plugin, TLS/ACL                    | Mosquitto 2.1.2, go-auth 3.0.0, Go 1.24.3, cJSON, builtin websockets and current plugin options; [#112](https://github.com/mazkagaz/meross-local-broker/pull/112), Docker E2E and Supervisor CI                                                                                                   |
| 5 — Debian trixie / Python 3.13      | done        | Multi-stage container, non-root runtime, pinned digests    | Trixie/Python 3.13.5, multi-stage image, digest/commit pins, non-root API/Agent/nginx/Mosquitto, s6 supervisor root; Docker E2E, Supervisor, standalone and rotation validated                                                                                                                    |
| 6 — Web UI toolchain                 | done        | Angular 22.3 and Node 24 adopted                           | [PR #104](https://github.com/mazkagaz/meross-local-broker/pull/104), CI run 46738478764                                                                                                                                                                                                           |
| MSS305 support                       | done        | Profile/entities, content, polling and energy              | Validated on real hardware 2026-12-04, firmware 8.3.15, broker 1.9.2; active timeRule fix; [issue #52](https://github.com/mazkagaz/meross-local-cloud/issues/52) closed                                                                                                                           |
| MSS310 measurements                  | in-progress | Validate electricity polling, consumption and hardware     | Profil aligné sur la variante MSS305 (`requires_engine >=2.6`, consommation conservée) ; ON/OFF, bouton physique et mesures V/I/P validés par le testeur ; énergie et calibration suivies dans [#199](https://github.com/mazkagaz/meross-local-cloud/issues/199) ; capture à vide encore attendue |
| MSS generic capabilities             | in-progress | Separate `mss.optional` profile with gated entities        | [Revue PROF-2](design/PROFILE-GENERIC-V4-REVIEW.md) : `mss.optional` livré en 1.10.5 avec `requires_engine` et priorité ; `mss`, `mss305` et `mss310` inchangés ; fusion dans `mss` abandonnée au profit de S4-2/S4-3 (capabilities partagées)                                                    |
| MSS620 support                       | in-progress | Generic switch, optional electricity, hardware validation  | Types `mss*` non couverts servis par le profil générique `meross.mss.v4s` sur moteur >= 3.4.0 (énergie optionnelle selon l'ability Electricity) ; échelles Meross par défaut ; validation matérielle toujours en attente ; sollicitation testeur envoyée le 2026-12-09                            |
| MSS electricity calibration          | planned     | Default scales, editable calibration and HLW8032 analysis  | [Calibration](design/MSS-ELECTRICITY-CALIBRATION.md) ; `voltageRatio`/`electricityRatio` identifiés comme centièmes fixes ; calibration locale et validation par référence à définir                                                                                                              |
| MSXH0 support                        | done        | Spray switch/mode and light commands on real hardware      | Validation testeur confirmée le 2026-12-17 avec broker 2.3.1 et intégration 5.3.2 : profil 2026.12.2, capacity 5 + fallback, plus de `turn_on` nu ni `ERROR 5000`, aucune entité réservoir ; [#192](https://github.com/mazkagaz/meross-local-broker/issues/192)                                   |
| Test suite review                    | done        | Complete audit of unit, functional, E2E and CI gates       | [Report](testing/TEST-REVIEW.md)                                                                                                                                                                                                                                                                  |
| Profile telemetry                    | done        | Mandatory content, polling policy, clock sync, energy      | [Architecture and decisions](design/PROFILE-TELEMETRY.md); PT-1…PT-9 done ; la validation matérielle MSS310 reste suivie séparément                                                                                                                                                               |
| Session token lifecycle | done | Raise HTTP session token absolute TTL to 6 months; expose token expiry; pre-expiry alert (2 months) + renewal; session revocation (admin API + Web UI « Revoke all sessions » button) | [issue #319](https://github.com/mazkagaz/meross-local-broker/issues/319) ; [PR #321](https://github.com/mazkagaz/meross-local-broker/pull/321) ; [PR #322](https://github.com/mazkagaz/meross-local-broker/pull/322) |

## MSS capabilities — livraisons compatibles

Objectif : livrer le profil générique à entités optionnelles sans casser les
profils existants ni les intégrations plus anciennes. Le plan de test détaillé
est dans [MSS-CAPABILITIES-REGRESSION](testing/MSS-CAPABILITIES-REGRESSION.md).

| ID    | Priorité | Statut      | Release     | Contenu                                                                                                                 |
| ----- | -------- | ----------- | ----------- | ----------------------------------------------------------------------------------------------------------------------- |
| MSP-1 | P0       | done        | intégration | support `requires` sur entités/namespaces, filtrage du polling et priorité de matching ; aucun profil modifié           |
| MSP-2 | P0       | done        | broker      | synchronisation du moteur et ajout de `requires` au schéma ; aucun profil modifié                                       |
| MSP-3 | P0       | done        | broker      | ajout de `mss.optional` avec `requires_engine` ; `mss`, `mss305` et `mss310` inchangés                                  |
| MSP-4 | P1       | in-progress | validation  | capture MSS620, abilities, ON/OFF et payload `Electricity` ; décision sur un profil exact                               |
| MSP-5 | P2       | deferred    | nettoyage   | **Abandonné** : la fusion des entités optionnelles dans `mss` est remplacée par les capabilities partagées de S4-2/S4-3 |

### Portes de compatibilité

- une ancienne intégration doit ignorer `mss.optional` via `requires_engine` ;
- `mss` doit rester le repli pour les anciennes intégrations ;
- `mss305`/`mss310` doivent rester strictement prioritaires ;
- aucune entité ni polling `Electricity` sans ability ;
- aucun profil existant ne doit changer avant MSP-3 ;
- aucune fusion dans `mss` : la cible est désormais S4-2/S4-3, via les
  capabilities partagées.

### Tests de non-régression

- compilation de tous les profils existants et comparaison des entités,
  namespaces et polling ;
- matrice ancien/nouveau broker × ancienne/nouvelle intégration ;
- `mss.optional` ignoré par l’ancien moteur ;
- absence d’entités et de polling sans `Electricity` ;
- profils exacts MSS305/MSS310/MSS110/MSXH0 inchangés ;
- parité broker/cloud et tests fonctionnels MSS620.

## Behavior modules — profil noyau et modules typés (legacy v1)

> **Section legacy v1.** L’orientation « profil noyau + modules typés » est
> remplacée par le schéma 4 : capabilities partagées, entités possédées par
> les modules, identité possédée par le profil. Les lignes BM-0 à BM-5 sont
> historiques ; BM-6 est absorbé par S4-3/S4-4. Voir
> [ADR 003](architecture/ADR-003-capability-modules.md),
> [ADR 004](architecture/ADR-004-schema4-compatibility.md) et
> [PROFILE-SCHEMA-4](specs/PROFILE-SCHEMA-4.md).

Objectif initial : rapprocher le comportement du broker de meross_lan sans
perdre le catalogue signé, les identités stables ni la séparation
broker/intégration.

Décisions et contrats :

- [Conception avant/après](design/PROFILE-BEHAVIOR-MODULES.md)
- [Contrat de module](specs/MODULE-BEHAVIOR-CONTRACT.md)
- [ADR 002](architecture/ADR-002-behavior-modules.md)
- [Plan de test](testing/BEHAVIOR-MODULES.md)

Principes validés :

- un seul moteur, plusieurs générations de profils ;
- notification si un profil N-1 est utilisé ;
- le profil liste les modules et les conditions `requires` ; `behavior` est
  legacy et remplacé par `modules` en schéma 4 ;
- le profil possède ses namespaces et son polling ; le module possède ceux
  qu’il ajoute ;
- une entité de profil ne peut pas être remplacée par un module ;
- aucun appareil validé ne perd son identité ou ses entités ;
- manifeste signé des modules ;
- manifeste compilé et rapport runtime séparé ;
- hub hybride avec découverte contrôlée ;
- Matter/BLE hors périmètre.

| ID   | Priority | Status   | Scope                                      | Validation / notes                                                                                                                                                              |
| ---- | -------- | -------- | ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| BM-0 | P0       | done     | Conception, ADR, contrat et plan de test   | Documents fusionnés ; aucun code, aucun profil modifié                                                                                                                          |
| BM-1 | P0       | done     | Module factice et conformité du contrat    | Contrat, runtimes, manifeste et notification N-1 fusionnés ; PR cloud #112 et broker #207 ; aucun profil modifié                                                                |
| BM-2 | P0       | done     | Module énergie et pilote limité            | Module `meross.energy` + pilote MSS305 simulé ; identités vérifiées ; activation production après release 2.8.0 ; `ConsumptionX/H` différés                                     |
| BM-3 | P1       | done     | Module thermostat                          | Climate, configuration, diagnostics et calendrier : MTS200 éditable, MTS300 lecture seule ; activation pilote et validation matérielle différées ; PR cloud #114 et broker #209 |
| BM-4 | P1       | done     | Module hub et découverte contrôlée         | Découverte contrôlée et création dynamique des entités ; `ma151` et validation matérielle différées ; aucune activation production                                              |
| BM-5 | P2       | done     | Modules volets et garage                   | Modules `meross.cover` et `meross.garage` livrés et dormants ; lumière retirée de BM-5 ; aucun profil de production modifié ; activation reportée à S4-3                        |
| BM-6 | P2       | deferred | Généralisation mesurée aux autres familles | Absorbé par S4-3 et S4-4 ; la généralisation passe désormais par les capabilities partagées et la matrice de compatibilité                                                      |

### Portes de compatibilité

- aucun profil existant ne change sans activation explicite ;
- un profil sans module doit compiler exactement comme aujourd’hui ;
- un profil N-1 doit rester fonctionnel et déclencher une notification ;
- un module absent ou incompatible ne doit jamais produire une application
  partielle ;
- aucun changement d’identité, de plateforme ou de commande validée ;
- `requires` et propriété des namespaces validés par le linter ;
- le manifeste de modules est signé avec le catalogue.

### Tests obligatoires

- module factice et tests de conformité ;
- compilation et manifeste compilé ;
- dispatch runtime et commandes ;
- compatibilité ancien/nouveau broker et intégration ;
- notification N-1 ;
- non-régression des identités et des entités ;
- hub statique et découverte contrôlée ;
- parité broker/cloud ;
- validation matérielle du pilote.

## Schema 4 — capabilities partagées et compatibilité

Objectif : remplacer les sous-modules internes par des capabilities partagées,
faire du profil le propriétaire de l’identité et livrer le schéma 4 sans casser
les intégrations ni les identités existantes.

Décisions et contrats :

- [ADR 003](architecture/ADR-003-capability-modules.md)
- [ADR 004](architecture/ADR-004-schema4-compatibility.md)
- [Schéma de profil 4](specs/PROFILE-SCHEMA-4.md)
- [Contrat module/capability](specs/CAPABILITY-MODULE-CONTRACT.md)
- [Exceptions et quirks](specs/EXCEPTIONS-AND-QUIRKS.md)
- [Compatibilité de release](specs/RELEASE-COMPATIBILITY.md)

| ID     | Priority | Status      | Scope                                                                       | Validation / notes                                                                                                                                                    |
| ------ | -------- | ----------- | --------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| S4-0   | P0       | done        | ADR, specs, schémas JSON, journal de décisions                              | Docs et outillage M0 livrés ; aucun profil modifié                                                                                                                    |
| S4-1   | P0       | done        | Moteur 3.0, schéma 4, legacy v3, M1 socle 5.0/2.0                           | Livré en 2.0.0 / 5.0.0 : capabilities, compilateur pilote, engine 3.0 et manifeste ; aucune activation production                                                     |
| S4-2   | P0       | done        | Pilote `meross.toggle` + `meross.cap.onoff`, `meross.energy` + capabilities | Livré en 5.1.0 / 2.1.0 : moteur 3.1, MSS110/MSS305/MSS310 en schéma 4, parité de migration et repli schéma 3 ; voir [M2-PLAN](design/M2-PLAN.md)                      |
| S4-3   | P1       | done        | `light`, `thermostat`, `hub`, `cover`, `garage`                             | Livré en 5.2.0 / 2.2.0 : moteur 3.2, MSL610 actif, MRS100 en fixtures, thermostat/garage/hub dormants ; [plan M3](design/M3-PLAN.md)                                  |
| S4-3.1 | P1       | in-progress | Alignement strict de M3 sur la spec                                         | A, B, C, D, E, F et G faits ; H1 fait ; H2 techniquement réalisé, non clos ; H3-H4 non commencés ; statut détaillé dans le [plan M3.2](design/M3.2-SPEC-ALIGNMENT.md) |
| S4-4   | P1       | planned     | Retrait du chemin schéma 3, M4 6.0/3.0                                      | N-1, migration documentée                                                                                                                                             |
| S4-5   | P0       | in-progress | Matrice de compatibilité et garde `requires_engine`                         | Garde appliquée (linter, compilateur, registre, schémas JSON) ; golden gate fixtures exécuté sur les changements de code (PR #330) ; automatisation de la matrice ancien/nouveau intégration × broker reste à faire (spike de faisabilité dédié) |
| S4-6   | P1       | in-progress | Fixtures `validated/in-progress/reported`                                   | Les 6 fixtures des familles M3 existent (tests/fixtures/m3/) ; reste à faire : mécanisme de statuts différenciés (tout est « reported » aujourd'hui), parité frame-driven, entrées devices.yaml (MTS200/MTS300/MSH300 — validation matérielle) |
| S4-7   | P1       | in-progress | Matrice de couverture et gates CI                                           | `tools/check_coverage.py` valide un rapport JSON fourni (pas de génération depuis les sources, pas de hash) ; seul son test unitaire tourne en CI ; rapport coverage-v1 réel par famille + gates à construire (chantier dédié) |

### Portes de compatibilité

- le catalogue reste en `schema_version: 2` ;
- tout profil schéma 4 porte `requires_engine >=3.0` ;
- le broker 2.1 sert les profils schéma 3 et 4 ;
- les profils M2 utilisent `match.priority` et conservent un profil schéma 3 de repli ;
- l’intégration 5.0 compile le schéma 3 ;
- M1 n’active aucun profil de production en schéma 4 ;
- aucun `unique_id` ni entité validée ne change ;
- aucun downgrade ne supprime d’entité automatiquement ;
- tout profil schéma 4 remplaçant un profil schéma 3 validé passe la
  [parité de migration](testing/SCHEMA4-MIGRATION-PARITY.md) avant activation.

### Tests obligatoires

- compilation schéma 3 et schéma 4 ;
- garde `requires_engine` et skip par l’ancien moteur ;
- matrice ancien/nouveau broker × intégration ;
- goldens par appareil ;
- signature du catalogue ; couverture sémantique et `coverage_hash` : chantier C
  ouvert (A4/S4-7) ; aucun gate C n’est branché sur un rapport réel en CI ou
  en preflight ;
- parité broker/cloud ;
- rollback M1 et M2/M3.

### B3 / D6–D10 — décisions et livraisons (2026-12-31)

Les arbitrages D1–D10 retiennent la décision C : exceptions signées dans le
profil + diagnostics. Le describe cloud est propriétaire du fait abilities
runtime de référence ; la persistance broker de `System.Ability` est une
observation distincte avec ses consommateurs matching actuels. `abilities_partial`
est différé sans prédicat mesurable et consommateur ; aucun fallback
`payload.all.digest`/`control` ne sert au matching ou à l’activation ;
`allow_unknown_abilities` est différé. Les usages actuels du digest pour l’état
initial, les hubs, les sous-appareils et les canaux sont inchangés. Repairs,
namespaces tardifs et recompilation sont hors B3. D10 est strictement
documentaire : aucun code, schema, workflow ou pin.

D6/D7 sont livrés dans le périmètre **O3 amendé** par
[cloud #235](https://github.com/mazkagaz/meross-local-cloud/pull/235) et
[broker #334](https://github.com/mazkagaz/meross-local-broker/pull/334),
toutes deux mergées : preuve HA end-to-end jusqu’au
`RuntimeContext`, aux entités HA et aux diagnostics ; contrats brut
caller/effectif/`abilities_unknown` et `exception.applied` alignés ; moteur
broker resynchronisé sur le merge cloud `67dfa56`. Visibilité du profil compilé
et de `describe`, sans interdiction d’activation par exception signée, sans
changement du matching broker et sans export du brut d’un descripteur non
matché.

### D2-A — contrat des exceptions, moteur 3.5.0 (2027-01-02)

D2-A livre le moteur **3.5.0** après [cloud #241](https://github.com/mazkagaz/meross-local-cloud/pull/241), mergée sur `da60459`, puis resynchronisation et pin broker :

- `observed_caps` est limité aux `namespaces.observe` valides et matchés, avec `activate` textuel hors namespace ignoré ; les records `abilities.add` / `ignore`, même avec `activate`, n’en sont plus une source ;
- l’admission commune applique les vetos namespace et ability avec erreurs stables pour toute candidate effectivement évaluée, y compris non gagnante ou dans un module optionnel déjà/devient inactif. Le prédicat direct/groupé est aligné, sans changer les early returns, le matching ou `_apply_module_activations()` ;
- la grammaire `exceptions.*.firmware` est ASCII, fail-closed et stable : spec invalide → erreur et `applied: false` ; spec valide avec firmware device absent/malformed → simple non-correspondance. `requires_engine` et `min_engine` sont inchangés ;
- les miroirs de tests broker, les frontières de version 3.5.0/3.6.0, l’assertion littérale du manifeste et les preuves Docker publics sont alignés. Aucun profil YAML de production ni schéma JSON n’est migré.

**Suivis D2/D4 ouverts :** records V2 D2-B et alignement `ACT-03-R2`, durcissement JSON/redaction D4, rejet technique obligatoire des `subdevices[].exceptions`, arbitrage produit `unknown` × `abilities.ignore`, options/priorités des compositions directes et agrégation des erreurs/early returns. Aucun nouvel usage production de `activate:` n’est autorisé par D2-A.

### Suivis B3 et produit restant ouverts

Suivis séparés restant ouverts : contradiction `ACT-03-R2`,
`match.abilities.none`, export du brut d’un descripteur non matché en attente
d’un cadrage sécurité/spécification cloud, chantier C couverture/hash
(A4/S4-7), `abilities_partial`, `allow_unknown_abilities` et fallback digest,
guidance historique `MIGRATION-5.0` EN/FR avec renvoi dans
`CONFIG-REPAIRS.md`, cas mss210 sans priorité, specs d’observabilité bornée,
variantes sur capture/preuve et option B d’observabilité uniquement sur besoin
mesuré.

**Report des documents de version D2-A — 2027-01-02.** Les README, SUPPORT,
`docs/versions.yaml`, CHANGELOG et tables de traduction concernés sont
classifiés `main` ou release publiée avant toute réécriture. Leur alignement
est reporté à la première PR de préparation de release suivant le merge broker
D2-A, et avant tout tag associé. Aucun générateur CI ne détecte cette
obsolescence ; aucune version applicative n’est déduite du seul bump moteur.

## Profile review — profils livrés et schéma générique

Objectif : stabiliser le catalogue actuel, définir un schéma de famille v4 avec
abilities optionnelles, puis seulement implémenter les profils génériques.

Le document de travail `DEFINITION-FAMILLES-GENERIQUES.md` (DRAFT, hors dépôt
broker) sert de base à la revue de spec. Aucun profil générique ne doit être
créé avant validation de cette revue.

| ID     | Priority | Status      | Scope                                                       | Validation / notes                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------ | -------- | ----------- | ----------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| PROF-1 | P1       | done        | Revue des profils livrés                                    | Inventaire des 41 profils (MSS425f inclus), classification exact/famille/legacy, convention de nommage `_v4`/`_v4s`, dette de migration et compatibilité des identités ; livrable : [revue du catalogue](design/PROFILE-CATALOG-REVIEW.md) (cette PR).                                                                                                                                                                                                   |
| PROF-2 | P1       | done        | Revue de spec du schéma générique v4                        | Optionalité des modules spécifiée (`PROFILE-SCHEMA-4` §7) et moteur 3.4.0 livré par [cloud #201](https://github.com/mazkagaz/meross-local-cloud/pull/201) et [broker #310](https://github.com/mazkagaz/meross-local-broker/pull/310), fusionnés le 2026-12-19. Revue soldée par cette PR ; livrable : [revue du schéma générique v4](design/PROFILE-GENERIC-V4-REVIEW.md) (matrice obligatoire/optionnel, abilities ignorées, matching firmware/modèle). |
| PROF-3 | P1       | in-progress | Profils génériques v4 avec abilities optionnelles manquants | [#290](https://github.com/mazkagaz/meross-local-broker/issues/290) ouverte ; `meross.mss.v4s` livré par cette PR (profil générique MSS à module énergie optionnel, moteur >= 3.4.0) ; les familles génériques restantes (MSL, MRS, EM, diffuseurs) restent suivies dans #290. Validation matérielle MSS620 toujours en attente (VAL-5).                                                                                                                  |
| PROF-4 | P2       | planned     | Exposer `engine.version` dans l’API tuning et l’UI          | Optionnel : observabilité et diagnostic de compatibilité UI/backend ; aucun effet sur la compilation, les profils ou le matching ; non exposé dans l’API tuning/UI à date.                                                                                                                                                                                                                                                                               |

### Portes

- PROF-1 et PROF-2 sont des revues, pas des implémentations ; la livraison du moteur 3.4.0 (modules optionnels) ne vaut pas validation de PROF-2 ;
- PROF-3 est débloqué par la validation de PROF-2 ;
- aucune nouvelle convention `_v4`/`_v4s` avant PROF-1 ;
- aucun profil générique ni migration de masse avant PROF-3 ;
- les profils livrés restent inchangés pendant les revues.

## Test review actions

| ID   | Priority | Status | Scope                                                                                                        | Validation / notes                                                                                                                                                                                                                                                                                                                                                                           |
| ---- | -------- | ------ | ------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| T-B1 | P0       | done   | Require a coverage delta or a test-to-module link in the feature gate                                        | Module-to-test table enforced for Python and Web UI; path-only test-file check removed                                                                                                                                                                                                                                                                                                       |
| T-B2 | P0       | done   | Test or remove `mdns_register.py` (0 % line coverage)                                                        | Unit tests for CLI/register/unregister and functional CLI test with simulated D-Bus                                                                                                                                                                                                                                                                                                          |
| T-B3 | P1       | done   | Cover error paths in `broker_agent`, `db_helper`, `authentication`, `profile_engine/compiler` and `registry` | Registry/compiler error tests added; measured aggregate coverage 80 % on these modules                                                                                                                                                                                                                                                                                                       |
| T-B4 | P1       | done   | Run tests after merge on `main`, or add a merge queue                                                        | Covered by PR checks plus `main` protection (`strict`, admins enforced, no force push); the tested PR merge tree is the landed tree                                                                                                                                                                                                                                                          |
| T-B5 | P2       | done   | Standardize coverage thresholds and reporting across the three repos                                         | Broker 80 % (measured 83 %), integration 85 % with exclusions, pairer 24 % lines / 19 % branches; JUnit, XML, HTML and JaCoCo reports uploaded                                                                                                                                                                                                                                               |
| T-B6 | P2       | done   | Replace or label brittle style/packaging checks                                                              | Web UI source contracts centralized in `test_webui_styles.py`; duplicated E2E greps removed; packaging version pins labelled as intentional contracts                                                                                                                                                                                                                                        |
| T-B7 | P1       | done   | Detect stale cloud profile-engine pins                                                                       | Constat CF-01 : pin `86e145b` alors que cloud `main` était `36a3aa9` ; contrôle de fraîcheur par hashes de contenu, allowlist limitée au wrapper `__init__.py` ; `scheduler.py` sorti de `profiles/` (https://github.com/mazkagaz/meross-local-cloud/issues/198), tests et workflow planifié ; [PR #306](https://github.com/mazkagaz/meross-local-broker/pull/306) et [PR #307](https://github.com/mazkagaz/meross-local-broker/pull/307) — [#271](https://github.com/mazkagaz/meross-local-broker/issues/271) |

## Optimisation CI

Objectif : réduire la durée totale de la CI sans supprimer de couverture ni paralléliser des suites qui partagent un état, des ports ou des fichiers de données.

| ID    | Priority | Status   | Scope                                                           | Validation / notes                                                                                                                                                                                                                                |
| ----- | -------- | -------- | --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CI-1  | P1       | done     | Mesurer la durée individuelle des tests et des jobs             | [Rapport](testing/CI-DURATIONS.md) ; broker 442 s (3 suites dont 2 reruns de fuseau), cloud 62 s (649 tests, 8,9 s de tests), pairer 172 s (84 tests, 5,3 s) ; overhead de setup/fixtures majeur sur cloud et pairer                              |
| CI-2  | P1       | done     | Paralléliser les familles de tests broker                       | Job Tests principal avec couverture + matrice `Europe/Paris` et `America/New_York` en parallèle ; reruns de fuseau séparés, artefacts JUnit dédiés ; objectif : réduire le chemin critique sous ~180 s                                            |
| CI-3  | P2       | deferred | Paralléliser les tests intégration/cloud                        | Mesures : job cloud ~116 s dont ~80 s d’installation et ~17 s de tests ; un sharding multiplierait le setup. Conserver une suite cloud complète et traiter le coût dans CI-5                                                                      |
| CI-4  | P2       | done     | Garder les tests Docker/E2E stateful hors sharding              | Pairer : Build 172 s → 88 s, Package 104 s en parallèle ; APK et rapports séparés ; Android smoke reste indépendant et domine le workflow                                                                                                         |
| CI-5  | P1       | planned  | Réduire les coûts de préparation                                | Priorité après CI-3 : mutualiser les caches pip/npm, éviter les installations dupliquées et réutiliser les couches Docker entre jobs quand c’est sûr ; cible cloud : installation de 80 s à réduire                                               |
| CI-6  | P3       | done     | Définir des budgets de durée et alerter en cas de régression    | Budgets par job dans les gates CI ; dépassement signalé par `::warning` et résumé, sans bloquer le gate ; tableau documenté dans [CI-POLICY](testing/CI-POLICY.md)                                                                                |
| CI-7  | P1       | done     | Annuler les runs remplacés dans le Builder                      | Groupe `builder-${{ github.ref }}` avec `cancel-in-progress: true` ; un push plus récent annule le build obsolète ; les runs PR ne publient pas d’image                                                                                           |
| CI-8  | P2       | done     | Définir la politique d’arrêt en cas d’échec                     | [Politique](testing/CI-POLICY.md) : concurrence pour les runs obsolètes, `needs` pour les dépendances, validations indépendantes poursuivies, `fail-fast: false` pour architectures/fuseaux, gate final strict ; concurrence ajoutée au CI pairer |
| CI-9  | P1       | done     | Rendre les PR Dependabot compatibles avec le gate Roadmap       | Exemption limitée à l’auteur `dependabot[bot]` et aux fichiers `.github/workflows/` ; `rebase-strategy: auto` ajouté ; validation par #141 après mise à jour de branche                                                                           |
| CI-10 | P1       | done     | Réduire les rechargements de catalogue dans les tests de tuning | Cache de catalogue par fixture + reloader explicite après écriture ; test d’invalidation ajouté ; suite locale 77,5 s → 39,8 s, test le plus lent 23,2 s → 2,25 s ; validé en CI                                                                  |
| CI-11 | P2       | done     | Optimiser l’Android smoke du pairer                             | Cache AVD + image `default` ([pairer #77](https://github.com/mazkagaz/meross-local-pairer/pull/77)) : **205 s → 167 s** en cache miss, **136 s** en cache hit ; couverture instrumentée conservée ; budget 240 s à reconsidérer                   |

## Améliorations UI

| ID   | Priority | Status | Scope                                                                     | Validation / notes                                                                                                                                         |
| ---- | -------- | ------ | ------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| UI-1 | P2       | done   | Déplacer « Rotate Local Agent secret » de la page Home vers Configuration | Bouton déplacé dans la carte Local Agent de la page Configuration ; confirmation, endpoint et snackbar conservés ; test Angular du composant Configuration |

## Observabilité

| ID    | Priority | Status | Scope                                                                  | Validation / notes                                                                                                                                                                                                                                                                                    |
| ----- | -------- | ------ | ---------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| LOG-1 | P2       | done   | Reprendre les logs d’erreur Mosquitto après déploiement des timestamps | Capture 2026-12-05 : pas d’échec d’authentification ; drops TLS `_agent` (18–24 min) corrélés aux écritures concurrentes paho `loop()` + thread de refresh. Correctif `loop_start()` et supervision du thread réseau livré en 1.10.2 (PR #169) ; validation de **54 min sans drop TLS** le 2026-12-05 |
| LOG-2 | P1       | done   | Télécharger les logs courants complets                                 | `?full=1` renvoie tout le fichier courant ; boutons UI full/redacted alignés ; tests API, provider Angular et smoke Docker validés ; PR #162                                                                                                                                                          |

## Releases

Politique : chaque version publiée doit avoir une **GitHub Release** en **anglais** et un **changelog d’add-on en anglais** (affiché par Home Assistant), car ils s’adressent aux utilisateurs et portent les notes de migration et de compatibilité. Les documents internes et la roadmap restent en français.

| ID    | Priority | Status | Scope                                                            | Validation / notes                                                                                                                                                                                                                                      |
| ----- | -------- | ------ | ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| REL-1 | P1       | done   | Publier une GitHub Release anglaise à chaque version             | Politique adoptée avec la 1.10.0 : release anglaise publiée sur le tag `v1.10.0`, notes utilisateur en anglais, documentation développeur en français                                                                                                   |
| REL-2 | P2       | done   | Automatiser la création de la Release au push d’un tag `v*`      | `.github/workflows/release.yaml` : vérifie le tag et la version, extrait les notes anglaises du CHANGELOG, exige le tag sur `main`, publie en `latest` et vérifie le résultat ; tests unitaires et contrôle Docs ; premier passage réel au prochain tag |
| REL-3 | P1       | done   | Changelog de l’add-on en anglais, car affiché par Home Assistant | 1.10.0 traduit dans `CHANGELOG.md` ; historique français archivé dans `CHANGELOG.fr.md` ; futures sections en anglais                                                                                                                                   |

## Validation terrain et écosystème

Objectif : industrialiser les retours matériels et réduire la maintenance documentaire, sans fragiliser les profils signés.

| ID     | Priority | Status  | Scope                                                | Validation / notes                                                                                                                                                                                                                                                                                                             |
| ------ | -------- | ------- | ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| VAL-1  | P1       | done    | Template d’issue « device report »                   | Formulaire GitHub `device-report.yml` : modèle, firmware, versions broker/intégration, installation, namespaces testés, résultat, capture et confirmation de confidentialité ; lien depuis SUPPORT EN/FR                                                                                                                       |
| VAL-2  | P1       | done    | Registre de validation séparé et SUPPORT généré      | `docs/validation/devices.yaml` source unique ; génération `SUPPORT.md`/`.fr.md` par `tools/generate_support.py` ; contrôle CI et tests unitaires ; aucun statut ajouté aux profils signés                                                                                                                                      |
| VAL-3  | P2       | blocked | Validation matérielle MSS310 (#199)                  | Validation initiale ON/OFF, bouton physique et mesures V/I/P obtenue via #45 ; énergie et calibration restent suivies dans #199 ; dépendent d’un testeur externe et de mesures de référence                                                                                                                                    |
| VAL-4  | P2       | done    | Validation matérielle MSXH0 (#192)                   | Validation testeur confirmée le 2026-12-17 (broker 2.3.1 / intégration 5.3.2) ; profil 2026.12.2 validé sans override : lumière, spray, absence de `turn_on` nu et d’`ERROR 5000`, pas d’entité réservoir                                                                                                                      |
| VAL-5  | P2       | blocked | Validation matérielle MSS620                         | Dépend d’un testeur externe et d’une capture MSS620 ; vérifier abilities, ON/OFF et payload `Electricity` avant tout profil exact                                                                                                                                                                                              |
| DOC-1  | P2       | done    | Vérifier/générer les tables de compatibilité         | `tools/check_compat_tables.py` compare les six tables EN/FR aux manifests des trois dépôts, avec `--check`/`--write` ; tests unitaires dans le job Docs ; workflow hebdomadaire `docs-compat.yaml` qui vérifie les six tables sur les trois dépôts                                                                             |
| DOC-2  | P2       | done    | CONTRIBUTING orienté contribution de profils         | `CONTRIBUTING.md` anglais + `CONTRIBUTING.fr.md` français : rapport Device report, capture redacted, brouillon, surcharge, lint/tests, registre de validation et PR ; bonnes premières contributions et confidentialité                                                                                                        |
| DOC-3  | P2       | done    | Générer les tables de compatibilité des trois dépôts | Option B : notes compactes, historique dans le changelog ; `docs/versions.yaml` + `tools/generate_versions.py` + marqueurs dans les six README ; versions lues depuis les manifests ; `--check` dans le job Docs broker et dans `docs-compat` ; tests unitaires ; `check_compat_tables.py` conservé comme contrôle indépendant |
| DIST-1 | P3       | done    | Canaux alternatifs pendant l’attente F-Droid         | Obtainium et Accrescent documentés dans les README pairer EN/FR ([#76](https://github.com/mazkagaz/meross-local-pairer/pull/76)) ; Accrescent indisponible (inscriptions fermées), recette F-Droid conservée pour après 2027-02-15                                                                                             |
| UX-1   | P3       | blocked | Nudge HA pour `mqtt_integrity_enforce`               | Dépend d’un compteur de mismatches côté broker et d’une période d’observation ; ne pas pousser `enforce` sans preuve. La limite MQTT locale 1 msg/s, burst 5/5 s est déjà documentée                                                                                                                                           |

## Profile telemetry architecture

Canonical plan and decisions: [PROFILE-TELEMETRY](design/PROFILE-TELEMETRY.md).

Principles:

- profile-driven behavior only; no device-specific code;
- a Meross device answers requests; `PUSH` is not a guarantee;
- `content` becomes mandatory for every profile namespace;
- clock sync is a broker-wide default with a profile opt-out;
- energy is derived generically from power and persisted per device identity.

| ID   | Priority | Status | Scope                                                     | Validation / notes                                                                                                                                                                        |
| ---- | -------- | ------ | --------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| PT-1 | P0       | done   | Profile schema v3: mandatory `content` for each namespace | Schema v3, linter warnings for legacy profiles, 20 existing profiles migrated plus the MSS305 profile; unit and Docker functional checks                                                  |
| PT-2 | P0       | done   | Content-to-polling policy                                 | Compiler mapping: `sensor_fast` 5 s despite PUSH, `sensor_slow`/`history` 300 s, `control`/`state` keep PUSH; explicit `polling` overrides field by field; unit, parity and Docker checks |
| PT-3 | P0       | done   | Generic scheduler refresh                                 | Sensor namespaces are requested periodically; control/state stay one-shot; mixed batches and reconnect refresh covered by scheduler tests                                                 |
| PT-4 | P0       | done   | Broker clock tracking and sync                            | Smoothed per-device drift, warning at 2 s, active sync after sustained 5 s drift, boot/zero timestamps ignored, profile `clock` policy and tests                                          |
| PT-5 | P0       | done   | Integration clock diagnostics                             | Per-device smoothed drift, usable timestamp/fallback, diagnostics block; no active sync in the integration                                                                                |
| PT-6 | P0       | done   | Generic energy accumulator                                | Total/day/hour derived from power with trapezoidal integration; gap handling; per-device persistence; profile `energy` block and runtime tests                                            |
| PT-7 | P0       | done   | MSS310 and MSS305 profiles                                | MSS310 energy block, bundled MSS305 profile with sensor_fast/energy, profile, functional and parity tests                                                                                 |
| PT-8 | P1       | done   | Energy persistence lifecycle                              | Snapshot/restore covers restart/reload/update; removal through unbind and repair purges runtime state; persistence keyed by stable device UUID                                            |
| PT-9 | P1       | done   | Telemetry test matrix                                     | [Full matrix](testing/PROFILE-TELEMETRY-MATRIX.md): schema, compiler, scheduler, clock, energy, persistence and profile parity                                                            |

## Connecteur Refoss EM06P

**Phase actuelle : documentation uniquement, aucune implémentation.**

La variante **P** observée expose une API **Refoss** sur MQTT. L’appareil n’est
pas seulement passif : il répond à des requêtes RPC, et `Refoss.Status.Get`
publie les mesures de tous les canaux sur le topic `notify`.

L’audit de `meross_lan` 6.0.4 apporte une nuance importante : le code ne décode
aucun payload Refoss RPC, mais il prend en charge l’EM06 via le protocole Meross
standard `Appliance.Control.ElectricityX` / `ConsumptionH`. Cette seconde
surface est documentée sur un **EM06**, pas sur un **EM06P P**.

Constats à retenir :

- topics Refoss observés : `<dev_id>/rpc/publish`, `<dev_id>/rpc/subscribe` et
  `<dev_id>/notify` ;
- enveloppe RPC : `{id, src, dst, method}` ; la réponse arrive sur
  `rpc/publish`, tandis que `rpc/subscribe` renvoie l’écho ;
- `Refoss.DeviceInfo.Get` renvoie `model=em06p`, `fw_ver=12.1.2`,
  `hw_ver=12.0.0`, `api_ver=1.0`, `auth_en=false` ;
- `NotifyStatus` fournit déjà le schéma des six canaux et des compteurs
  d’énergie import/retour ; le lien exact avec `Status.Get` reste à confirmer ;
- `meross_lan` interroge `ElectricityX` avec `channel: 65535` et documente les
  échelles mA/mV/mW/Wh ; aucune preuve que l’EM06P P expose cette interface ;
- deux surfaces locales sont donc possibles, mais elles n’ont jamais été
  observées ensemble sur le même EM06P P ;
- restent inconnus : unités Refoss, sémantique des 14 valeurs `emdata`,
  catalogue complet des méthodes, identité commune des appareils du fil.

| ID      | Priority | Status      | Scope                                               | Validation / notes                                                                                                                                                                                                                                                  |
| ------- | -------- | ----------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| EM06P-1 | P1       | in-progress | Qualifier les deux surfaces possibles de l’EM06P P  | Refoss RPC confirmé, schéma `NotifyStatus` six canaux connu ; vérifier si `ElectricityX`/`ConsumptionH` existe sur un EM06P P ; confirmer `Status.Get` ↔ `NotifyStatus` ; préciser unités et `emdata`. Documentation seulement, pas de capture complète redemandée. |
| EM06P-2 | P2       | deferred    | Connecteur Refoss ou réutilisation du profil Meross | Décision après qualification : Refoss RPC (topics, corrélation, six canaux) ou profil `meross.em` si `ElectricityX` est prouvé. Aucun code dans la phase actuelle ; tests unitaires, golden frames et fonctionnel à prévoir seulement après décision.               |
| EM06P-3 | P2       | blocked     | Validation matérielle EM06P P                       | Dépend d’un testeur externe, de l’identité complète de l’appareil et de la confirmation de la surface disponible ; aucun statut de support ni promesse de compatibilité avant validation réelle.                                                                    |

## Rules

- Every pull request that changes behaviour must update this file.
- A pull request with no roadmap impact must contain the exact line `Roadmap: none` in its description.
- Release versions and tags are authoritative; this file describes intent and status.
- Do not mark a phase `done` without a linked validation test or PR.
