# Spécification — schéma de profil 4

- **Statut** : normatif à partir du moteur 3.0 ; modules optionnels spécifiés
  le 2026-12-19, implémentation moteur 3.4.0 ; admission des exceptions et
  grammaire firmware précisées en moteur **3.5.0** (D2-A, 2027-01-02).
- **Remplace** : le schéma 3 pour les nouveaux profils. Le schéma 3 reste
  compilable en mode legacy jusqu’à M4.
- **Schéma JSON** : [`docs/schemas/profile-v4.schema.json`](../schemas/profile-v4.schema.json).
- **Décisions** : [ADR 003](../architecture/ADR-003-capability-modules.md),
  [ADR 004](../architecture/ADR-004-schema4-compatibility.md).

## 1. Principe

Un profil schéma 4 est **déclaratif** :

- il décrit le matching ;
- il possède l’identité des entités ;
- il déclare les modules et leurs options ;
- il peut déclarer des exceptions signées ;
- il ne contient ni code, ni secret, ni commande shell.

Le comportement d’une entité vient d’un **entity module**. Les champs et
commandes viennent de **capabilities**. Une capability ne crée jamais d’entité.

## 2. Structure minimale

```yaml
schema_version: 4

profile:
  id: meross.mss310
  version: "2026.12.1"
  requires_engine: ">=3.0"
  description: "Prise MSS310 : switch et mesures."

match:
  kind: device
  type: [mss310]

entities:
  - key: switch
    platform: switch
    channel: 0
    legacy_classifiers: []

modules:
  - name: meross.toggle
    version: "2"
    options:
      entity: switch
      capabilities:
        onoff:
          select: meross.cap.onoff.togglex
          payload_shape: object
```

Un profil schéma 4 **doit** porter `requires_engine: ">=3.0"`. Sans cette
garde, le moteur 2.8 le compile partiellement en ignorant `modules`.

## 3. Bloc `profile`

| Champ             | Obligatoire | Règle                      |
| ----------------- | ----------- | -------------------------- |
| `id`              | oui         | identifiant stable, unique |
| `version`         | oui         | version du profil          |
| `requires_engine` | oui         | doit satisfaire `>=3.0`    |
| `description`     | non         | texte court                |

`behavior` est interdit en schéma 4.

## 4. Bloc `match`

Même sémantique que le schéma 3 :

```yaml
match:
  kind: device # device | hub | any
  type: [mss310]
  sub_type: ["*"]
  mac_prefix: []
  abilities:
    all: [Appliance.Control.ToggleX]
    any: []
    none: []
```

Le matching ne déclenche pas l’activation d’une capability : il choisit le
profil. L’activation est ensuite filtrée par abilities et exceptions.

Note de décision (PROF-2, 2026-12-20) : il n’existe pas, et il n’est pas
prévu, de critère firmware, matériel ou modèle supplémentaire dans `match` ;
le matching par `type` existant reste inchangé. Les particularités
matériel/firmware passent par des profils exacts ou des exceptions signées
(`abilities.add` avec preuve). Cette décision ne se rouvre que sur cas réel
prouvé, via une décision explicite.

## 5. Bloc `entities`

`entities` porte **l’identité et les métadonnées**, pas le comportement.

```yaml
entities:
  - key: light
    platform: light
    channel: 0
    legacy_classifiers: []
    name: "Light"
```

| Champ                                            | Obligatoire  | Rôle                             |
| ------------------------------------------------ | ------------ | -------------------------------- |
| `key`                                            | oui          | clé stable dans le profil        |
| `platform`                                       | oui          | plateforme HA                    |
| `channel`                                        | oui (device) | canal HA                         |
| `legacy_classifiers`                             | non          | identifiant historique           |
| `name`                                           | non          | nom HA                           |
| `device_class`                                   | non          | classe HA                        |
| `entity_category`                                | non          | `config`, `diagnostic`           |
| `unit`, `min_value`, `max_value`, `step`, `mode` | non          | métadonnées                      |
| `capabilities`                                   | non          | plateformes complexes            |
| `raw`                                            | non          | entité de transition sans module |

