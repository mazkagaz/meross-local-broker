# Revue du catalogue de profils — PROF-1

- **Statut** : document de revue PROF-1 (roadmap, section « Profile review »).
- **Date** : 2026-12-19. **Périmètre** : les 41 profils de
  `meross_local_broker/rootfs/opt/custom_broker/device_profiles/` — lecture
  seule, aucun YAML de profil modifié.
- **Sources des faits** : le catalogue lui-même, `profile_engine/match.py`,
  `profiles.py`, `frozen_uid` (`profile_engine/models.py:10`), compilateurs
  `profile_engine/compiler.py` et `compiler_v4.py`.
- **Méthode** : tableaux générés par script depuis le catalogue réel, puis
  revérifiés par script contre le catalogue et le compilateur (section 8).
  Les identités sont obtenues en compilant chaque profil avec le moteur,
  avec la même dérivation d'abilities que `tools/check_device_fixtures.py`.
- **Avertissement** : les colonnes factuelles sont générées ; les
  classifications « exact / famille » et les cibles de migration sont des
  **déductions de revue**, explicitement marquées comme telles.

## 1. Inventaire exhaustif (41 profils)

| Profil (id) | Version | Schéma | Variante | Types matchés | Class. | Abilities requises (all) | Priority | requires_engine | kind | sub_type | mac_prefix |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `meross.em` | 2026.11.0 | 3 | — | em, em06 | famille | Appliance.Control.ElectricityX | 0 | >=2.3 | device (défaut) | — | — |
| `meross.garage` | 2026.11.0 | 3 | — | msg, rsg | famille | Appliance.GarageDoor.State | 0 | >=2.4 | device (défaut) | — | — |
| `meross.garage.v4` | 2026.11.0 | 4 | v4 complète | msg, rsg | famille | Appliance.GarageDoor.State | 100 | >=3.2 | device (défaut) | — | — |
| `meross.garage.v4s` | 2026.11.0 | 4 | v4s slim | msg, rsg | famille | Appliance.GarageDoor.State | 200 | >=3.3 | device (défaut) | — | — |
| `meross.hp110` | 2026.11.0 | 3 | — | hp110 | exact | Appliance.Control.ToggleX, Appliance.Control.Light | 0 | >=2.2 | device (défaut) | — | — |
| `meross.map100` | 2026.11.0 | 3 | — | map | famille | Appliance.Control.Fan | 0 | >=2.2 | device (défaut) | — | — |
| `meross.mfc` | 2026.11.0 | 3 | — | mfc | famille | — | 0 | >=2.2 | device (défaut) | — | — |
| `meross.mod` | 2026.11.0 | 3 | — | mod | famille | — | 0 | >=2.2 | device (défaut) | — | — |
| `meross.mrs` | 2026.11.1 | 3 | — | mrs | famille | Appliance.RollerShutter.State | 0 | >=2.2 | device (défaut) | — | — |
| `meross.mrs100` | 2026.11.6 | 3 | — | mrs100 | exact | Appliance.RollerShutter.State | 0 | >=2.2 | device (défaut) | * | — |
| `meross.mrs100.v4` | 2026.11.6 | 4 | v4 complète | mrs100 | exact | Appliance.RollerShutter.State | 100 | >=3.2 | device (défaut) | * | — |
| `meross.mrs100.v4s` | 2026.12.0 | 4 | v4s slim | mrs100 | exact | Appliance.RollerShutter.State | 200 | >=3.3 | device (défaut) | * | — |
| `meross.ms600` | 2026.11.0 | 3 | — | ms600 | exact | Appliance.Control.Sensor.LatestX | 0 | >=2.2 | device (défaut) | — | — |
| `meross.msh300` | 2026.11.0 | 3 | — | msh | famille | — | 0 | >=2.4 | hub | — | — |
| `meross.msh300.v4` | 2026.11.0 | 4 | v4 complète | msh | famille | — | 100 | >=3.2 | hub | — | — |
| `meross.msh300.v4s` | 2026.11.0 | 4 | v4s slim | msh | famille | — | 200 | >=3.3 | hub | — | — |
| `meross.msl` | 2026.11.0 | 3 | — | msl, msl100, msl320, msl320cp | famille | Appliance.Control.Light | 0 | >=2.2 | device (défaut) | — | — |
| `meross.msl120` | 2026.11.0 | 3 | — | msl120 | exact | Appliance.Control.ToggleX (any: Appliance.Control.Light) | 0 | >=1.1 | device (défaut) | — | — |
| `meross.msl610` | 2026.11.4 | 3 | — | msl610 | exact | Appliance.Control.Light, Appliance.Control.ToggleX | 0 | >=2.6 | device (défaut) | — | — |
| `meross.msl610.v4` | 2026.11.4 | 4 | v4 complète | msl610 | exact | Appliance.Control.Light, Appliance.Control.ToggleX | 100 | >=3.2 | device (défaut) | — | — |
| `meross.msl610.v4s` | 2026.12.0 | 4 | v4s slim | msl610 | exact | Appliance.Control.Light, Appliance.Control.ToggleX | 200 | >=3.3 | device (défaut) | — | — |
| `meross.mss` | 2026.12.0 | 3 | — | mss, mss2, mss3, mop, p11, r10, r11, r21 | famille | Appliance.Control.ToggleX | 0 | >=2.2 | device (défaut) | — | — |
| `meross.mss110.v4` | 2026.12.0 | 4 | v4 complète | mss110 | exact | Appliance.Control.ToggleX | 100 | >=3.1 | device | — | — |
| `meross.mss110.v4s` | 2026.12.0 | 4 | v4s slim | mss110 | exact | Appliance.Control.ToggleX | 200 | >=3.3 | device | — | — |
| `meross.mss305` | 2026.12.0 | 3 | — | mss305 | exact | Appliance.Control.ToggleX | 0 | >=2.6 | device (défaut) | — | — |
| `meross.mss305.v4` | 2026.12.0 | 4 | v4 complète | mss305 | exact | Appliance.Control.ToggleX | 100 | >=3.1 | device | — | — |
| `meross.mss305.v4s` | 2026.12.0 | 4 | v4s slim | mss305 | exact | Appliance.Control.ToggleX | 200 | >=3.3 | device | — | — |
| `meross.mss310` | 2026.12.1 | 3 | — | mss310 | exact | Appliance.Control.ToggleX | 0 | >=2.6 | device (défaut) | — | — |
| `meross.mss310.v4` | 2026.12.1 | 4 | v4 complète | mss310 | exact | Appliance.Control.ToggleX | 100 | >=3.1 | device | — | — |
| `meross.mss310.v4s` | 2026.12.1 | 4 | v4s slim | mss310 | exact | Appliance.Control.ToggleX | 200 | >=3.3 | device | — | — |
| `meross.mss425` | 2026.11.0 | 3 | — | mss425, msp844 | exact | Appliance.Control.ToggleX | 0 | >=2.3 | device (défaut) | — | — |
| `meross.mss425f` | 2026.12.18.1 | 3 | — | mss425f | exact | Appliance.Control.ToggleX | 0 | >=2.3 | device (défaut) | — | — |
| `meross.mss5` | 2026.11.0 | 3 | — | mss5 | famille | Appliance.Control.Light | 0 | >=2.2 | device (défaut) | — | — |
| `meross.mss.optional` | 2026.12.1 | 3 | — | mss, mss2, mss3, mop, p11, r10, r11, r21 | famille | Appliance.Control.ToggleX, Appliance.Control.Electricity | 10 | <2.8 | device (défaut) | — | — |
| `meross.msxh0` | 2026.12.2 | 3 | — | msxh0 | exact | Appliance.Control.Spray, Appliance.Control.Light | 0 | >=2.5 | device (défaut) | — | — |
| `meross.mts200` | 2026.11.0 | 3 | — | mts2 | famille | — | 0 | >=2.2 | device (défaut) | — | — |
| `meross.mts200.v4` | 2026.11.0 | 4 | v4 complète | mts2 | famille | — | 100 | >=3.2 | device (défaut) | — | — |
| `meross.mts200.v4s` | 2026.11.0 | 4 | v4s slim | mts2 | famille | — | 200 | >=3.3 | device (défaut) | — | — |
| `meross.mts300` | 2026.11.0 | 3 | — | mts3, mts9 | famille | — | 0 | >=2.2 | device (défaut) | — | — |
| `meross.mts300.v4` | 2026.11.0 | 4 | v4 complète | mts3, mts9 | famille | — | 100 | >=3.2 | device (défaut) | — | — |
| `meross.mts300.v4s` | 2026.11.0 | 4 | v4s slim | mts3, mts9 | famille | — | 200 | >=3.3 | device (défaut) | — | — |

