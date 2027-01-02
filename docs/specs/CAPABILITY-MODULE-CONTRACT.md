# Contrat module / capability — schéma 4

- **Statut** : normatif à partir du moteur 3.0.
- **Remplace** : `MODULE-BEHAVIOR-CONTRACT.md` v1 pour les nouveaux modules.
- **Décisions** : [ADR 003](../architecture/ADR-003-capability-modules.md).
- **Schémas JSON** : `module-v1.schema.json`, `capability-v1.schema.json`.

## 1. Vocabulaire

| Terme         | Propriétaire    | Rôle                                       |
| ------------- | --------------- | ------------------------------------------ |
| entity module | registre moteur | crée et pilote une entité HA               |
| capability    | registre moteur | fournit champs, commandes, conversions     |
| variante      | option          | adapte une capability sans nouveau nœud    |
| quirk         | module          | adapte un comportement non déclaratif      |
| profil        | catalogue signé | matching, identités, sélection, exceptions |

Une capability ne crée jamais d’entité. Un module ne crée jamais une entité
qu’il n’a pas déclarée.

## 2. Manifeste de module

```yaml
name: meross.energy
version: "3"
min_engine: ">=3.0"

requires:
  abilities:
    any: [Appliance.Control.Electricity, Appliance.Control.ElectricityX]

provides:
  entities:
    - key: power
      platform: sensor
      defaults: { device_class: power, unit: W }
    - key: voltage
      platform: sensor
      defaults: { device_class: voltage, unit: V }
    - key: current
      platform: sensor
      defaults: { device_class: current, unit: A }
    - key: consumption
      platform: sensor
      defaults: { device_class: energy, unit: kWh }
    - key: energy
      platform: sensor
      defaults: { device_class: energy, unit: kWh }

composes:
  - group: electricity
    candidates:
      - { name: meross.cap.energy.electricity, range: "^1", priority: 10 }
      - { name: meross.cap.energy.electricityx, range: "^1", priority: 20 }
  - { name: meross.cap.energy.consumptionx, range: "^1" }
  - { name: meross.cap.energy.consumptionh, range: "^1" }

options_schema:
  type: object
  properties:
    entities:
      type: object
      additionalProperties: { type: string }
    capabilities:
      type: object
      additionalProperties:
        type: object
        properties:
          select: { type: string }
          enabled: { type: boolean }
          priority: { type: integer, minimum: 0, maximum: 100 }
          options: { type: object }
        additionalProperties: false

quirks:
  - name: energy_persistence
    version: "1"
    entities: [energy]
    params_schema: { type: object, additionalProperties: false }

runtime: energy_runtime@1
```

### Règles

- `name` unique dans le registre ; `version` semver ;
- `min_engine` vérifié au compile ;
- `provides.entities[].key` doit exister dans les identités du profil ;
- une entité fournie sans identité est une erreur ;
- `composes` déclare les capabilities et leurs groupes ;
- `group` est exclusif ; un seul candidat actif ;
- `candidates` peuvent avoir une priorité et une plage de version ;
- `options_schema` valide les options du profil ;
- `runtime` référence un hook de code, jamais du code dans le profil ;
- `quirks` liste les quirks autorisés ;
- chaque quirk déclare `entities`, liste obligatoire et non vide d'entités
  déclarées par le module (`QK-03`) ; une cible inconnue est une erreur
  (`QK-04`) ;
- un quirk n'est actif que s'il est invoqué par `modules[].quirks`
  (`QK-05`) ;
- précédence des paramètres : profil > module > builder (`QK-02`) ;
- les quirks de template/builder existants conservent leur portée actuelle
  (`QK-01-R2`).

### Activation par exception

- un entity module activé par une exception doit déjà être déclaré dans le
  profil (`ACT-01`) ;
- la liste `entities` est un sous-ensemble déclaré (`ACT-02`) ;
- une entité optionnelle absente est un no-op tracé ; une entité non
  optionnelle absente est une erreur (`ACT-02-R2`, `ACT-02-R3`) ;