Règles :

- toute entité HA doit avoir une identité déclarée ;
- une entité sans module propriétaire est une erreur, sauf `raw: true` ;
- deux entités ne peuvent pas partager la même clé ;
- `key`, `platform`, `channel` et `legacy_classifiers` sont figés ;
- le nom du module et de la capability n’entrent jamais dans `unique_id`.

### Entité brute

```yaml
entities:
  - key: legacy_switch
    platform: switch
    channel: 0
    raw: true
    state: { ... }
    commands: { ... }
```

`raw` est un mécanisme de transition. Il est interdit si un module fournit la
même clé. Sa suppression suit la politique de dépréciation.

## 6. Bloc `modules`

```yaml
modules:
  - name: meross.energy
    version: "3"
    options:
      entities:
        power: power
      capabilities:
        electricityx:
          select: meross.cap.energy.electricityx
          options:
            voltage_scale: 0.001
    quirks:
      - name: energy_persistence
        params: {}
```

| Champ     | Obligatoire | Rôle                           |
| --------- | ----------- | ------------------------------ |
| `name`    | oui         | module du registre             |
| `version` | oui         | version compatible             |
| `options` | non         | options validées par le module |
| `quirks`  | non         | quirks autorisés par le module |

### Options de capability

```yaml
capabilities:
  electricityx:
    select: meross.cap.energy.electricityx
    enabled: true
    priority: 20
    options:
      voltage_scale: 0.001
```

- `select` force le candidat et gagne sur la priorité ;
- `enabled: false` retire le candidat ;
- `priority` change le classement automatique ;
- `options` est validé par le schéma de la capability ;
- `select` doit appartenir au groupe déclaré par le module ;
- une option inconnue est une erreur.

### Priorité et égalité

- `priority` est un entier ; plus haut = prioritaire ;
- une égalité de priorité est une erreur de compilation ;
- `select` est le mécanisme d’imposition explicite ;
- un profil ne peut pas sélectionner une capability que le module ne compose
  pas.

## 7. Modules optionnels

### Principe

Un profil schéma 4 peut déclarer un **module optionnel**. L’optionnalité vit
dans la **déclaration du module dans le profil**, jamais dans la définition du
module : `meross.energy@3` reste inchangé, pas de version `@4`, pas de
changement de manifeste ni d’empreinte de module. Les profils exacts existants
conservent la sémantique stricte actuelle ; seul le profil qui déclare
`optional` change de comportement.

Un module optionnel est **tout ou rien** : actif, il fournit l’intégralité de
son contrat (toutes ses entités attendues, erreurs bloquantes conservées) ;
inactif, il est entièrement absent du profil compilé.

### Déclaration

```yaml
modules:
  - name: meross.energy
    version: "3"
    optional: true
    options:
      source: power
```

- `optional` est une clé de l’entrée module, au même niveau que `name`,
  `version`, `options` et `quirks` ;
- c’est un booléen strict (`true` / `false`), de valeur par défaut `false`
  (comportement actuel) ;
- il est refusé avec une erreur de compilation explicite pour un module hors
  périmètre v1 (voir **Périmètre v1** ci-dessous).

### Règle d’activation

| État des abilities                                                     | Module optionnel |
| ---------------------------------------------------------------------- | ---------------- |
| Abilities connues, tous les groupes composés sélectionnent un candidat | actif            |
| Abilities connues, au moins un groupe composé sans candidat            | inactif          |
| Abilities inconnues (`abilities=None`) — compilation (lint, aperçu, fixtures et certains chemins tuning broker), pas un fallback runtime | actif |

- chaque groupe composé (`CapabilityGroup`) doit sélectionner un candidat via
  la sélection existante (`_module_capabilities` / `_candidate_capability`) :
  **tous** les groupes, pas au moins un ; les compositions nues (candidat hors
  groupe) sont traitées comme des groupes implicites ;