Notes de lecture :

- `kind` absent = `device` par défaut (`match.py`, `_score`) ; `priority`
  absente = 0 (`match.py`, `_match_priority`) ; `sub_type` et `mac_prefix`
  « — » = non déclarés.
- « Class. » = classification de revue **par déduction** (critères en
  section 3.1), pas une donnée du catalogue.
- `requires_engine` est repris tel que déclaré ; c'est un filtre de
  chargement au registre (`registry.py:93`), pas un critère de score.

## 2. Matching : rappel mécanique (sources)

- Tiers de score (`match.py:17-21`) : MAC+sub_type 5 > sub_type 4 > type
  exact 3 > préfixe 2 > générique `*` 1.
- Score préfixe : `(2, longueur max du préfixe, priority)`
  (`match.py:148`) ; `source_rank` (override) inséré avant la priority
  (`match.py:173`) ; à score égal, id lexicographique minimal gagnant avec
  `ambiguous = True` et warning (`match.py:179-185`).
- Chargement du catalogue (`profiles.py`) : scan du dossier, validation
  jsonschema (`schema.json` / `schema_v4.json`), clé = `profile.id` ; aucun
  tri par `schema_version`.
- Filtre `requires_engine` : appliqué au chargement du registre
  (`registry.py:93`, profil skippé si non satisfait) — **mais pas** dans le
  matching broker `profile_match.py` (constat C1, section 3.4).

## 3. Classification

### 3.1 Critères retenus (explicites)

- **exact** : tous les types déclarés désignent des modèles complets
  (correspondance littérale, tier 3) ; **déduction de revue**.
- **famille / préfixe** : au moins un type déclaré est un préfixe de famille
  couvrant des modèles non listés (tier 2) ; **déduction de revue**.
- **générique** : type `*` (tier 1) — aucun profil à date (vérifié par
  script).
- **legacy** (axe orthogonal, **déterministe**) : schéma 3 avec `payloads`,
  sans `modules`, `behavior` optionnel (22 des 23 profils schéma 3 n'ont pas
  de `behavior` ; seul `meross.mss` en a un). Les axes se croisent : un profil
  peut être à la fois exact et legacy (ex. `meross.mss310`).

### 3.2 Table de classification (générée)

