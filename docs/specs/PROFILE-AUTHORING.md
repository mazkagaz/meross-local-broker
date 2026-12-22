**Français** · [English](PROFILE-AUTHORING.en.md)

# Guide auteur de profils d’appareils

> **Schéma 3 — guide legacy.** Le schéma 4 est décrit dans
> [PROFILE-SCHEMA-4](PROFILE-SCHEMA-4.md). Il introduit les modules d’entités,
> les capabilities partagées, les exceptions signées et les quirks
> module-scoped. Le schéma 3 reste compilable jusqu’à M4.

Un profil décrit un type d’appareil Meross : identité, namespaces, entités et
polling. C’est **une donnée**, jamais du code exécuté.

## Emplacements

- Profils livrés (canoniques) :
  `meross_local_broker/rootfs/opt/custom_broker/device_profiles/`.
- Schéma : `device_profiles/schema.json` (copie de
  [device-profiles.schema.json](../device-profiles.schema.json)).
- Exemples documentaires : [profiles/](../profiles/).

## Vérifier un profil

```bash
cd meross_local_broker/rootfs/opt/custom_broker
../../../../.venv/bin/python profile_lint.py
```

Pour un fichier ou un dossier :

```bash
python3 profile_lint.py --schema device_profiles/schema.json \
  /chemin/vers/mon-profil.yaml
```

Le linter vérifie le schéma JSON, l’unicité des IDs de profil, l’unicité des
clés d’entité, les plateformes, les hubs et la présence des namespaces
référencés.

**Schéma v3 — `content` obligatoire.** Chaque namespace déclare un `content`
(`constant`, `info`, `config`, `control`, `state`, `sensor_fast`,
`sensor_slow`, `history`). Le polling d’un capteur ne dépend plus de la seule
présence de `PUSH` :

| `content`     | Politique de polling                                   |
| ------------- | ------------------------------------------------------ |
| `constant`    | Une lecture, puis plus de polling                      |
| `info`        | Période 600 s                                          |
| `config`      | Période 300 s                                          |
| `control`     | Période 60 s si `PUSH` absent, sinon piloté par `PUSH` |
| `state`       | Période 60 s si `PUSH` absent, sinon piloté par `PUSH` |
| `sensor_fast` | Période 5 s, même si `PUSH` est déclaré                |
| `sensor_slow` | Période 300 s                                          |
| `history`     | Période 300 s                                          |

Un bloc `polling:` explicite reste prioritaire, champ par champ, pour les cas
exceptionnels. Les décisions d’architecture, d’horloge et d’énergie sont
décrites dans [PROFILE-TELEMETRY](../design/PROFILE-TELEMETRY.md).

### Horloge

Le suivi d’horloge est actif par défaut. Un profil peut l’ajuster ou le
désactiver pour un appareil dont les timestamps ne sont pas exploitables :

```yaml
clock:
  enabled: true # false pour désactiver toute synchronisation active
  warn_after_s: 2 # seuil de diagnostic
  sync_after_s: 5 # seuil de synchronisation après dérive persistante
  tolerance_samples: 3
```

Le broker ignore les timestamps nuls ou boot-relatifs et ne synchronise
qu’après plusieurs échantillons concordants.

### Énergie dérivée

Un profil peut déclarer une énergie totale, journalière et horaire calculée à
partir d’une entité de puissance :

```yaml
energy:
  source: power
  total: { key: energy_total, name: "Énergie totale" }
  today: { key: energy_today, name: "Énergie aujourd’hui" }
  hour: { key: energy_hour, name: "Énergie cette heure" }
```

La source doit être une entité `sensor` déclarée dans le profil. Les sorties
sont créées comme capteurs `energy` en kWh. L’accumulation utilise une
intégration trapézoïdale et reste indexée par l’identité stable de l’appareil.

## Structure

```yaml
schema_version: 3
profile:
  id: meross.exemple
  version: "2026.11.0"
  requires_engine: ">=2.0"
match:
  kind: device # device | hub | any
  type: [mss310]
  abilities:
    all: [Appliance.Control.ToggleX]
payloads:
  Appliance.Control.ToggleX:
    methods: [GET, SET, GETACK, SETACK, PUSH]
    content: control
    polling: # facultatif : surcharge la politique déduite de content
      strategy: default # default | smart | once | chunked
      period_s: 30
      push: true
entities:
  - key: switch
    platform: switch
    state:
      namespace: Appliance.Control.ToggleX
      channel: $channel
      fields: { onoff: "togglex[0].onoff" }
    commands:
      turn_on:
        namespace: Appliance.Control.ToggleX
        payload:
          { channel: $channel, togglex: [{ channel: $channel, onoff: 1 }] }
```

`profile.version` suit la convention **YYYY.MM.rev** : année (4 chiffres),
mois (2 chiffres) et révision (entier). Le couple année.mois identifie la
livraison du profil ; `rev` part de `0` et s’incrémente à chaque révision du
profil dans ce même mois (ex. `2026.12.0`, puis `2026.12.1`). Ce format est
vérifié par `profile_lint.py` et par les schémas JSON.

## Entités

