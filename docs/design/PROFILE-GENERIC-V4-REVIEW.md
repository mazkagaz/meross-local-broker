# Revue du schéma générique v4 — PROF-2

- **Statut** : document de revue PROF-2 (roadmap, section « Profile review »).
  Revue de spec, pas une implémentation : aucun YAML de profil, aucun code,
  aucune modification du dépôt cloud.
- **Date** : 2026-12-20. **Périmètre** : les 41 profils de
  `meross_local_broker/rootfs/opt/custom_broker/device_profiles/` et le moteur
  `profile_engine/` — lecture seule, aucun profil modifié.
- **Sources des faits** : le catalogue lui-même, `profile_engine/builtin.py`
  (registre `DEFAULT_ENTITY_MODULES`), `profile_engine/compiler_v4.py`
  (`_module_supports_optional` et dispatch de compilation),
  `profile_engine/match.py`, les définitions de modules (`toggle.py`,
  `energy_entity.py`, `light_entity.py`, `cover_entity.py`,
  `thermostat_entity.py`, `garage_entity.py`, `hub_entity.py`),
  `tests/fixtures/devices/`, `test_profiles.py`, `test_http_api.py`,
  `docs/specs/PROFILE-SCHEMA-4.md`, `docs/specs/EXCEPTIONS-AND-QUIRKS.md`,
  `docs/design/PROFILE-CATALOG-REVIEW.md` (PROF-1),
  `docs/design/MSS-FAMILIES-AND-ELECTRICITY.md` (document source, supprimé par
  cette PR).
- **Méthode** : tableaux factuels générés par script hors dépôt depuis le
  catalogue et le registre moteur réels (même méthode que PROF-1), puis
  revérifiés par le même script. Rien n'est recopié de mémoire.
- **Avertissement** : les tableaux des sections A.1 et A.2 sont des faits
  générés ; les statuts des sections A.3, B, C et D sont des **décisions
  arbitrées en PROF-2 le 2026-12-20**, pas des données du catalogue.

## A. Matrice obligatoire/optionnel par famille et par module

### A.1 Fait — modules déclarés par les profils `v4s` livrés (généré)

| Famille | Profil v4s | Modules déclarés | Priorité |
| ------- | ---------- | ---------------- | -------- |
| Garage | `meross.garage.v4s` | `meross.garage@3` | 200 |
| MRS100 | `meross.mrs100.v4s` | `meross.cover@3` | 200 |
| MSH300 | `meross.msh300.v4s` | `meross.hub@3` | 200 |
| MSL610 | `meross.msl610.v4s` | `meross.light@3` | 200 |
| MSS110 | `meross.mss110.v4s` | `meross.toggle@3` | 200 |
| MSS305 | `meross.mss305.v4s` | `meross.toggle@3`, `meross.energy@3` | 200 |
| MSS310 | `meross.mss310.v4s` | `meross.toggle@3`, `meross.energy@3` | 200 |
| MTS200 | `meross.mts200.v4s` | `meross.thermostat@3` | 200 |
| MTS300 | `meross.mts300.v4s` | `meross.thermostat@3` | 200 |