| Profil | Fichier | Schéma | Legacy (critère déterministe) | modules | behavior | payloads | Class. matching (déduction) | Justification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `meross.em` | em.yaml | 3 | oui | non | non | oui | famille | type 'em' préfixe de famille, 'em06' modèle |
| `meross.garage` | garage.yaml | 3 | oui | non | non | oui | famille | types 'msg'/'rsg' préfixes (MSG100, RSG…) |
| `meross.garage.v4` | garage_v4.yaml | 4 | non | oui | non | oui | famille | types 'msg'/'rsg' préfixes |
| `meross.garage.v4s` | garage_v4s.yaml | 4 | non | oui | non | non | famille | types 'msg'/'rsg' préfixes |
| `meross.hp110` | hp110.yaml | 3 | oui | non | non | oui | exact | type 'hp110' modèle complet |
| `meross.map100` | map100.yaml | 3 | oui | non | non | oui | famille | type 'map' préfixe alors que l'id est map100 |
| `meross.mfc` | mfc.yaml | 3 | oui | non | non | oui | famille | type 'mfc' préfixe de famille |
| `meross.mod` | mod.yaml | 3 | oui | non | non | oui | famille | type 'mod' préfixe de famille |
| `meross.mrs` | mrs.yaml | 3 | oui | non | non | oui | famille | type 'mrs' préfixe de famille |
| `meross.mrs100` | mrs100.yaml | 3 | oui | non | non | oui | exact | type 'mrs100' modèle complet, sub_type '*' |
| `meross.mrs100.v4` | mrs100_v4.yaml | 4 | non | oui | non | oui | exact | type 'mrs100' modèle complet |
| `meross.mrs100.v4s` | mrs100_v4s.yaml | 4 | non | oui | non | non | exact | type 'mrs100' modèle complet |
| `meross.ms600` | ms600.yaml | 3 | oui | non | non | oui | exact | type 'ms600' modèle complet |
| `meross.msh300` | msh300.yaml | 3 | oui | non | non | oui | famille | type 'msh' préfixe, kind hub |
| `meross.msh300.v4` | msh300_v4.yaml | 4 | non | oui | non | oui | famille | type 'msh' préfixe, kind hub |
| `meross.msh300.v4s` | msh300_v4s.yaml | 4 | non | oui | non | non | famille | type 'msh' préfixe, kind hub |
| `meross.msl` | msl.yaml | 3 | oui | non | non | oui | famille | type 'msl' préfixe + modèles msl100/320/320cp |
| `meross.msl120` | msl120.yaml | 3 | oui | non | non | oui | exact | type 'msl120' modèle complet |
| `meross.msl610` | msl610.yaml | 3 | oui | non | non | oui | exact | type 'msl610' modèle complet |
| `meross.msl610.v4` | msl610_v4.yaml | 4 | non | oui | non | oui | exact | type 'msl610' modèle complet |
| `meross.msl610.v4s` | msl610_v4s.yaml | 4 | non | oui | non | non | exact | type 'msl610' modèle complet |
| `meross.mss` | mss.yaml | 3 | oui | non | oui | oui | famille | préfixes mss/mss2/mss3/mop/p11/r10/r11/r21 |
| `meross.mss110.v4` | mss110_v4.yaml | 4 | non | oui | non | oui | exact | type 'mss110' modèle complet (pas de v3) |
| `meross.mss110.v4s` | mss110_v4s.yaml | 4 | non | oui | non | non | exact | type 'mss110' modèle complet (pas de v3) |
| `meross.mss305` | mss305.yaml | 3 | oui | non | non | oui | exact | type 'mss305' modèle complet |
| `meross.mss305.v4` | mss305_v4.yaml | 4 | non | oui | non | oui | exact | type 'mss305' modèle complet |
| `meross.mss305.v4s` | mss305_v4s.yaml | 4 | non | oui | non | non | exact | type 'mss305' modèle complet |
| `meross.mss310` | mss310.yaml | 3 | oui | non | non | oui | exact | type 'mss310' modèle complet |
| `meross.mss310.v4` | mss310_v4.yaml | 4 | non | oui | non | oui | exact | type 'mss310' modèle complet |
| `meross.mss310.v4s` | mss310_v4s.yaml | 4 | non | oui | non | non | exact | type 'mss310' modèle complet |
| `meross.mss425` | mss425.yaml | 3 | oui | non | non | oui | exact | types 'mss425'/'msp844' modèles complets |
| `meross.mss425f` | mss425f.yaml | 3 | oui | non | non | oui | exact | type 'mss425f' modèle complet |
| `meross.mss5` | mss5.yaml | 3 | oui | non | non | oui | famille | type 'mss5' préfixe (couvre MSS510X reporté) |
| `meross.mss.optional` | mss_optional.yaml | 3 | oui | non | non | oui | famille | préfixes mss/mss2/mss3/mop/p11/r10/r11/r21 |
| `meross.msxh0` | msxh0.yaml | 3 | oui | non | non | oui | exact | type 'msxh0' modèle complet |
| `meross.mts200` | mts200.yaml | 3 | oui | non | non | oui | famille | type 'mts2' préfixe (MTS200…) |
| `meross.mts200.v4` | mts200_v4.yaml | 4 | non | oui | non | oui | famille | type 'mts2' préfixe |
| `meross.mts200.v4s` | mts200_v4s.yaml | 4 | non | oui | non | non | famille | type 'mts2' préfixe |
| `meross.mts300` | mts300.yaml | 3 | oui | non | non | oui | famille | types 'mts3'/'mts9' préfixes |
| `meross.mts300.v4` | mts300_v4.yaml | 4 | non | oui | non | oui | famille | types 'mts3'/'mts9' préfixes |
| `meross.mts300.v4s` | mts300_v4s.yaml | 4 | non | oui | non | non | famille | types 'mts3'/'mts9' préfixes |

### 3.3 Doublons fonctionnels et profils de repli

- **Triplets v3 / v4 / v4s** (doublons fonctionnels intentionnels, même
  famille, mêmes types) : `meross.garage`, `meross.mrs100`, `meross.msh300`, `meross.msl610`, `meross.mss305`, `meross.mss310`, `meross.mts200`, `meross.mts300`. La chaîne de repli combine
  `requires_engine` (filtre de chargement) et `match.priority` (départage à
  tier égal) : v3 priority 0, v4 priority 100, v4s priority 200 ; un profil
  skippé sur moteur trop ancien laisse le repli inférieur s'appliquer.