- un module non déclaré produit une erreur (`ACT-03-R1`) ;
- **contradiction ouverte `ACT-03-R2`** : le no-op tracé historique pour un
  module déclaré mais inactif contredit l’erreur produite par
  l’implémentation actuelle. D2-A ne le résout pas ; l’alignement est reporté
  à D2-B et aucun nouvel usage production de `activate:` n’est autorisé ;
- l’activation est enregistrée dans la provenance des exceptions (`ACT-04`).

## 3. Manifeste de capability

```yaml
name: meross.cap.onoff.togglex
version: "2.1.0"
kind: capability
priority: 20

requires:
  abilities:
    all: [Appliance.Control.ToggleX]

consumes:
  namespaces:
    - Appliance.Control.ToggleX

provides:
  fields:
    onoff: { type: integer, values: [0, 1] }
  commands:
    turn_on:
      namespace: Appliance.Control.ToggleX
      payload: { togglex: { channel: "$channel", onoff: 1 } }
    turn_off:
      namespace: Appliance.Control.ToggleX
      payload: { togglex: { channel: "$channel", onoff: 0 } }

options_schema:
  type: object
  properties:
    payload_shape: { type: string, enum: [object, array] }
  additionalProperties: false

contract:
  version: "2.1"
  semantics: "onoff suit ToggleX ; object/array via option"
  compatibility: additive-minor
```

### Règles

- `kind` doit être `capability` ;
- `provides.entities` est interdit ;
- `provides.fields` et `provides.commands` forment le contrat ;
- `consumes.namespaces` doit exister dans le catalogue ou être marqué
  `x-unknown` ;
- une capability ne compose pas d’autre capability en v1 ;
- une capability sans test est refusée en CI ;
- `priority` est un défaut, surchargeable par le module et le profil.

## 4. Composition et résolution

Pour chaque groupe exclusif, la précédence D2-A est :

1. collecter les candidats déclarés par le module ;
2. appliquer `enabled` / `select` du profil : une candidate exclue à cette
   étape n’atteint pas l’admission ; `select` doit appartenir au groupe ;
3. résoudre les candidates dans le registre ;
4. appliquer l’admission commune : veto d’un namespace ignoré requis, acceptation
   optimiste en `unknown`, veto d’une ability requise explicitement ignorée
   lorsque les abilities sont connues, acceptation via `observed_caps`, puis
   vérification des `requires_abilities` effectives ;
5. valider les options de la candidate admise ;
6. trier les candidats restants par priorité : capability, module, puis profil ;
7. le plus haut gagne ; une égalité de priorité est une erreur.

`select` gagne sur la priorité. `priority` ne sert qu’au choix automatique.
Une candidate refusée à l’admission ne reçoit pas les contrôles suivants.
L’erreur ability-ignore est émise pour toute candidate effectivement évaluée,
même non gagnante ou dans un module optionnel déjà/devient inactif ; une
candidate non résolue, exclue ou non atteinte par un early return ne reçoit
aucune évaluation ajoutée.

Cette précédence unifie le **prédicat d’admission** direct/groupé, pas les
algorithmes complets de sélection ni l’agrégation de `compiled.errors`. Les
early returns et les différences des compositions directes sur `enabled`,
`select`, options et priorités restent un suivi ouvert. Un profil ne peut pas
composer directement une capability : il déclare un module et paramètre ses
choix.

## 5. Options

Le schéma du module valide les options de contrôle :

```yaml
capabilities:
  electricityx:
    select: meross.cap.energy.electricityx
    enabled: true
    priority: 20
    options:
      voltage_scale: 0.001
```

Le schéma de la capability valide `options`. Le validateur supporte :

- `object`, `array/items`, `enum`, `minimum`, `maximum`, `pattern` ;
- `required`, `additionalProperties: false` ;
- pas de `oneOf`/`$ref` ; un besoin complexe passe par un validateur nommé.

Les erreurs indiquent le chemin exact, par exemple
`modules[1].options.capabilities.electricityx.options.voltage_scale`.

## 6. Assemblage des entités

