# Plan M3 — familles lumière, volet, thermostat, garage et hub

- **Statut** : livré en intégration **5.2.0**, broker **2.2.0**, moteur **3.2.0**.
- **Date** : 2026-12-11.
- **Prérequis** : M2 livré en intégration **5.1.0**, broker **2.1.0**, moteur **3.1.0**.
- **Portée** : capabilities et entity modules des familles `light`, `cover`,
  `thermostat`, `garage` et `hub`, avec activation limitée aux profils
  matériellement validés.
- **Décisions amont** : ADR 003, ADR 004, `M0-PLAN`, `M1` et `M2` livrés.
- **Réserve M2** : la validation matérielle MSS310 (#45) reste ouverte ; son
  profil v4 est une parité stricte du schéma 3 déjà actif.

## 1. Objectif

Étendre le schéma 4 aux familles autres que les prises MSS, sans casser les
entités, les commandes ni les `unique_id` existants.

M3 doit prouver que le modèle capabilities + entity modules couvre :

- des entités à plusieurs sources d’état, notamment lumière et volet ;
- des commandes dont le payload dépend de plusieurs champs courants ;
- des modules avec runtime, notamment thermostat et découverte hub ;
- des templates de sous-appareils pour les hubs.

M3 ne retire pas le chemin schéma 3. Le retrait reste M4, après une version
de repli complète.

## 2. Périmètre

### Inclus

- capabilities `meross.cap.light.*`, `cover.*`, `thermostat.*`, `garage.*`
  et `hub.*` ;
- entity modules `meross.light`, `meross.cover`, `meross.thermostat`,
  `meross.garage` et `meross.hub` ;
- extensions du compilateur schéma 4 pour les états multiples, les commandes
  dépendantes, les runtimes et les sous-appareils ;
- profils schéma 4 additionnels pour les appareils validés ;
- fixtures schéma 4 des familles non encore validées, sans publication dans
  le catalogue ;
- parité de migration par profil activé ;
- activation contrôlée par version moteur ;
- tests unitaires, fonctionnels, compatibilité, Docker et parité ;
- release **5.2.0 / 2.2.0**, moteur **3.2.0**.

### Exclu

- retrait du schéma 3 ;
- activation d’un profil non validé matériellement ;
- refonte de l’UI Tuning ;
- généralisation du profil générique `msl`, `mss` ou `garage` en schéma 4 ;
- nouvelles familles hors lumière, volet, thermostat, garage et hub ;
- migration des dashboards ou des automatisations utilisateur.

## 3. Extensions d’architecture

M3 ajoute quatre capacités au compilateur et au contrat module/capability.

### 3.1 État et mouvement multi-sources

Une entité schéma 4 doit pouvoir lire :

- un état principal dans un namespace, par exemple
  `Appliance.Control.Light` pour la luminosité ;
- un mouvement ou un on/off dans un autre namespace, par exemple
  `Appliance.Control.ToggleX` ;
- un état de position et un état de mouvement séparés pour un volet.

Le compilateur v4 doit produire les mêmes `StateSpec`, `movement` et champs
résolus que le compilateur schéma 3, sans modifier les entités existantes.

### 3.2 Commandes dépendantes de plusieurs champs

Certaines commandes utilisent plusieurs valeurs courantes :

- `set_color_temp` sur MSL610 inclut la luminosité dans le payload ;
- les commandes de volet et de garage peuvent dépendre du canal et de la
  position.

Le contrat de commande doit permettre de déclarer les champs requis et leur
interpolation (`$value`, `$brightness`, `$channel`) sans code spécifique dans
le compilateur.

### 3.3 Runtime d’entity module

Les modules thermostat, hub et certains modules de configuration ont besoin
d’un runtime :

- calendrier thermostat et édition des schedules ;
- découverte contrôlée des sous-appareils hub ;
- rejeu de configuration volet et garage.

Le manifeste doit exposer le runtime, sa version et son hash de contrat. Un
module sans runtime reste statique.

### 3.4 Sous-appareils schéma 4

Le profil hub doit déclarer des `subdevices` et le compilateur v4 doit produire
des `SubDeviceTemplate` équivalents au schéma 3. La découverte reste limitée
aux templates déclarés : aucun sous-appareil arbitraire.

## 4. Capabilities

| Capability                       | Namespace principale                     | Rôle                                     |
| -------------------------------- | ---------------------------------------- | ---------------------------------------- |
| `meross.cap.onoff.togglex`       | `Appliance.Control.ToggleX`              | on/off, réutilisée par lumière et prises |
| `meross.cap.light.light`         | `Appliance.Control.Light`                | luminosité, température, capacité        |
| `meross.cap.light.backlight`     | `Appliance.Control.Light`                | rétroéclairage MRS100                    |
| `meross.cap.cover.rollershutter` | `Appliance.RollerShutter.State/Position` | position, mouvement                      |
| `meross.cap.cover.config`        | `Appliance.RollerShutter.Config/Adjust`  | durées, calibration, auto-ajustement     |
| `meross.cap.thermostat.mode`     | `Appliance.Control.Thermostat.Mode`      | température ambiante, consigne, mode     |
| `meross.cap.thermostat.schedule` | `Appliance.Control.Thermostat.Schedule*` | calendrier et édition                    |
| `meross.cap.garage.door`         | `Appliance.GarageDoor.State`             | ouverture, fermeture, états transitoires |
| `meross.cap.garage.config`       | `Appliance.GarageDoor.MultipleConfig`    | buzzer, activation, durées               |
| `meross.cap.hub.online`          | `Appliance.System.Online`                | état du hub                              |

Chaque capability fournit ses champs, commandes éventuelles, `state`, options,
contrat et hash. Les capabilities ne créent jamais d’entité.

## 5. Entity modules

| Module              | Entités principales                                      | Runtime              |
| ------------------- | -------------------------------------------------------- | -------------------- |
| `meross.light`      | `light`                                                  | non                  |
| `meross.cover`      | `cover`, `position`, durées, calibration, rétroéclairage | quirks configuration |
| `meross.thermostat` | `climate`, configuration et calendrier selon validation  | oui                  |
| `meross.garage`     | `cover`, buzzer, activation, durées                      | quirks configuration |
| `meross.hub`        | `online`, sous-appareils déclarés                        | découverte contrôlée |

Les modules sont propriétaires des entités. Le profil conserve les clés,
plateformes, canaux, classifiers et le device cible.

## 6. Profils et activation

M3 applique la même règle que M2 : profils schéma 4 **additionnels**, profils
schéma 3 conservés, sélection par `match.priority`.

### Activation autorisée

Un profil v4 ne peut être publié dans le catalogue que si :

- sa capture ou sa fixture de découverte est disponible ;
- la parité schéma 3 / schéma 4 est exacte ;
- les `unique_id` sont identiques ;
- le modèle est validé matériellement, ou le profil v4 est une parité stricte
  d’un profil schéma 3 déjà actif et n’ajoute aucune entité.

Candidats de publication M3, sous réserve de la validation finale :

- **MSL610** : lumière validée, profil exact `meross.msl610.v4` ;
- **MRS100** : volet de référence, profil exact `meross.mrs100.v4`, avec
  confirmation matérielle finale avant publication.

### Modules livrés sans activation

Les familles suivantes reçoivent capabilities, modules et fixtures, mais
**aucun profil v4 n’est publié** tant que leur validation n’est pas acquise :

- thermostat MTS200/MTS300 ;
- garage MSG/RSG ;
- hub MSH300 et ses sous-appareils ;
- variantes lumière MSL120 et générique `msl`.

Le profil générique `msl`, le profil générique `garage` et les profils
thermostat restent en schéma 3.

### Versionnement

M3 introduit le moteur **3.2.0** :

- les profils M3 portent `requires_engine: ">=3.2"` et `match.priority: 100` ;
- l’intégration 5.1 / moteur 3.1 saute les profils M3 ;
- l’intégration 5.2 / moteur 3.2 les charge ;
- le broker 2.2 sert schéma 3 et 4 ;
- le broker 2.1 reste compatible en schéma 3.

## 7. Identité et goldens

Règles bloquantes pour chaque profil activé :

- mêmes `key`, `platform`, `channel`, `legacy_classifiers` ;
- mêmes `unique_id` pour toutes les entités existantes ;
- aucune entité validée ne disparaît ;
- les entités optionnelles gardent leurs clés et classifiers schéma 3 ;
- un diff d’identité est une erreur de compilation.

Goldens :

- broker : `expected_entities` et `expected_commands` par appareil ;
- cloud : `unique_ids` par appareil ;
- compilation schéma 3 et 4 côte à côte ;
- comparaison avant/après activation ;
- fixtures séparées pour les modules non activés.

## 8. Tests

### Unitaires

- parsing et build des capabilities lumière, volet, thermostat, garage, hub ;
- composition de champs et conflits ;
- états multi-sources et mouvement ;
- commandes dépendantes de plusieurs champs ;
- runtimes thermostat et hub ;
- templates de sous-appareils ;
- absence de namespace ou de champ facultatif.

### Fonctionnels

- MSL610 : on/off, luminosité, température de couleur via l’adapter ;
- MRS100 : position, mouvement, durées, calibration et rétroéclairage ;
- thermostat : compilation et calendrier sans activation catalogue ;
- garage : compilation et quirks sans activation catalogue ;
- hub : découverte limitée aux templates déclarés ;
- ancienne intégration : profils M3 sautés ;
- intégration 5.2 + broker 2.2 : profils M3 activés ;
- broker 2.1 + intégration 5.2 : repli schéma 3 ;
- rollback vers profil schéma 3.

### Parité de découverte — bloquant

Pour chaque profil publié, le test part des trames de découverte ou du
simulateur équivalent, laisse l’adapter découvrir les abilities, puis compare
strictement schéma 3 et schéma 4 :

- clés, plateformes, canaux, classifiers ;
- champs d’état, mouvement et commandes ;
- `unique_id` cloud ;
- entités créées et disponibles.

Les profils non publiés ne passent pas de test d’activation, mais leurs
fixtures doivent compiler sans erreur et passer la même comparaison
structurelle schéma 3 / schéma 4. La publication ajoute seulement la preuve de
validation matérielle.

### Matrice de tests par appareil

Règle bloquante : **tout nouveau profil schéma 4**, publié ou dormant, doit
reproduire le profil schéma 3 de référence avec les mêmes entités, commandes,
classifiers et `unique_id`. Un profil publié doit en plus être validé
matériellement.

| Profil / famille                               | Publication M3                            | Reproduction du profil schéma 3                            | Unités                                    | Fonctionnel normal                                                            | Fonctionnel dégradé                                                                      |
| ---------------------------------------------- | ----------------------------------------- | ---------------------------------------------------------- | ----------------------------------------- | ----------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| `meross.msl610.v4`                             | Oui, MSL610 validé                        | Parité frame-driven, goldens, `unique_id`                  | Capabilities lumière et on/off            | on/off, luminosité, température de couleur, PUSH/SETACK                       | offline/reconnect, abilities partielles, champ optionnel absent, rollback v3             |
| `meross.mrs100.v4`                             | Conditionnelle, après confirmation finale | Parité frame-driven, goldens, `unique_id`                  | Capabilities volet, config, backlight     | position, open/close/stop, durées, calibration, rétroéclairage                | offline/reconnect, abilities partielles, config par PUSH uniquement, quirks, rollback v3 |
| `meross.mts200.v4` / `meross.mts300.v4`        | Non, fixtures dormantes                   | Parité structurelle avec le profil schéma 3 existant       | Capabilities thermostat, schedule runtime | mode, consigne, température, calendrier, édition schedule                     | namespace absent, schedule invalide, édition hors limites, skip par 5.1                  |
| Profil v4 garage MSG/RSG                       | Non, fixtures dormantes                   | Parité structurelle avec `meross.garage` v3                | Capabilities door et config               | ouverture, fermeture, états transitoires, buzzer, durées                      | état inconnu, timeout, config absente, skip par 5.1                                      |
| `meross.msh300.v4`                             | Non, fixtures dormantes                   | Parité structurelle, y compris templates de sous-appareils | Capability online, templates subdevices   | hub online/offline, découverte des types déclarés, entités des sous-appareils | sous-appareil inconnu ignoré, sous-appareil offline, template absent, skip par 5.1       |
| Profils génériques `msl`, `garage`, thermostat | Non                                       | Restent en schéma 3                                        | Tests de non-activation                   | Compilation schéma 3 inchangée                                                | Absence de profil v4 publié                                                              |

La ligne de matrice d’un profil est ajoutée dans la PR qui crée ce profil, avec
les liens unitaires et fonctionnels du feature gate. Une ligne incomplète
bloque la PR et la release.

### Docker / CI

- `test_schema4_engine.py` étendu aux modules lumière et volet ;
- catalogue broker 2.2 ;
- E2E Docker, Supervisor, Standalone ;
- compatibilité ancien/nouveau et pins ;
- matrice de couverture des familles.

## 9. Découpage en PR

| PR   | Contenu                                                    | Dépend de |
| ---- | ---------------------------------------------------------- | --------- |
| M3-A | états multi-sources, commandes dépendantes, contrat        | M2        |
| M3-B | runtime d’entity module et manifeste                       | M3-A      |
| M3-C | sous-appareils schéma 4                                    | M3-B      |
| M3-D | capabilities et module lumière, MSL610                     | M3-A      |
| M3-E | capabilities et module volet, MRS100                       | M3-D      |
| M3-F | capabilities et module thermostat, fixtures dormantes      | M3-B      |
| M3-G | capabilities et module garage, fixtures dormantes          | M3-B      |
| M3-H | capability et module hub, fixtures et découverte dormantes | M3-C      |
| M3-I | moteur 3.2, activation gate, matrice de compatibilité      | M3-D à H  |
| M3-J | release 5.2.0 / 2.2.0, changelogs, pins                    | M3-I      |

Chaque PR conserve le schéma 3 fonctionnel.

## 10. Portes de sortie

M3 est terminé quand :

1. les extensions d’architecture sont testées ;
2. les capabilities et modules des cinq familles compilent et sont testés ;
3. MSL610 est activé en schéma 4 avec parité et `unique_id` exacts ;
4. MRS100 est activé ou explicitement reporté après validation finale ;
5. thermostat, garage et hub restent sans profil catalogue tant qu’ils ne
   sont pas validés ;
6. l’intégration 5.1 saute les profils M3 ;
7. l’intégration 5.2 charge les profils publiés ;
8. le broker 2.1 retombe sur le schéma 3 ;
9. les profils génériques `msl`, `garage` et les profils thermostat restent en
   schéma 3 ;
10. la matrice ancien/nouveau intégration × broker est documentée et testée ;
11. les releases 5.2.0 / 2.2.0 sont vertes ;
12. aucun profil d’une famille non validée n’est publié.

## 11. Risques

| Risque                               | Impact                        | Parade                                     |
| ------------------------------------ | ----------------------------- | ------------------------------------------ |
| État multi-sources mal normalisé     | entités lumière/volet fausses | parité stricte et goldens par appareil     |
| Commande dépendante mal interpolée   | payload SET invalide          | tests unitaires par commande et capture    |
| Runtime thermostat/hub non versionné | comportement divergent        | hash de contrat et manifeste               |
| Sous-appareil hub non déclaré        | entité arbitraire             | découverte limitée aux templates           |
| Profil non validé publié             | régression matérielle         | aucun profil catalogue sans validation     |
| Perte de `unique_id`                 | doublons HA                   | parité cloud et goldens                    |
| M3 trop large                        | release tardive               | lots par famille et activation progressive |

## 12. Références

- [Roadmap — Schema 4](../ROADMAP.md)
- [Plan M2](M2-PLAN.md)
- [ADR 003](../architecture/ADR-003-capability-modules.md)
- [ADR 004](../architecture/ADR-004-schema4-compatibility.md)
- [Contrat module/capability](../specs/CAPABILITY-MODULE-CONTRACT.md)
- [Compatibilité de release](../specs/RELEASE-COMPATIBILITY.md)
- [Parité de migration schéma 3 → 4](../testing/SCHEMA4-MIGRATION-PARITY.md)
- [Fixtures appareils](../testing/DEVICE-FIXTURES.md)