- **`meross.mss` / `meross.mss.optional`** : mêmes types déclarés ;
  `mss.optional` ajoute l'ability `Appliance.Control.Electricity`, porte
  `priority: 10` et `requires_engine: "<2.8"` — profil de repli pour moteurs
  anciens, skippé par le registre sur moteur ≥ 2.8 (voir constat C1 pour le
  côté broker).
- **`meross.mss425` / `meross.mss425f`** : `mss425f` (exact, tier 3) bat
  `mss425` (préfixe `mss425`, tier 2) — couvert par
  `test_profile_match.py` (`test_mss425f_exact_profile_wins_over_mss425`).
- **Fallback v4** : la variante `v4` complète sert de repli intermédiaire
  entre le legacy schéma 3 et la variante slim `v4s` (moteurs 3.1/3.2 vs
  ≥ 3.3, voir table section 4).
- Familles et membres (généré) :

- `meross.em` : `meross.em`
- `meross.garage` : `meross.garage`, `meross.garage.v4`, `meross.garage.v4s`
- `meross.hp110` : `meross.hp110`
- `meross.map100` : `meross.map100`
- `meross.mfc` : `meross.mfc`
- `meross.mod` : `meross.mod`
- `meross.mrs` : `meross.mrs`
- `meross.mrs100` : `meross.mrs100`, `meross.mrs100.v4`, `meross.mrs100.v4s`
- `meross.ms600` : `meross.ms600`
- `meross.msh300` : `meross.msh300`, `meross.msh300.v4`, `meross.msh300.v4s`
- `meross.msl` : `meross.msl`
- `meross.msl120` : `meross.msl120`
- `meross.msl610` : `meross.msl610`, `meross.msl610.v4`, `meross.msl610.v4s`
- `meross.mss` : `meross.mss`
- `meross.mss.optional` : `meross.mss.optional`
- `meross.mss110` : `meross.mss110.v4`, `meross.mss110.v4s`
- `meross.mss305` : `meross.mss305`, `meross.mss305.v4`, `meross.mss305.v4s`
- `meross.mss310` : `meross.mss310`, `meross.mss310.v4`, `meross.mss310.v4s`
- `meross.mss425` : `meross.mss425`
- `meross.mss425f` : `meross.mss425f`
- `meross.mss5` : `meross.mss5`
- `meross.msxh0` : `meross.msxh0`
- `meross.mts200` : `meross.mts200`, `meross.mts200.v4`, `meross.mts200.v4s`
- `meross.mts300` : `meross.mts300`, `meross.mts300.v4`, `meross.mts300.v4s`

### 3.4 Constats de revue

Ces constats sont consignés **tels quels** : ni corrigés, ni masqués.

- **C1 — Divergence `profile_match` / `requires_engine` (broker vs cloud)**.
  Le matching broker des API admin/tuning (`profile_match.py:37-52`,
  `match_devices`) passe **tous** les profils du catalogue à
  `match_candidates`, sans le filtre `requires_engine` appliqué par le
  registre (`registry.py:93`). Conséquence mécanique : `meross.mss.optional`
  (`requires_engine: "<2.8"`) participe au matching broker alors qu'il est
  skippé côté cloud ; le test existant `test_profile_match.py`
  (`test_optional_profile_wins_for_electricity_capable_mss`) assert d'ailleurs
  `meross.mss.optional` pour un `mss620` simulé avec Electricity. Divergence
  **préexistante**, non introduite par cette revue. Autre effet de bord :
  `match_devices` ne remonte pas le drapeau `ambiguous` de `match_candidates`.
- **C2 — Variantes v4/v4s MSS sans `select` : pas d'entité `consumption` à
  abilities larges.** `meross.energy@3` compose le groupe `electricity` avec
  `electricityx` (priority 20) et `electricity` (priority 10)
  (`energy_entity.py:83-87`) ; sans `select` dans le profil, `electricityx`
  est élu dès que les abilities le permettent, or il ne fournit pas le champ
  `consumption` (`energy_caps.py`). Constat visible mécaniquement dans la
  table des identités (section 6) : `meross.mss310.v4` et `.v4s` compilent 7
  entités (sans `consumption`) contre 8 pour `meross.mss310` (schéma 3).
  Les uids des entités communes sont **identiques** entre v3 et v4
  (ex. `sensor:power:0:power:W`). Pertinent pour le futur générique
  `meross.mss.v4s`, qui force `select: meross.cap.energy.electricity`.
- **C3 — `meross.map100`** : l'id désigne le modèle `map100` mais le type
  déclaré est `map` (préfixe) — classé « famille » par déduction.
- **C4 — `meross.mss5`** : type `mss5` fonctionnant comme préfixe ; le
  registre de validation (`docs/validation/devices.yaml`) contient un
  `MSS510X` au statut `reported` avec `profile: true`, couvert par ce
  préfixe.
- **C5 — Formulation SUPPORT vs catalogue** : `docs/SUPPORT.fr.md` indique
  « Les profils génériques de famille ne sont pas livrés » alors que
  `meross.mss` et `meross.mss.optional` sont des profils à préfixe de
  famille en schéma 3. **Interprétation (déduction)** : le propos vise les
  génériques schéma 4 de type `meross.mss.v4s` (planifié, non livré) ; à
  clarifier lors de PROF-2. Aucun changement de SUPPORT effectué ici
  (interdit par la consigne).
- **C6 — Divers (vérifiés par script)** : aucun profil ne déclare de type
  `*` (tier 1) ; aucun `mac_prefix` déclaré dans tout le catalogue ;
  `sub_type: ["*"]` uniquement sur la famille `mrs100` (v3/v4/v4s) ;
  `meross.mss110` n'a pas de variante schéma 3 (v4 et v4s seulement).

## 4. Convention de nommage `_v4` / `_v4s`