Aucun des 41 profils du catalogue ne déclare `optional: true` (vérifié par
script sur l'intégralité du catalogue) : les profils livrés conservent la
sémantique stricte, tous modules déclarés obligatoires. Le moteur 3.4.0 livré
(cloud #201, broker #310, fusionnés le 2026-12-19) était moteur + tests, les
profils n'ont pas été touchés.

### A.2 Fait — mécanisme d'admission de `optional` (généré)

Mécanisme réel (`compiler_v4.py`, `_module_supports_optional`) : un module est
éligible à `optional` si et seulement si `builder is None` **et** au moins un
de ses templates porte des bindings `state`/`movement`/`commands` (chemin
`_compile_bound_entity`). Sinon, toute déclaration `optional` est refusée avec
l'erreur « optional is not supported for this module ». Table évaluée par
script sur le registre réel `DEFAULT_ENTITY_MODULES` (`builtin.py`) :

| Module | Builder | Templates liés (state/movement/commands) | Éligible `optional` |
| ------ | ------- | ---------------------------------------- | ------------------- |
| `meross.toggle@2` | non | non | non — chemin mono-capability legacy (`_select_capability`) |
| `meross.toggle@3` | non | oui | **oui** |
| `meross.energy@2` | non | non | non — chemin mono-capability legacy (`_select_capability`) |
| `meross.energy@3` | non | oui | **oui** |
| `meross.light@2` | oui (`_build_light`) | non | non — chemin builder (`_build_module`) |
| `meross.light@3` | non | oui | **oui** |
| `meross.cover@2` | oui (`_build_cover`) | non | non — chemin builder (`_build_module`) |
| `meross.cover@3` | non | oui | **oui** |
| `meross.thermostat@2` | oui (`_build_thermostat`) | non | non — chemin builder (`_build_module`) |
| `meross.thermostat@3` | non | oui | **oui** |
| `meross.garage@2` | oui (`_build_garage`) | non | non — chemin builder (`_build_module`) |
| `meross.garage@3` | non | oui | **oui** |
| `meross.hub@2` | oui (`_build_hub`) | non | non — chemin builder (`_build_module`) |
| `meross.hub@3` | non | oui | **oui** |

Lecture : les sept modules `@3` sont éligibles au même titre, `toggle@3` et
`energy@3` compris. Les `@2` sont refusés pour deux raisons distinctes :
`light`, `cover`, `thermostat`, `garage`, `hub` portent un `builder`
(chemin `_build_module`) ; `toggle@2` et `energy@2` n'ont ni builder ni
template lié et empruntent le chemin mono-capability legacy
(`_select_capability`). Le contrat d'activation des modules à builder reste
reporté jusqu'à un cas réel qui l'exige.

### A.3 Décision — statut d'optionalité v1 (arbitrage 1, 2026-12-20)

Statut par module (le mécanisme est celui de A.2 ; l'usage est la gouvernance
PROF-2) :

| Module | Mécanisme | Usage v1 (gouvernance) |
| ------ | --------- | ---------------------- |
| `meross.toggle@3` | éligible | optionnel autorisé ; **obligatoire** comme socle dans les futurs génériques (ex. `meross.mss.v4s`, `match.abilities.all: [Appliance.Control.ToggleX]`) |
| `meross.energy@3` | éligible | **optionnel** (usage v1) ; obligatoire uniquement dans les familles qui le déclarent |
| `meross.light@3` | éligible | éligible au mécanisme, usage non décidé |
| `meross.cover@3` | éligible | éligible au mécanisme, usage non décidé |
| `meross.garage@3` | éligible | éligible au mécanisme, usage non décidé |
| `meross.hub@3` | éligible | éligible au mécanisme, usage non décidé |
| `meross.thermostat@3` | éligible | éligible au mécanisme, usage non décidé |
| modules `@2` (tous) | refusé | — |

**Note de gouvernance** : aucun usage optionnel n'est décidé au-delà de
`meross.toggle@3`/`meross.energy@3` dans les profils v1.

Statut par famille — la matrice couvre **toutes** les familles du catalogue
(24 familles, dérivées des ids de profils en retirant le suffixe `.v4`/`.v4s`),
pas seulement les 9 à variante `v4s` :

| Famille | Profil v4s | Modules déclarés (profil livré) | Statut v1 |
| ------- | ---------- | ------------------------------- | --------- |
| `meross.garage` | `meross.garage.v4s` | `meross.garage@3` | livré : obligatoire ; module éligible au mécanisme, usage optionnel non décidé |
| `meross.mrs100` | `meross.mrs100.v4s` | `meross.cover@3` | livré : obligatoire ; module éligible, usage non décidé |
| `meross.msh300` | `meross.msh300.v4s` | `meross.hub@3` | livré : obligatoire ; module éligible, usage non décidé |
| `meross.msl610` | `meross.msl610.v4s` | `meross.light@3` | livré : obligatoire ; module éligible, usage non décidé |
| `meross.mss110` | `meross.mss110.v4s` | `meross.toggle@3` | livré : obligatoire ; futur générique : `toggle@3` socle obligatoire ; pas de module énergie déclaré (pas de mesure) |
| `meross.mss305` | `meross.mss305.v4s` | `meross.toggle@3`, `meross.energy@3` | livré : obligatoires ; futur générique : `toggle@3` obligatoire (socle), `energy@3` optionnel (usage v1) |
| `meross.mss310` | `meross.mss310.v4s` | `meross.toggle@3`, `meross.energy@3` | livré : obligatoires ; futur générique : `toggle@3` obligatoire (socle), `energy@3` optionnel (usage v1) |
| `meross.mts200` | `meross.mts200.v4s` | `meross.thermostat@3` | livré : obligatoire ; module éligible, usage non décidé |
| `meross.mts300` | `meross.mts300.v4s` | `meross.thermostat@3` | livré : obligatoire ; module éligible, usage non décidé |
| `meross.em` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.hp110` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.map100` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.mfc` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.mod` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.mrs` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.ms600` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.msl` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.msl120` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.mss` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.mss.optional` | — | — | non applicable en v1 : pas de variante schéma 4 slim (repli legacy schéma 3, voir D) |
| `meross.mss425` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.mss425f` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.mss5` | — | — | non applicable en v1 : pas de variante schéma 4 slim |
| `meross.msxh0` | — | — | non applicable en v1 : pas de variante schéma 4 slim |

Précisions actées :

- futurs génériques (ex. `meross.mss.v4s`, PROF-3) : `meross.toggle@3`
  **obligatoire** (socle, `match.abilities.all: [Appliance.Control.ToggleX]`),
  `meross.energy@3` **optionnel** ;
- profils exacts livrés : sémantique stricte conservée, tous modules
  obligatoires (aucun `optional: true` dans le catalogue actuel) ;
- MSS110 : pas de module énergie déclaré (pas de mesure) — le statut
  « obligatoire » de `energy@3` ne s'applique qu'aux familles qui le
  déclarent.

La spec `PROFILE-SCHEMA-4.md` §7 « Périmètre v1 » est corrigée sur le
mécanisme réel, en **deux niveaux** (mécanisme d'admission / périmètre v1 de
gouvernance) pour rester cohérente avec la description des schémas JSON, qui
n'est pas modifiée : « v1 scope: template-bound modules only
(meross.toggle@3, meross.energy@3) », présente à l'identique dans
`device_profiles/schema_v4.json` et `docs/schemas/profile-v4.schema.json`, se
lit comme le périmètre d'usage et reste exacte. Les schémas ne sont pas
modifiés par cette PR ; une mise à jour éventuelle de leurs descriptions
voyagera dans une PR moteur/profils ultérieure.

#### Traceabilité de la priorité 200

L'arbitrage PROF-2 du 2026-12-20 retient `priority: 200` pour les futurs
génériques `v4s` (aligné sur la convention `_v4s` du catalogue : schéma 3 =
0 par défaut, 10 pour `meross.mss.optional` ; v4 = 100 ; v4s = 200) et
**remplace** la proposition de la revue de catalogue PROF-1 (section 4 :
« strictement supérieure à 10, sous 200 par convention, 100 analysée comme
candidate »), laquelle est marquée « DÉDUCTION, à arbitrer en PROF-2 » dans
son propre texte. La revue PROF-1 n'est pas modifiée (hors périmètre,
document daté de son cycle) : le présent livrable est l'enregistrement de
l'arbitrage, et les deux documents ne se contredisent plus une fois cette
mention en place. Rappel mécanique (`match.py`) : à tier égal, la priorité
départage (200 bat 10 et 0) ; les profils exacts gagnent par tier,
indépendamment de la priorité.

## B. Décision — abilities ignorées (arbitrage 2)

**Statu quo documenté.** Un profil ne déclare pas les abilities qu'il
n'utilise pas ; les abilities annoncées par l'appareil et non consommées par
le profil sont ignorées en silence. Il n'existe **aucune clé déclarative
dédiée dans le profil** — les exceptions signées (dont `abilities.ignore`,
avec preuve ; voir `docs/specs/EXCEPTIONS-AND-QUIRKS.md`) restent l'outil des
quirks modèle. La détection des lacunes repose sur l'observation terrain et
la capture MQTT (workflow existant).

Variantes écartées :

- **clé déclarative** (le profil listerait les abilities ignorées) : refusée —
  coût compilateur/schémas/synchronisation broker-cloud pour zéro
  consommateur actuel ;
- **note « futur diagnostic runtime »** : refusée à l'arbitrage.

La phrase correspondante est ajoutée en spec `PROFILE-SCHEMA-4.md` §7 (règle
d'activation).

## C. Décision — matching firmware/modèle (arbitrage 3)

**Refus documenté.** Le bloc `match` garde ses clés actuelles (`kind`,
`type`, `sub_type`, `mac_prefix`, `abilities`, `priority`) ; il n'existe pas
et il n'est pas prévu de critère firmware, matériel ou modèle supplémentaire,
et le matching par `type` existant reste inchangé. Les particularités
matériel/firmware passent par des profils exacts ou des exceptions signées
(`abilities.add` avec preuve). Les cas réels ont été couverts autrement :
MSS425f dispose d'un profil exact (`mss425f.yaml`, schéma 3) ; le bug GET
ToggleX (firmware 2.1.17, redémarrage après GET) est traité comme standard de
profil (commentaire de `mss.yaml`), pas comme critère de matching.

Réouverture uniquement sur cas réel prouvé, via une décision explicite. La
note correspondante est ajoutée en spec `PROFILE-SCHEMA-4.md` §4.

## D. Héritage de `MSS-FAMILIES-AND-ELECTRICITY.md`

Table « sujet → devenu quoi » :

| Sujet du document source | Devenu |
| ------------------------ | ------ |
| Profil générique de famille + capacités optionnelles (entités à `requires`) | Supersédé par la spec `PROFILE-SCHEMA-4.md` §7 (optionnalité au niveau module, clé `optional` dans la déclaration du module) et par la matrice de la section A |
| Profil séparé `mss.optional` | Devenu repli legacy : `meross.mss.optional`, schéma 3, `requires_engine: "<2.8"`, `priority: 10` — livré, inchangé |
| Calibration / ratios `voltageRatio`/`electricityRatio` | Migré vers `docs/design/MSS-ELECTRICITY-CALIBRATION.md` |
| Matching / précédence des profils | Inchangé : spec §4 + note de décision PROF-2 (section C) |

Table de correspondance « question ouverte du document source → destin » :

| Question ouverte du document source | Destin |
| ----------------------------------- | ------ |
| Entités optionnelles filtrées à la compilation ou à la création du runtime ? | Soldée par la section A et la spec §7 : l'optionnalité vit dans la déclaration du module, l'activation est pilotée par le compilateur |
| Quelles capacités doivent rester optionnelles (`Electricity`, `ConsumptionX`, `ConsumptionConfig`, autres) ? | Soldée par la section A (arbitrage 1) : usage v1 limité à `meross.toggle@3`/`meross.energy@3` |
| Les abilities suffisent-elles à choisir le profil énergie pour tous les MSS ? | Soldée par la section C (arbitrage 3) : `match` inchangé, cas réels couverts par profils exacts ou exceptions signées, réouverture sur cas réel prouvé |
| Les échelles par défaut doivent-elles être portées par le profil générique ou par des profils exacts ? | **Vive** — migre vers `docs/design/MSS-ELECTRICITY-CALIBRATION.md` |
| Faut-il exposer l'énergie dérivée si la puissance est seulement provisoire ? | **Vive** — migre vers `docs/design/MSS-ELECTRICITY-CALIBRATION.md` |
| La calibration doit-elle être stockée côté intégration ou côté broker ? | Migre vers `docs/design/MSS-ELECTRICITY-CALIBRATION.md` (question de calibration) |
| Peut-on obtenir un jour les comptes ADC ou une formule officielle pour exploiter `voltageRatio`/`electricityRatio` ? | Migre vers `docs/design/MSS-ELECTRICITY-CALIBRATION.md` (question de calibration) |

Le fichier source `docs/design/MSS-FAMILIES-AND-ELECTRICITY.md` est supprimé
par cette PR après migration (sections ci-dessus et fichier
`MSS-ELECTRICITY-CALIBRATION.md`) ; l'historique Git le conserve.

## E. Vérification et limites

- **Méthode de génération** : script hors dépôt (même méthode que PROF-1) qui
  parse les 41 YAML du catalogue, évalue `_module_supports_optional` sur le
  registre réel `DEFAULT_ENTITY_MODULES`, compte les fixtures de
  `tests/fixtures/devices/` et extrait les échelles et `legacy_classifiers`
  des profils. Les tableaux A.1/A.2 et les compteurs cités proviennent de ce
  script, relancé pour revérification ; rien n'est recopié de mémoire.
- **Faits revérifiés par script** : 41 profils ; 9 profils `v4s` tous à
  `priority: 200` ; aucun `optional: true` ; 24 familles (9 avec `v4s`, 15
  sans) ; 41 fixtures en correspondance 1:1 avec les ids de profils ;
  compteurs de profils à 41 (`test_profiles.py`, `test_http_api.py`) ;
  éligibilité `optional` des 14 versions de modules du registre.
- **Limites** : revue de spec, pas une implémentation — aucun profil
  générique n'est livré par ce document ; aucune validation matérielle
  nouvelle ; MSS620 reste absent de `docs/validation/devices.yaml` (non
  déclaré supporté) ; la matrice ne vaut pas livraison de PROF-3 et les
  statuts « usage non décidé » ne préjugent pas d'une décision future.