- le mécanisme reste piloté par le fait set effectif : lorsque les abilities
  sont connues, les candidats sont filtrés par `requires_abilities` sur le
  **fait set effectif après exceptions signées** (groupe `electricity` :
  `Appliance.Control.Electricity` / `ElectricityX`), par les vetos
  `ignored_namespaces` / `ignored_abilities` et par `observed_caps`. Depuis
  D2-A, `observed_caps` est alimenté uniquement par un `namespaces.observe`
  valide et matché, portant un `activate` textuel hors namespace ignoré ;
  les records `abilities.add` / `ignore`, même avec `activate`, n’en sont plus
  une source. Le module optionnel est actif selon le résultat de cette
  sélection, pas selon une condition universelle de présence des abilities
  initiales ;
- `enabled: false` sur le seul candidat d’un groupe rend le groupe sans
  sélection, donc le module inactif ; ce comportement est documenté ;
- **les erreurs de configuration restent bloquantes lorsque leur contrôle est
  effectivement atteint, même si le module optionnel est déjà ou devient
  inactif** : `select` inconnu, égalité de priorité, options invalides ou quirk
  malformé selon le chemin ; namespace ignoré requis et ability explicitement
  ignorée requise pour toute candidate évaluée. Une candidate refusée à
  l’admission ne reçoit pas les contrôles suivants. Une simple absence sans
  ignore explicite reste silencieuse ; une candidate non résolue, exclue par
  `enabled` / `select` ou non atteinte par un early return ne reçoit aucune
  évaluation ajoutée. Dans le chemin groupé, l’admission précède la validation
  des options ; les différences des compositions directes sur les options,
  priorités et early returns restent un suivi ouvert.

Justification du cas « abilities inconnues » : cohérence avec la sélection
optimiste des capabilities pour que le lint valide le contrat complet du module.
Ce choix est une **sémantique de compilation**, pas une autorisation de fallback
runtime. Le describe cloud est propriétaire du fait runtime de référence ; la
persistance broker de `System.Ability` est une observation distincte avec ses
consommateurs matching actuels. Lint/aperçu/fixtures et plusieurs chemins tuning
broker peuvent toutefois appeler le compilateur sans abilities, donc avec `None`.
Ces appels ne prouvent pas que les abilities de l’appareil sont connues et ne
suppriment pas les consommateurs matching existants.

Note d’implémentation actuelle : `ProfileCompiler.compile` conserve `None` et
utilise une clé de cache distincte de celle de `[]`. `abilities_unknown` vaut
`abilities is None`. Dans le compilateur legacy, `None` et `[]` filtrent avec un
ensemble de faits vide, mais seul `None` renseigne le flag unknown ; les
`requires` legacy restent appliqués. En schéma 4, `None` court-circuite les
filtres d’admission basés sur `observed_caps` et/ou `requires_abilities` dans
`_candidate_capability`, `_module_capabilities` et `_select_capability`, y
compris le veto `abilities.ignore` basé sur `requires_abilities`. Il ne
court-circuite ni les vetos `ignored_namespaces` ni les `requires` legacy sur
l’effectif. Les contrôles de sélection, options et priorités peuvent encore
différer entre chemins direct et groupé. Cette divergence v3/v4 doit être
couverte par les tests de parité concernés ; elle ne crée pas un état
`abilities_partial` et ne devient pas un `allow_unknown_abilities` implicite.

Abilities non consommées (statu quo, décision PROF-2 du 2026-12-20) : les
abilities annoncées par l’appareil et non consommées par le profil sont
ignorées en silence ; aucune clé déclarative dédiée n’existe dans le profil
(les exceptions signées, dont `abilities.ignore`, restent l’outil des quirks
modèle) ; la détection des lacunes repose sur l’observation terrain et la
capture MQTT.

### Module inactif