Tronc commun : `key`, `platform`, `name`, `channel`, `device`
(`hub`/`subdevice`), `device_class`, `entity_category`, `unit`, `min_value`,
`max_value`, `step`, `state`, `movement`, `commands`, `capabilities`, `quirks`.
Les entrées de `state.fields` sont un chemin (`"togglex[0].onoff"`) ou un
objet `{ path, scale, offset }` pour une mise à l’échelle par champ.
`on_values: [23, 25]` transforme la valeur brute en booléen (membre de la
liste), utile pour les codes d’état des capteurs.
`movement` (moteur 2.5+) est une seconde source d’état compilée dans la même
entité, sans entité Home Assistant séparée. Le MRS100 l’utilise pour piloter
l’icône du cover depuis `RollerShutter.State` ; les moteurs antérieurs ignorent
ce champ et continuent à lire `state`.
`mode` (entités `number` uniquement, moteur 2.5+) choisit la présentation
Home Assistant : `slider` (défaut) ou `box` (champ saisi avec flèches). Il vaut
mieux ne pas imposer la même présentation à toutes les valeurs d’un appareil.
`legacy_classifiers` permet de conserver l’identifiant historique d’une
entité lors de la bascule vers les entités profils.

- Plateformes simples (`cover`, `switch`, `light`, `sensor`, `binary_sensor`,
  `number`, `button`, `select`) : `state`/`commands`.
- Plateformes complexes (`climate`, `fan`, `humidifier`, `calendar`,
  `media_player`, `siren`, `update`) : sous-schéma strict, avec `capabilities`
  obligatoire pour `climate` et `fan`.

Jetons autorisés dans les payloads : `$channel`, `$value`, `$id`
(sous-appareils uniquement) et `$brightness` (entités `light` uniquement,
moteur 2.6+). Aucune expression, aucun template.

`$brightness` injecte la luminosité brute 0–100 de l’entité dans une commande.
Une commande couleur qui l’utilise exige une luminosité connue ou fournie par
l’appel Home Assistant ; sinon l’intégration refuse l’action sans envoyer de
`SET`. Le profil MSL610 utilise `requires_engine: ">=2.6"` pour éviter qu’un
moteur antérieur n’applique une commande couleur à 1 %.

## Canaux multiples

Une entité peut être clonée pour chaque canal exposé par l'appareil :

```yaml
profile:
  requires_engine: ">=2.3"
entities:
  - key: outlet
    platform: switch
    channel: $channels
    name: "Outlet $channel_number"
    state:
      namespace: Appliance.Control.ToggleX
      channel: $channel
      select: { path: togglex, key: channel }
      fields: { onoff: onoff }
```

- `channel: $channels` marque un template ; l'intégration crée une entité par
  canal découvert dans le descriptor (`digest`, avec repli sur le type).
- `state.select` choisit l'élément de la liste dont `key` vaut le canal de
  l'entité ; les chemins de `state.fields` sont relatifs à cet élément. Cela
  évite de dépendre de l'ordre du tableau.
- `name` accepte `$channel` (index) et `$channel_number` (index + 1).
- Les commandes gardent `$channel`, substitué à l'envoi.
- `requires_engine: ">=2.3"` : les moteurs antérieurs ignorent le profil au
  lieu de créer une entité incomplète.
- Les templates de canaux ne sont pas acceptés dans `subdevices`.
- `state.select` accepte aussi un objet unique (anciens firmwares) en plus
  d’une liste.
- Quirk `garage_door` : `is_closed` lit le champ `open` (1 = ouvert) et
  n’expose pas de position.

## Polling

Chaque namespace peut déclarer :

- `strategy` : `default` (pas de poll si PUSH), `smart` (périodique avec
  limitation), `once` (état constant), `chunked` (gros payloads) ;
- `period_s` : période ;
- `push` : un PUSH supprime le poll périodique ;
- `response_size` : estimation pour le batching.

## Hubs et sous-appareils

```yaml
match:
  kind: hub
  type: [msh300]
entities: []
subdevices:
  - match:
      type: [ms100]
    payloads:
      Appliance.Hub.Sensor.TempHum:
        methods: [GETACK, PUSH]
    entities:
      - key: temperature
        platform: sensor
        device: subdevice
        state:
          namespace: Appliance.Hub.Sensor.TempHum
          fields: { value: "temperature" }
```

Chaque template est compilé en appareil HA avec `via_device` et une identité
stable.

## Évolution du schéma

- `schema_version` est une version **majeure** : seuls les changements
  incompatibles l’incrémentent.
- Le schéma **4** est décrit dans [PROFILE-SCHEMA-4](PROFILE-SCHEMA-4.md) ;
  il exige le moteur 3.0 et `requires_engine: ">=3.0"`.
- Le schéma 3 reste figé et compilable en mode legacy jusqu’à M4.
- Ajouter un champ optionnel, une plateforme, une valeur d’énumération ou une
  capacité ne change pas la version.
- `profile.requires_engine` indique les fonctionnalités nécessaires.
- Les clés `x-*` sont conservées ; les champs cœur inconnus sont refusés.
- Un champ n’est jamais réutilisé avec un autre sens.

## Cycle de validation

1. Capture de trames (mode avancé) → brouillon.
2. Compléter le profil, lancer `profile_lint.py`.
3. Tester sur l’appareil (entités, commandes, polling).
4. Activer en surcharge locale, puis proposer une PR pour le catalogue livré.

Exemple complet, de la capture à la surcharge validée :
[Ajouter une fonctionnalité sans coder — exemple MRS100](../guides/OVERRIDE-MRS100-MOVEMENT.fr.md).

## Références de développement

Les profils et les trames dorées s'appuient sur
[meross_lan](https://github.com/krahabb/meross_lan) (**MIT**) : protocole,
descripteurs, client `merossclient` vendorisé (commit épinglé) et traces
`emulator_traces/` pour les familles sans capture locale. Ce n'est pas une
dépendance runtime : c'est un outil de conception et de validation. Les
testeurs matériels restent indispensables pour chaque famille.

## Sécurité

Un profil ne contient jamais de secret, d’URL, de certificat ni de commande
shell. Les hooks sont des noms typés, fournis par le moteur.