- **Signification observée (déduction de revue)** : `_v4` = variante schéma 4
  « complète » ; `_v4s` = variante schéma 4 « slim » (contrat réduit, familles
  avec contrat slim validé selon `docs/SUPPORT.fr.md`). Correspondance
  fichier ↔ id : `<base>_v4.yaml` ↔ `<base>.v4`, `<base>_v4s.yaml` ↔
  `<base>.v4s`.
- **Règle de priorité associée observée (générée depuis le catalogue)** :
  v3/legacy = 0 (absente), v4 = 100, v4s = 200 ; exception observée
  `meross.mss.optional` = 10.

| Famille | Profil v3 (priority) | Profil v4 (priority) | Profil v4s (priority) | requires_engine v4 | requires_engine v4s |
| --- | --- | --- | --- | --- | --- |
| `meross.garage` | `meross.garage` (0) | `meross.garage.v4` (100) | `meross.garage.v4s` (200) | >=3.2 | >=3.3 |
| `meross.mrs100` | `meross.mrs100` (0) | `meross.mrs100.v4` (100) | `meross.mrs100.v4s` (200) | >=3.2 | >=3.3 |
| `meross.msh300` | `meross.msh300` (0) | `meross.msh300.v4` (100) | `meross.msh300.v4s` (200) | >=3.2 | >=3.3 |
| `meross.msl610` | `meross.msl610` (0) | `meross.msl610.v4` (100) | `meross.msl610.v4s` (200) | >=3.2 | >=3.3 |
| `meross.mss110` | — | `meross.mss110.v4` (100) | `meross.mss110.v4s` (200) | >=3.1 | >=3.3 |
| `meross.mss305` | `meross.mss305` (0) | `meross.mss305.v4` (100) | `meross.mss305.v4s` (200) | >=3.1 | >=3.3 |
| `meross.mss310` | `meross.mss310` (0) | `meross.mss310.v4` (100) | `meross.mss310.v4s` (200) | >=3.1 | >=3.3 |
| `meross.mts200` | `meross.mts200` (0) | `meross.mts200.v4` (100) | `meross.mts200.v4s` (200) | >=3.2 | >=3.3 |
| `meross.mts300` | `meross.mts300` (0) | `meross.mts300.v4` (100) | `meross.mts300.v4s` (200) | >=3.2 | >=3.3 |

- **Règles proposées pour les futurs génériques (DÉDUCTION, à arbitrer en
  PROF-2)** — issues de la confrontation spec/code du cycle 1 :
  - un générique de famille à préfixes (ex. `meross.mss.v4s`, types
    `[mss, mss2, mss3]`) doit porter une `match.priority` **strictement
    supérieure à 10** pour battre `meross.mss.optional` côté broker
    (constat C1) et `meross.mss` (0), tout en restant **sous 200** par
    convention ; la valeur 100 a été analysée comme candidate ;
  - la priorité ne joue qu'à tier égal : un type exact (tier 3) bat
    toujours un préfixe (tier 2), quelle que soit la priority ;
  - pour la parité d'`unique_id` avec le schéma 3, reprendre les
    `legacy_classifiers` à l'identique (`frozen_uid` les intègre, section 6) ;
  - tout module `optional: true` exige `requires_engine: ">=3.4.0"`
    (garde compilateur `compiler_v4.py`, `_OPTIONAL_MIN_ENGINE`).
- **Interdits avant décision PROF-2** (roadmap, section « Profile review ») :
  aucun profil générique ni migration de masse avant PROF-3 ; aucune nouvelle
  convention `_v4`/`_v4s` avant PROF-1 (la présente revue) ; les profils
  livrés restent inchangés pendant les revues.

## 5. Dette de migration

- **Profils encore en schéma 3** : 23 sur 41 — `meross.em`, `meross.garage`, `meross.hp110`, `meross.map100`, `meross.mfc`, `meross.mod`, `meross.mrs`, `meross.mrs100`, `meross.ms600`, `meross.msh300`, `meross.msl`, `meross.msl120`, `meross.msl610`, `meross.mss`, `meross.mss.optional`, `meross.mss305`, `meross.mss310`, `meross.mss425`, `meross.mss425f`, `meross.mss5`, `meross.msxh0`, `meross.mts200`, `meross.mts300`.
  Tous satisfont le critère legacy déterministe (schéma 3, `payloads`, sans
  `modules`, `behavior` optionnel). Le schéma 3 reste figé jusqu'à M4
  (`docs/specs/PROFILE-SCHEMA-4.md`, §12).
- **Profils schéma 4** : 18 — `meross.garage.v4`, `meross.garage.v4s`, `meross.mrs100.v4`, `meross.mrs100.v4s`, `meross.msh300.v4`, `meross.msh300.v4s`, `meross.msl610.v4`, `meross.msl610.v4s`, `meross.mss110.v4`, `meross.mss110.v4s`, `meross.mss305.v4`, `meross.mss305.v4s`, `meross.mss310.v4`, `meross.mss310.v4s`, `meross.mts200.v4`, `meross.mts200.v4s`, `meross.mts300.v4`, `meross.mts300.v4s`.
- **Profils sans variante slim `v4s`** : `meross.em`, `meross.hp110`, `meross.map100`, `meross.mfc`, `meross.mod`, `meross.mrs`, `meross.ms600`, `meross.msl`, `meross.msl120`, `meross.mss`, `meross.mss.optional`, `meross.mss425`, `meross.mss425f`, `meross.mss5`, `meross.msxh0`. Seules les
  familles suivantes ont une variante slim : `meross.garage`, `meross.mrs100`, `meross.msh300`, `meross.msl610`, `meross.mss110`, `meross.mss305`, `meross.mss310`, `meross.mts200`, `meross.mts300`.
- **Profils conservés pour compatibilité** : `meross.mss.optional`
  (`requires_engine: "<2.8"`, moteurs anciens) ; les variantes v3 (repli
  moteurs < 3.x) ; les variantes `v4` complètes (repli moteurs 3.1/3.2 face
  aux `v4s` exigeant ≥ 3.3).