- les identités déclarées pour ses entités sont **réservées et consommées
  sans être compilées** : pas d’erreur `missing entity identity`, pas
  d’erreur `unowned identity` en fin de compilation ;
- collisions : identité réservée contre entité compilée, ou deux identités
  réservées par deux modules optionnels inactifs → erreur de compilation ;
- le module est **absent** de `compiled.modules` et de `module_behaviors` ;
  son runtime n’est pas enregistré. Les fingerprints du moteur sont ceux des
  registres de modules et de capabilities, indépendants des profils : ils ne
  changent pas, conformément au principe ci-dessus ;
- le bloc d’énergie dérivée (`energy_total`, `energy_today`, `energy_hour`)
  n’est **pas créé** (`compiled.energy` absent) ; il suit l’activité du module
  au lieu d’exiger `source` inconditionnellement ;
- les quirks valides ne sont pas appliqués (validation inchangée, application
  skippée).

### Module actif

Sémantique strictement inchangée : identités exigées (erreur
`missing entity identity`), erreurs `capability group … is not selected`
conservées, collisions détectées. Pour `meross.energy@3`, les quatre entités
`power`, `voltage`, `current` et `consumption` sont attendues ; `consumption`
reste optionnelle au niveau entité (champ absent de la capability sélectionnée).

### Interactions avec les exceptions

- `exceptions.activate` ciblant une entité d’un module inactif est une
  **erreur** (il ne doit pas retomber sur le cas silencieux « optional entity
  absent ») ; `_apply_module_activations` doit connaître l’état d’activité du
  module ;
- `exceptions.abilities.add` (preuve requise) s’applique avant la boucle des
  modules et peut **activer** un module optionnel : c’est l’outil des quirks
  modèle. Même lorsque le module est déjà actif en mode abilities inconnues,
  l’ajout modifie `effective_abilities` et le record d’exception, tandis que le
  brut caller reste figé avant exceptions.

### Admission D2-A — moteur 3.5.0

- `ignored_abilities` contient les cibles de tous les `abilities.ignore`
  matchés, présentes ou non dans le brut ; l’ordre `add` puis `ignore` est
  conservé. Pour une capability résolue effectivement évaluée, l’admission
  applique : veto d’un namespace ignoré requis avec erreur, y compris en
  `unknown` ; acceptation optimiste en `unknown` ; veto d’une ability requise
  explicitement ignorée avec erreur lorsque les abilities sont connues ;
  acceptation d’une capability observée ; sinon acceptation si toutes les
  `requires_abilities` sont effectives ;
- les catégories stables sont
  `"<capability>: ignored namespace '<namespace>' is required"` et
  `"<capability>: explicitly ignored ability '<ability>' is required"`.
  L’erreur ability-ignore vaut pour toute candidate évaluée, même non gagnante
  ou dans un module optionnel déjà/devient inactif. Les early returns sont
  inchangés et aucune passe exhaustive n’est ajoutée : les candidates
  effectivement évaluées et `compiled.errors` peuvent donc différer selon les
  formes et les ordres. Seul le prédicat d’admission direct/groupé est unifié ;
- D2-A ne change ni le matching, ni `_apply_module_activations()`, ni les
  politiques cloud/broker face à `compiled.errors`. Restent ouverts : records
  V2 D2-B et alignement `ACT-03-R2`, durcissement JSON/redaction D4, rejet
  technique des `subdevices[].exceptions`, arbitrage produit `unknown` ×
  `abilities.ignore`, options/priorités des compositions directes et
  agrégation des erreurs/early returns. Aucun nouvel usage production de
  `activate:` n’est autorisé par D2-A.

`exception.applied` commence comme résultat du filtrage firmware. Pour les
enregistrements `activate` de module traités par `_apply_module_activations()`,
les activations de capabilities sont ignorées et une validation ultérieure du
module ou des entités peut passer `applied` à `False`. Cette valeur ne prouve ni
support matériel ni activation effective.