Le compilateur produit un `EntityPlan` intermédiaire, puis l’`EntitySpec`
existant.

```text
EntityPlan:
  key, platform, channel
  identity
  state_fields: {path -> FieldBinding(provenance)}
  commands: {name -> CommandBinding(provenance)}
  capabilities: {name -> options}
  quirks
  provenance
```

Pipeline :

1. identité depuis le profil ;
2. plan créé par l’entity module ;
3. chaque capability ajoute champs et commandes avec provenance ;
4. options module puis profil ;
5. collisions détectées ;
6. compilation vers `EntitySpec` ;
7. golden sur l’`EntitySpec` final.

Règles de collision :

- même chemin d’état depuis deux capabilities : erreur ;
- même nom de commande : erreur, sauf override déclaré ;
- même clé d’entité : erreur ;
- une capability qui prétend créer une entité : erreur de contrat.

## 7. Runtime

Une capability fournit des fonctions **pures** :

```text
parse(payload, context) -> fields
build(command, options, context) -> payload
merge(state, fields, context) -> state
validate(options) -> errors
```

L’entity module possède :

- l’état runtime de l’entité ;
- le scheduler et le polling ;
- la création et la suppression d’entité ;
- l’ordre des commandes ;
- les quirks.

Une capability ne crée ni listener, ni tâche, ni entité. Un comportement
stateful partagé vit dans le module runtime ou dans un quirk.

## 8. Versionnement et compatibilité

- chaque capability a sa version et son contrat ;
- ajout de champ/commande optionnel = mineure ;
- suppression, renommage, changement de type ou de sémantique = majeure ;
- les modules épinglent une plage (`range: "^2"`) ;
- le profil épingle les modules, pas les capabilities ;
- le moteur supporte la majeure courante et la précédente ;
- chaque entrée de module/capability porte un `contract_hash` dans le
  manifeste moteur ; ce manifeste est inclus dans le catalogue signé
  Ed25519. Ces hashes de contrat ne sont pas un `coverage_hash` et ne
  prouvent pas la couverture sémantique.

La CI `check_capability_compat.py` doit :

1. valider les manifestes ;
2. diffuser le contrat base → PR ;
3. refuser une rupture sans majeure ;
4. tester la matrice parents N/N-1 × capabilities ;
5. tester la matrice inverse ;
6. comparer les goldens entités/commandes/`unique_id` ;
7. vérifier la parité broker/intégration ;
8. vérifier les `contract_hash` et la signature du catalogue, sans preuve de
   couverture sémantique (cible normative).

Note D1 : la liste CI ci-dessus est normative. À ce jour,
`check_capability_compat.py` compare les champs/commandes et les ranges
parents ; il ne vérifie ni les `contract_hash`, ni la signature du catalogue,
ni une couverture sémantique. La CI exécute `test_check_capability_compat.py`.

## 9. Sécurité

- aucun chargement de module depuis un profil ou `/data` ;
- aucun `eval`, `exec` ou import arbitraire ;
- options en données uniquement ;
- modules livrés avec le paquet ;
- hashes du registre exposés ;
- pas d’accès aux secrets, comptes, ACL ou transport ;
- les modules ne contournent ni le scheduler ni le rate limiting.

## 10. Tests obligatoires

- options et validation ;
- compilation et résolution de groupe ;
- priorité, `select`, égalité, candidat absent ;
- collisions de champs/commandes/entités ;
- dispatch et commande ;
- erreurs et reprise ;
- identité et `unique_id` ;
- parité broker/cloud ;
- goldens par appareil ;
- validation matérielle avant déclaration d’alignement.

## 11. Références

- [ADR 003](../architecture/ADR-003-capability-modules.md)
- [Schéma de profil 4](PROFILE-SCHEMA-4.md)
- [Exceptions et quirks](EXCEPTIONS-AND-QUIRKS.md)
- [Compatibilité de release](RELEASE-COMPATIBILITY.md)
- [Ancien contrat v1](MODULE-BEHAVIOR-CONTRACT.md)