- **Cible éventuelle (DÉDUCTION, à arbitrer en PROF-2)** : décliner des
  variantes v4/v4s par famille selon la matrice obligatoire/optionnel ;
  aucune migration de masse avant PROF-3 (roadmap).

## 6. Identités figées

- **Formule** : `frozen_uid(platform, key, channel, legacy_classifiers)`
  (`models.py:10-17`) — les `legacy_classifiers` font partie de l'uid.
  Chemins de compilation : v3 `compiler.py:539`, v4 `compiler_v4.py:1308`,
  entités dérivées d'énergie `compiler.py:614` / `compiler_v4.py:1397`.
- **Table générée** des 126 entités compilées (abilities dérivées comme
  `tools/check_device_fixtures.py` — cas « large » : toutes les abilities
  requises par les capabilities schéma 4) :

| Profil | key | platform | channel | legacy_classifiers | uid |
| --- | --- | --- | --- | --- | --- |
| `meross.em` | consumption | sensor | null | — | `sensor:consumption` |
| `meross.em` | current | sensor | null | — | `sensor:current` |
| `meross.em` | power | sensor | null | — | `sensor:power` |
| `meross.em` | power_factor | sensor | null | — | `sensor:power_factor` |
| `meross.em` | voltage | sensor | null | — | `sensor:voltage` |
| `meross.garage` | door | cover | 0 | — | `cover:door:0` |
| `meross.garage.v4` | door | cover | 0 | — | `cover:door:0` |
| `meross.garage.v4s` | door | cover | 0 | — | `cover:door:0` |
| `meross.hp110` | light | light | 0 | — | `light:light:0` |
| `meross.hp110` | power | switch | 0 | — | `switch:power:0` |
| `meross.map100` | fan | fan | 0 | — | `fan:fan:0` |
| `meross.map100` | filter | sensor | 0 | — | `sensor:filter:0` |
| `meross.mfc` | fan | fan | 0 | — | `fan:fan:0` |
| `meross.mod` | light | light | 0 | — | `light:light:0` |
| `meross.mod` | spray | humidifier | 0 | — | `humidifier:spray:0` |
| `meross.mrs` | cover | cover | 0 | — | `cover:cover:0` |
| `meross.mrs100` | backlight | switch | 0 | — | `switch:backlight:0` |
| `meross.mrs100` | backlight_level | number | 0 | — | `number:backlight_level:0` |
| `meross.mrs100` | close_duration | number | 0 | close_timer | `number:close_duration:0:close_timer` |
| `meross.mrs100` | cover | cover | 0 | — | `cover:cover:0` |
| `meross.mrs100` | open_duration | number | 0 | open_timer | `number:open_duration:0:open_timer` |
| `meross.mrs100` | position | number | 0 | position | `number:position:0:position` |
| `meross.mrs100` | start_calibration | button | 0 | calibrate | `button:start_calibration:0:calibrate` |
| `meross.mrs100.v4` | backlight | switch | 0 | — | `switch:backlight:0` |
| `meross.mrs100.v4` | backlight_level | number | 0 | — | `number:backlight_level:0` |
| `meross.mrs100.v4` | close_duration | number | 0 | close_timer | `number:close_duration:0:close_timer` |
| `meross.mrs100.v4` | cover | cover | 0 | — | `cover:cover:0` |
| `meross.mrs100.v4` | open_duration | number | 0 | open_timer | `number:open_duration:0:open_timer` |
| `meross.mrs100.v4` | position | number | 0 | position | `number:position:0:position` |
| `meross.mrs100.v4` | start_calibration | button | 0 | calibrate | `button:start_calibration:0:calibrate` |
| `meross.mrs100.v4s` | backlight | switch | 0 | — | `switch:backlight:0` |
| `meross.mrs100.v4s` | backlight_level | number | 0 | — | `number:backlight_level:0` |
| `meross.mrs100.v4s` | close_duration | number | 0 | close_timer | `number:close_duration:0:close_timer` |
| `meross.mrs100.v4s` | cover | cover | 0 | — | `cover:cover:0` |
| `meross.mrs100.v4s` | open_duration | number | 0 | open_timer | `number:open_duration:0:open_timer` |
| `meross.mrs100.v4s` | position | number | 0 | position | `number:position:0:position` |
| `meross.mrs100.v4s` | start_calibration | button | 0 | calibrate | `button:start_calibration:0:calibrate` |
| `meross.ms600` | distance | sensor | 0 | — | `sensor:distance:0` |
| `meross.ms600` | illuminance | sensor | 0 | — | `sensor:illuminance:0` |
| `meross.ms600` | presence | sensor | 0 | — | `sensor:presence:0` |
| `meross.msh300` | online | binary_sensor | null | — | `binary_sensor:online` |
| `meross.msh300.v4` | online | binary_sensor | null | — | `binary_sensor:online` |
| `meross.msh300.v4s` | online | binary_sensor | null | — | `binary_sensor:online` |
| `meross.msl` | light | light | 0 | — | `light:light:0` |
| `meross.msl120` | light | light | 0 | — | `light:light:0` |
| `meross.msl610` | light | light | 0 | — | `light:light:0` |
| `meross.msl610.v4` | light | light | 0 | — | `light:light:0` |
| `meross.msl610.v4s` | light | light | 0 | — | `light:light:0` |
| `meross.mss` | consumption | sensor | 0 | consumption, kWh | `sensor:consumption:0:consumption:kWh` |
| `meross.mss` | current | sensor | 0 | current, A | `sensor:current:0:current:A` |
| `meross.mss` | energy_hour | sensor | null | energy_hour | `sensor:energy_hour:0:energy_hour` |
| `meross.mss` | energy_today | sensor | null | energy_today | `sensor:energy_today:0:energy_today` |
| `meross.mss` | energy_total | sensor | null | energy_total | `sensor:energy_total:0:energy_total` |
| `meross.mss` | power | sensor | 0 | power, W | `sensor:power:0:power:W` |
| `meross.mss` | switch | switch | 0 | — | `switch:switch:0` |
| `meross.mss` | voltage | sensor | 0 | voltage, V | `sensor:voltage:0:voltage:V` |
| `meross.mss110.v4` | switch | switch | 0 | — | `switch:switch:0` |
| `meross.mss110.v4s` | switch | switch | 0 | — | `switch:switch:0` |
| `meross.mss305` | current | sensor | 0 | current, A | `sensor:current:0:current:A` |
| `meross.mss305` | energy_hour | sensor | 0 | energy_hour | `sensor:energy_hour:0:energy_hour` |
| `meross.mss305` | energy_today | sensor | 0 | energy_today | `sensor:energy_today:0:energy_today` |
| `meross.mss305` | energy_total | sensor | 0 | energy_total | `sensor:energy_total:0:energy_total` |
| `meross.mss305` | power | sensor | 0 | power, W | `sensor:power:0:power:W` |
| `meross.mss305` | switch | switch | 0 | — | `switch:switch:0` |
| `meross.mss305` | voltage | sensor | 0 | voltage, V | `sensor:voltage:0:voltage:V` |
| `meross.mss305.v4` | current | sensor | 0 | current, A | `sensor:current:0:current:A` |
| `meross.mss305.v4` | energy_hour | sensor | 0 | energy_hour | `sensor:energy_hour:0:energy_hour` |
| `meross.mss305.v4` | energy_today | sensor | 0 | energy_today | `sensor:energy_today:0:energy_today` |
| `meross.mss305.v4` | energy_total | sensor | 0 | energy_total | `sensor:energy_total:0:energy_total` |
| `meross.mss305.v4` | power | sensor | 0 | power, W | `sensor:power:0:power:W` |
| `meross.mss305.v4` | switch | switch | 0 | — | `switch:switch:0` |
| `meross.mss305.v4` | voltage | sensor | 0 | voltage, V | `sensor:voltage:0:voltage:V` |
| `meross.mss305.v4s` | current | sensor | 0 | current, A | `sensor:current:0:current:A` |
| `meross.mss305.v4s` | energy_hour | sensor | 0 | energy_hour | `sensor:energy_hour:0:energy_hour` |
| `meross.mss305.v4s` | energy_today | sensor | 0 | energy_today | `sensor:energy_today:0:energy_today` |
| `meross.mss305.v4s` | energy_total | sensor | 0 | energy_total | `sensor:energy_total:0:energy_total` |
| `meross.mss305.v4s` | power | sensor | 0 | power, W | `sensor:power:0:power:W` |
| `meross.mss305.v4s` | switch | switch | 0 | — | `switch:switch:0` |
| `meross.mss305.v4s` | voltage | sensor | 0 | voltage, V | `sensor:voltage:0:voltage:V` |
| `meross.mss310` | consumption | sensor | 0 | consumption, kWh | `sensor:consumption:0:consumption:kWh` |
| `meross.mss310` | current | sensor | 0 | current, A | `sensor:current:0:current:A` |
| `meross.mss310` | energy_hour | sensor | 0 | energy_hour | `sensor:energy_hour:0:energy_hour` |
| `meross.mss310` | energy_today | sensor | 0 | energy_today | `sensor:energy_today:0:energy_today` |
| `meross.mss310` | energy_total | sensor | 0 | energy_total | `sensor:energy_total:0:energy_total` |
| `meross.mss310` | power | sensor | 0 | power, W | `sensor:power:0:power:W` |
| `meross.mss310` | switch | switch | 0 | — | `switch:switch:0` |
| `meross.mss310` | voltage | sensor | 0 | voltage, V | `sensor:voltage:0:voltage:V` |
| `meross.mss310.v4` | current | sensor | 0 | current, A | `sensor:current:0:current:A` |
| `meross.mss310.v4` | energy_hour | sensor | 0 | energy_hour | `sensor:energy_hour:0:energy_hour` |
| `meross.mss310.v4` | energy_today | sensor | 0 | energy_today | `sensor:energy_today:0:energy_today` |
| `meross.mss310.v4` | energy_total | sensor | 0 | energy_total | `sensor:energy_total:0:energy_total` |
| `meross.mss310.v4` | power | sensor | 0 | power, W | `sensor:power:0:power:W` |
| `meross.mss310.v4` | switch | switch | 0 | — | `switch:switch:0` |
| `meross.mss310.v4` | voltage | sensor | 0 | voltage, V | `sensor:voltage:0:voltage:V` |
| `meross.mss310.v4s` | current | sensor | 0 | current, A | `sensor:current:0:current:A` |
| `meross.mss310.v4s` | energy_hour | sensor | 0 | energy_hour | `sensor:energy_hour:0:energy_hour` |
| `meross.mss310.v4s` | energy_today | sensor | 0 | energy_today | `sensor:energy_today:0:energy_today` |
| `meross.mss310.v4s` | energy_total | sensor | 0 | energy_total | `sensor:energy_total:0:energy_total` |
| `meross.mss310.v4s` | power | sensor | 0 | power, W | `sensor:power:0:power:W` |
| `meross.mss310.v4s` | switch | switch | 0 | — | `switch:switch:0` |
| `meross.mss310.v4s` | voltage | sensor | 0 | voltage, V | `sensor:voltage:0:voltage:V` |
| `meross.mss425` | outlet | switch | null | — | `switch:outlet` |
| `meross.mss425f` | outlet_1 | switch | 0 | — | `switch:outlet_1:0` |
| `meross.mss425f` | outlet_2 | switch | 1 | — | `switch:outlet_2:1` |
| `meross.mss425f` | outlet_3 | switch | 2 | — | `switch:outlet_3:2` |
| `meross.mss425f` | outlet_4 | switch | 3 | — | `switch:outlet_4:3` |
| `meross.mss425f` | outlet_5 | switch | 4 | — | `switch:outlet_5:4` |
| `meross.mss425f` | outlet_6 | switch | 5 | — | `switch:outlet_6:5` |
| `meross.mss5` | light | light | 0 | — | `light:light:0` |
| `meross.mss.optional` | consumption | sensor | 0 | consumption, kWh | `sensor:consumption:0:consumption:kWh` |
| `meross.mss.optional` | current | sensor | 0 | current, A | `sensor:current:0:current:A` |
| `meross.mss.optional` | energy_hour | sensor | 0 | energy_hour | `sensor:energy_hour:0:energy_hour` |
| `meross.mss.optional` | energy_today | sensor | 0 | energy_today | `sensor:energy_today:0:energy_today` |
| `meross.mss.optional` | energy_total | sensor | 0 | energy_total | `sensor:energy_total:0:energy_total` |
| `meross.mss.optional` | power | sensor | 0 | power, W | `sensor:power:0:power:W` |
| `meross.mss.optional` | switch | switch | 0 | — | `switch:switch:0` |
| `meross.mss.optional` | voltage | sensor | 0 | voltage, V | `sensor:voltage:0:voltage:V` |
| `meross.msxh0` | light | light | 0 | — | `light:light:0` |
| `meross.msxh0` | spray | switch | 0 | — | `switch:spray:0` |
| `meross.msxh0` | spray_mode | number | 0 | — | `number:spray_mode:0` |
| `meross.mts200` | climate | climate | 0 | — | `climate:climate:0` |
| `meross.mts200.v4` | climate | climate | 0 | — | `climate:climate:0` |
| `meross.mts200.v4s` | climate | climate | 0 | — | `climate:climate:0` |
| `meross.mts300` | climate | climate | 0 | — | `climate:climate:0` |
| `meross.mts300.v4` | climate | climate | 0 | — | `climate:climate:0` |
| `meross.mts300.v4s` | climate | climate | 0 | — | `climate:climate:0` |