Preuve D6 cloud livrée par
[#235](https://github.com/mazkagaz/meross-local-cloud/pull/235) dans le
périmètre **O3 amendé** : la chaîne `async_start` → describe → matching →
compilation → `RuntimeContext`/ready → `async_add_entities` → diagnostics est
couverte end-to-end. Empty/missing/invalid matched conservent brut, effectif et
`abilities_unknown` visibles ; timeout/describe_error ne crée ni runtime, ni
entité HA, ni `profile`. Cette preuve de visibilité ne change pas le matching
broker et n’exporte pas le brut d’un descripteur non matché, toujours différé
pour un cadrage sécurité/spécification séparé. Les exceptions ne deviennent pas
un substitut à `allow_unknown_abilities`, qui reste différé.

### Garde de compatibilité — modules optionnels 3.4.0

- `ENGINE_VERSION` passe de 3.3.0 à **3.4.0** pour les modules optionnels ;
  D2-A porte ensuite le moteur de **3.4.0 à 3.5.0** sans changer cette garde ;
- tout profil utilisant `optional` porte `requires_engine: ">=3.4.0"` ; les
  moteurs 3.3 rejettent le profil au contrôle `requires_engine` existant ;
- **validation explicite de `optional` dans `compile_profile_v4`** : le
  compilateur actuel ignore les clés inconnues d’une entrée module (seul le
  lint JSON les rejette) ; la clé doit être vérifiée (booléen, périmètre du
  module) côté compilateur ;
- les schémas sont mis à jour des deux côtés (`device_profiles/schema_v4.json`
  et `docs/schemas/profile-v4.schema.json`), puis le moteur broker/cloud est
  synchronisé et le pin mis à jour.

### Périmètre v1

Deux niveaux distincts (décision PROF-2 du 2026-12-20) :

- **mécanisme d’admission** (`_module_supports_optional`, `compiler_v4.py`) :
  module sans builder dont au moins un template porte
  state/movement/commands (chemin `_compile_bound_entity`). Remplissent le
  critère : `meross.toggle@3`, `meross.energy@3`, `meross.light@3`,
  `meross.cover@3`, `meross.garage@3`, `meross.hub@3`,
  `meross.thermostat@3`. Sont refusés les chemins builder (`_build_module` :
  les versions `@2` avec builder — light, cover, thermostat, garage, hub) et
  le chemin mono-capability legacy (`_select_capability`, dont
  `meross.toggle@2` et `meross.energy@2`, sans builder ni template lié) :
  erreur « optional is not supported for this module » ; le contrat
  d’activation des modules à builder reste reporté jusqu’à un cas réel qui
  l’exige.
- **périmètre v1 de gouvernance (usage)** : `meross.toggle@3` et
  `meross.energy@3` uniquement. La description des schémas JSON (« v1 scope:
  template-bound modules only (meross.toggle@3, meross.energy@3) », présente
  à l’identique dans `device_profiles/schema_v4.json` et
  `docs/schemas/profile-v4.schema.json`) se lit comme ce périmètre d’usage et
  **reste exacte** ; les schémas ne sont pas modifiés ici — une mise à jour
  éventuelle de leurs descriptions voyagera dans une PR moteur/profils
  ultérieure.

### Cas d’usage : profil générique `mss.v4s`

```yaml
schema_version: 4
profile:
  id: meross.mss.v4s
  version: "2026.12.0"
  requires_engine: ">=3.4.0"
  description: "Famille MSS : switch ToggleX PUSH-only, énergie optionnelle."
match:
  kind: device
  type: [mss, mss2, mss3] # match préfixe familles
  # Convention de priorité (priorités existantes inchangées) : schéma 3 = 0
  # par défaut (10 pour meross.mss.optional), v4 = 100, v4s = 200. À tier
  # égal, la priorité départage (200 bat 10 et 0) ; les profils exacts
  # gagnent par tier, indépendamment de la priorité.
  priority: 200
  abilities:
    all: [Appliance.Control.ToggleX]
entities:
  - key: switch
    platform: switch
    channel: 0
  - key: power
    platform: sensor
    channel: 0
    legacy_classifiers: [power, W]
  - key: voltage
    platform: sensor
    channel: 0
    legacy_classifiers: [voltage, V]
  - key: current
    platform: sensor
    channel: 0
    legacy_classifiers: [current, A]
  - key: consumption
    platform: sensor
    channel: 0
    legacy_classifiers: [consumption, kWh]
modules:
  - name: meross.toggle
    version: "3"
    options:
      entity: switch
      capabilities:
        onoff:
          select: meross.cap.onoff.togglex
          options:
            payload_shape: object
  - name: meross.energy
    version: "3"
    optional: true
    options:
      source: power
      capabilities:
        electricity:
          select: meross.cap.energy.electricity
```

- couvre les types MSS sans profil exact (MSS620 et suivants) ; les profils
  exacts validés (`mss110_v4s`, `mss305_v4s`, `mss310_v4s`, `mss425f`) restent
  prioritaires par le matching ;
- le standard ToggleX PUSH-only / payload objet reste le contrat commun de la
  famille ;
- les quatre identités énergie sont déclarées (parité avec `mss.yaml`) ; le
  module optionnel les compile ou les réserve selon la déclaration d’ability
  de l’appareil ;
- le profil force `select: meross.cap.energy.electricity` : parité stricte
  avec `mss.yaml` ; `meross.cap.energy.electricityx` (priorité supérieure,
  consommé aujourd’hui par la famille EM) est hors périmètre MSS ; un appareil
  MSS exposant `ElectricityX` passera par un profil exact ou une exception
  signée, pas par le générique.

### Parité et tests

Parité exigée avec le schéma 3 (`mss.yaml`, `mss_optional.yaml`) :

- présence/absence de `Appliance.Control.Electricity` : mêmes entités, mêmes
  `unique_id` ;
- candidats énergie : le générique force
  `select: meross.cap.energy.electricity` ; `electricityx` (priorité
  supérieure dans le module) ne doit pas pouvoir être sélectionné par un
  profil MSS générique sans décision explicite ;
- `consumption` absent de la trame : entité présente, pas de donnée
  (comportement inchangé) ;
- entités dérivées `energy_total` / `energy_today` / `energy_hour` présentes
  si et seulement si le module énergie est actif ;
- aucune régression des profils exacts ni du legacy `mss425` / `msp844`.

Tests au menu :

- `test_profile_engine_compiler_v4.py` : actif/inactif, abilities inconnues,
  `enabled: false`, `select`, égalités de priorité, exceptions `activate` et
  `abilities.add`, identités réservées et collisions ;
- chemin `ProfileCompiler` : `None` transmis au travers, distinct d’un
  ensemble d’abilities vide (clé de cache comprise) ;
- `test_profile_engine_energy_entity.py` : module `meross.energy@3` inchangé ;
- `test_profile_engine_parity.py` : parité schéma 3 / schéma 4 pour le
  générique MSS ;
- tests lint : `schema_v4.json`, clés d’entrée module ;
- tests runtime/docker : énergie absente, bloc dérivé absent ;
- goldens broker/cloud et parité du pin.

Mécanismes réels identifiés au cycle 1 (à couvrir par ces tests) :

- fixtures `tests/fixtures/devices/` : 41 entrées aujourd’hui, une par profil
  du catalogue (correspondance 1:1) ; l’ajout de `mss.v4s` porte le catalogue
  à 42 profils et exige une 42e fixture ;
- compteurs de profils : `test_profiles.py` et `test_http_api.py` assertent
  41 profils ; ils passent à 42 avec `mss.v4s` ;
- `SUPPORT` régénéré (`tools/generate_support.py`) : la table des profils y
  gagne une ligne ;
- pas de signature par profil : le catalogue est signé par payload/révision
  (`profile_signing.py`) ; pas de régénération de manifeste —
  `engine_manifest.json` est construit depuis les registres du moteur
  (capabilities, modules), indépendants des profils.

## 8. Bloc `exceptions`

Voir [EXCEPTIONS-AND-QUIRKS](EXCEPTIONS-AND-QUIRKS.md).

```yaml
exceptions:
  abilities:
    add:
      - ability: Appliance.Control.Light
        reason: "..."
        evidence: { kind: document, id: "...", date: "2026-11-30" }
        firmware: ">=7.6.20 <8.0"
        activate: meross.light
        entities: [backlight]
    ignore: []
  namespaces:
    observe: []
    ignore: []
```

## 9. Bloc `payloads`

`payloads` ne contient que les namespaces d’infrastructure ou propres au
profil qui ne sont pas fournis par une capability :

```yaml
payloads:
  Appliance.System.All:
    methods: [GET, GETACK, PUSH]
    content: state
```

Un chevauchement avec `consumes.namespaces` d’une capability est une erreur,
sauf `x-allow-overlap` documenté. La justification est portée par le payload
surchargé et doit être non vide :

```yaml
payloads:
  Appliance.Control.Light:
    x-allow-overlap: "variante firmware qui expose un schéma différent"
    methods: [SET, SETACK, PUSH]
    content: control
```

## 10. Bloc `subdevices`

Réservé aux profils `kind: hub`. Chaque template est un mini-profil :

```yaml
subdevices:
  - name: ms100
    match:
      type: [ms1]
    entities:
      - key: temperature
        platform: sensor
        device_class: temperature
        unit: "°C"
    modules:
      - name: meross.sensor
        version: "2"
        options:
          entity: temperature
          capabilities:
            temphum:
              select: meross.cap.sensor.temphum
    exceptions: {}
```

Règles :

- pas de template dans un profil `device` ;
- le module hub possède la découverte ;
- le template possède ses identités ;
- un sous-appareil sans template reste `unknown` et ne crée aucune entité ;
- les capabilities sont les mêmes que pour un appareil autonome ;
- les `subdevices[].exceptions` sont acceptés par le schéma JSON mais ne sont
  pas compilés aujourd’hui. Leur **rejet technique** fait l’objet d’un suivi
  obligatoire séparé ; D2-A n’autorise aucun nouvel usage production de ces
  exceptions et ne les présente pas comme un mécanisme actif.

## 11. Validation

Un profil est refusé si :

- `schema_version` n’est pas 4 ;
- `requires_engine` est absent ou ne satisfait pas `>=3.0` ;
- `behavior` est présent ;
- une entité n’a pas d’identité ou de module propriétaire ;
- une clé d’entité est dupliquée ;
- un module est inconnu, incompatible ou non signé ;
- une option est inconnue ;
- un `select` sort du groupe ;
- `optional` n’est pas un booléen, est utilisé sur un module hors périmètre v1
  ou avec un `requires_engine` inférieur à `>=3.4.0` ;
- une identité réservée par un module optionnel inactif entre en collision avec
  une entité compilée ou avec une identité réservée par un autre module
  optionnel inactif ;
- deux capabilities fournissent le même champ ou la même commande sans
  override déclaré ;
- un profil mélange schéma 3 et schéma 4 ;
- un template de sous-appareil apparaît hors hub ;
- un namespace de `payloads` chevauche une capability.

## 12. Évolution

- `schema_version` est une version **majeure** ;
- un ajout optionnel ne change pas la version ;
- un champ n’est jamais réutilisé avec un autre sens ;
- les clés `x-*` sont autorisées et ignorées par le compilateur ;
- un champ cœur inconnu est refusé ;
- le schéma 3 reste figé jusqu’à M4.

## 13. Références

- [Contrat module/capability](CAPABILITY-MODULE-CONTRACT.md)
- [Exceptions et quirks](EXCEPTIONS-AND-QUIRKS.md)
- [Compatibilité de release](RELEASE-COMPATIBILITY.md)
- [Guide auteur de profils](PROFILE-AUTHORING.md)
