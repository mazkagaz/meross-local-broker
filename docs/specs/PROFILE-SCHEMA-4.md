# Spécification — schéma de profil 4

- **Statut** : normatif à partir du moteur 3.0.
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
  version: "2027.1.0"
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

## 7. Bloc `exceptions`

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

## 8. Bloc `payloads`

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

## 9. Bloc `subdevices`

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
- les capabilities sont les mêmes que pour un appareil autonome.

## 10. Validation

Un profil est refusé si :

- `schema_version` n’est pas 4 ;
- `requires_engine` est absent ou ne satisfait pas `>=3.0` ;
- `behavior` est présent ;
- une entité n’a pas d’identité ou de module propriétaire ;
- une clé d’entité est dupliquée ;
- un module est inconnu, incompatible ou non signé ;
- une option est inconnue ;
- un `select` sort du groupe ;
- deux capabilities fournissent le même champ ou la même commande sans
  override déclaré ;
- un profil mélange schéma 3 et schéma 4 ;
- un template de sous-appareil apparaît hors hub ;
- un namespace de `payloads` chevauche une capability.

## 11. Évolution

- `schema_version` est une version **majeure** ;
- un ajout optionnel ne change pas la version ;
- un champ n’est jamais réutilisé avec un autre sens ;
- les clés `x-*` sont autorisées et ignorées par le compilateur ;
- un champ cœur inconnu est refusé ;
- le schéma 3 reste figé jusqu’à M4.

## 12. Références

- [Contrat module/capability](CAPABILITY-MODULE-CONTRACT.md)
- [Exceptions et quirks](EXCEPTIONS-AND-QUIRKS.md)
- [Compatibilité de release](RELEASE-COMPATIBILITY.md)
- [Guide auteur de profils](PROFILE-AUTHORING.md)