- **Migrations v3 → v4 déjà réalisées** (tests de parité existants) : dans
  `test_profile_engine_mss_migration.py`, `mss310.yaml` ↔ `mss310_v4.yaml`
  (l. 37), `mss305.yaml` ↔ `mss305_v4.yaml` (l. 43), `mss.yaml` ↔
  `mss110_v4.yaml` sans énergie (l. 49), générique inline `meross.mss.v4s`
  vs `mss.yaml` (l. 57, fixture inline — ne lit pas un YAML livré) ; dans
  `test_profile_engine_m3_migration.py` (l. 12-23), la parité v3 → v4 de six
  familles M3 : `msl610`, `mrs100`, `mts200`, `mts300`, `garage`, `msh300`.
- **Écart documenté (cas précis)** : en v3, les entités dérivées d'énergie
  sont au `channel` 0 pour les profils à énergie déclarée (`meross.mss305`,
  `meross.mss310`, `meross.mss.optional`, cf. table des identités) ;
  `channel = null` en v3 ne vaut que pour `meross.mss` (behavior
  `meross.energy` v1 de `mss.yaml`). L'écart accepté le 2026-12-19 porte sur
  ce cas précis (mss.yaml v1 contre le générique v4), pas sur l'ensemble du
  schéma 3 (`test_profile_engine_mss_migration.py:104`) ; en v4, les dérivées
  conservent le canal de la source (`channel = 0`).
- **Constat de parité (généré)** : les uids des entités communes sont
  identiques entre variantes v3 et v4 d'une même famille (voir table
  ci-dessus, ex. `sensor:power:0:power:W` pour `meross.mss310`,
  `meross.mss310.v4` et `meross.mss310.v4s`).

## 7. Recoupement

- **Passage 40 → 41 profils** : `mss425f.yaml` ajouté le 2026-12-18
  (commit `39d30a0` « feat: add MSS425f device profile »). La roadmap
  mentionnait un inventaire de 40 profils ; la PR #311 (2026-12-19) l'a
  corrigé à 41 (MSS425f inclus). `README.md`/`README.fr.md` et les tables
  générées de `docs/SUPPORT*.md` affichent 41 — cohérent avec le catalogue
  réel. Les mentions « 40 profils » restantes dans
  `docs/design/M3.2-SPEC-ALIGNMENT.md` (l. 163, 209) appartiennent à un
  document historique de jalon M3.2 : ce ne sont pas des affirmations
  courantes.
- **État des validations matérielles** (`docs/validation/devices.yaml`,
  `last_verified: 2026-12-19`, **non modifié** par cette revue) :
  6 appareils `validated` (MRS100, MSS110, MSL610, MSXH0, MSS305, MSS425f) ;
  1 `in_progress` (MSS310, issue 199) ; 2 `reported` (MSS510X, MSG100,
  2026-12-04) ; 1 entrée générique `other` `untested`. **MSS620 est absent
  du registre** : aucun appareil non validé n'est déclaré supporté par cette
  revue.

## 8. Vérification et limites

- Les tableaux des sections 1, 3.2 et 6 sont **générés par script** depuis
  le catalogue réel (jamais recopiés à la main), puis **revérifiés par
  script** : relecture des tableaux du présent document et comparaison
  cellule par cellule avec le catalogue et avec une recompilation moteur.
  Le résultat est consigné dans le corps de la PR.
- **Limites** : la classification « exact / famille » (colonne « Class. » et
  section 3.2) est une déduction de revue, pas une donnée du catalogue ; les
  règles pour futurs génériques (section 4) et la cible de migration
  (section 5) sont des propositions en attente d'arbitrage PROF-2 ; cette
  revue ne vaut aucune validation matérielle nouvelle ; le script
  générateur/vérificateur est hors dépôt (aucun fichier d'outillage ajouté).
