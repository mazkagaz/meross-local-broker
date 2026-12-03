# Profils, télémétrie, horloge et énergie

**Statut :** architecture validée, implémentation planifiée
**Date :** 2026-12-03
**Périmètre :** broker, moteur de profils partagé et intégration Home Assistant

## Principe directeur

Aucun comportement ne doit être spécialisé par modèle d’appareil. Les
différences entre appareils sont décrites dans les profils YAML et traitées par
le compilateur, le scheduler et le runtime génériques.

Les appareils Meross sont traités selon le modèle :

> « Je réponds quand on me demande ; le PUSH est un complément, pas une
> garantie. »

Un namespace ne doit donc pas devenir automatiquement « une seule requête »
parce qu’il déclare `PUSH`.

## Décisions validées

| ID    | Décision                                                                                  |
| ----- | ----------------------------------------------------------------------------------------- |
| PT-D1 | Ajouter un champ `content` obligatoire à chaque namespace de profil.                      |
| PT-D2 | Faire du polling périodique une propriété du contenu, pas du modèle d’appareil.           |
| PT-D3 | Activer la vérification d’horloge par défaut, avec désactivation possible dans le profil. |
| PT-D4 | Garder la synchronisation active côté broker et le diagnostic côté intégration.           |
| PT-D5 | Calculer l’énergie à partir de la puissance avec intégration trapézoïdale.                |
| PT-D6 | Persister l’énergie par identité stable d’appareil, pas par entrée de configuration.      |
| PT-D7 | Supprimer un compteur uniquement quand l’appareil est supprimé de Home Assistant.         |
| PT-D8 | Aucun code spécifique MSS310 ou MSS305 ; uniquement des profils.                          |

## 1. `content` obligatoire

Le schéma de profil v3 impose que chaque namespace déclare :

```yaml
content: constant
# ou : info, config, control, state, sensor_fast, sensor_slow, history
```

Le linter refuse un namespace v3 sans `content` ; les profils legacy v1/v2
restent acceptés avec un avertissement explicite, mais aucun nouveau profil ne
peut être publié sans classification.

### Correspondance appliquée

Le compilateur traduit `content` en politique de polling. Un bloc `polling:`
explicite reste prioritaire, champ par champ.

| `content`     | Stratégie | Période | `push` effectif |
| ------------- | --------- | ------- | --------------- |
| `constant`    | `once`    | 60 s    | `false`         |
| `info`        | `default` | 600 s   | `false`         |
| `config`      | `default` | 300 s   | `false`         |
| `control`     | `default` | 60 s    | selon `PUSH`    |
| `state`       | `default` | 60 s    | selon `PUSH`    |
| `sensor_fast` | `smart`   | 30 s    | `false`         |
| `sensor_slow` | `smart`   | 300 s   | `false`         |
| `history`     | `smart`   | 300 s   | `false`         |

Pour `control` et `state`, un namespace qui déclare `PUSH` reste piloté par
`PUSH` et n’est pas interrogé périodiquement. Pour `sensor_fast`, `PUSH` est
ignoré pour le polling : la mesure est redemandée périodiquement.

## 2. Scheduler

Le scheduler applique la politique compilée :

- interroger les namespaces `sensor_fast` à intervalle régulier ;
- ne plus utiliser `PUSH` comme raison de supprimer le polling d’un capteur ;
- conserver le one-shot pour `control`, `state` et `constant` ;
- conserver le batching et la limite de débit ;
- relancer les namespaces nécessaires après reconnexion ;
- exposer les compteurs `polls`, `batches`, `errors`, `lazy`.

Un rafraîchissement explicite réarme aussi les namespaces one-shot, ce qui
couvre la reconnexion MQTT et les commandes qui doivent relire leur état.

Valeurs de départ proposées :

- `sensor_fast` : 30 secondes ;
- `sensor_slow` : 300 secondes ;
- `history` : 300 secondes ;
- surcharge possible par `polling.period_s`.

## 3. Horloge

### Broker

Le broker est propriétaire de la synchronisation active :

- suivre `header.timestamp` et `timestampMs` de chaque message ;
- calculer un écart lissé par appareil ;
- ignorer les timestamps invalides, nuls ou boot-relatifs ;
- diagnostiquer une dérive supérieure à **2 secondes** ;
- demander une synchronisation `Appliance.System.Clock` après une dérive
  persistante supérieure à **5 secondes** ;
- exiger plusieurs échantillons avant de synchroniser ;
- conserver les réponses `Clock PUSH`, `ConsumptionConfig` et les règles de
  timezone existantes.

### Intégration

L’intégration ne duplique pas la synchronisation active. Elle :

- suit le timestamp des messages pour l’énergie ;
- expose la dérive et l’état de synchronisation dans les diagnostics ;
- utilise les timestamps appareil lorsqu’ils sont valides ;
- retombe sur l’heure de réception broker sinon.

Le diagnostic expose par appareil `state` (`unknown`, `ok`, `warning`,
`critical` ou `invalid`), `sync_owner: broker`, `offset_s`,
`timestamp_usable` et les compteurs d’échantillons. Aucun message de
synchronisation n’est émis par l’intégration.

### Paramètre de profil

Bloc optionnel, activé par défaut :

```yaml
clock:
  enabled: true
  warn_after_s: 2
  sync_after_s: 5
  tolerance_samples: 3
```

`enabled: false` est réservé aux appareils qui ne supportent pas la
synchronisation ou qui présentent un timestamp non exploitable.

`Appliance.Config.NtpSite` n’est pas traité par cette décision : aucune
réponse officielle fiable n’est connue. `meross_lan` ne semble pas le traiter
non plus.

## 4. Énergie

Le calcul est générique et déclaré dans le profil :

```yaml
energy:
  source: power
  total:
    key: energy_total
    name: "Énergie totale"
  today:
    key: energy_today
    name: "Énergie aujourd'hui"
  hour:
    key: energy_hour
    name: "Énergie cette heure"
```

### Sémantique

- **Total** : énergie observée depuis la première mise en service de
  l’intégration pour cet appareil, persistée entre les redémarrages, reloads,
  mises à jour et réinstallations.
- **Jour** : énergie depuis minuit local ; remise à zéro au changement de jour.
- **Heure** : énergie depuis le début de l’heure locale en cours ; remise à
  zéro au changement d’heure.

Le total n’est pas une valeur « durée de vie constructeur » : il représente ce
que l’intégration a observé. Une valeur constructeur ne pourra être utilisée que
si un namespace d’historique fiable la fournit.

### Calcul appliqué

Le bloc `energy` compile des capteurs `energy` kWh et le runtime tient un
accumulateur trapézoïdal par appareil. Un intervalle supérieur à une heure est
ignoré mais rebase l’échantillon suivant ; les compteurs jour et heure sont
remis à zéro aux frontières locales.

- intégration trapézoïdale entre deux échantillons de puissance ;
- échantillons datés par l’appareil si le timestamp est valide ;
- fallback sur l’heure de réception broker ;
- échantillons manquants, invalides ou trop espacés ignorés ;
- aucune énergie négative ;
- persistance différée et sauvegarde à l’arrêt.

### Persistance

Le stockage sera indexé par identité stable de l’appareil :

```text
device_internal_id / UUID
```

et non par entrée de configuration, version de profil ou version d’intégration.

Enregistrement prévu :

```text
total_kwh
day_date
day_kwh
hour_key
hour_kwh
last_sample_at
last_power_w
```

Comportement :

- reload : conservation ;
- mise à jour HACS : conservation ;
- réinstallation de l’intégration : conservation ;
- suppression de l’appareil de Home Assistant : purge, y compris via le flux
  de réparation et le désappairage ;
- appareil re-pairé avec le même UUID : conservation ;
- nouvel UUID : nouveau compteur.

## 5. Profils concernés

### MSS310

- `Appliance.Control.Electricity` → `sensor_fast` ;
- bloc `energy` générique ;
- puissance, courant, tension et énergie dérivée ;
- aucun code spécifique.

### MSS305

- nouveau profil `mss305.yaml` dans le catalogue ;
- `Appliance.Control.Electricity` → `sensor_fast` ;
- bloc `energy` générique ;
- pas de branche de code par modèle.

### Autres profils

- `em` : `ElectricityX` → `sensor_fast` ;
- `ms600` : `Sensor.LatestX` à reclasser, le `once` actuel est à revoir ;
- `map100` : `FilterMaintenance` → `sensor_slow` ;
- les namespaces de contrôle et d’état existants seront annotés
  `control`/`state` ;
- les namespaces de configuration seront annotés `config`/`constant`.

## 6. Tests

La matrice complète est dans
[PROFILE-TELEMETRY-MATRIX](../testing/PROFILE-TELEMETRY-MATRIX.md).

- schéma v3 : `content` absent, invalide ou inconnu ;
- linter : refus des profils sans `content` ;
- compilateur : `content` → politique de polling ;
- scheduler : `sensor_fast` redemandé, `control` non redemandé ;
- horloge : dérive 2 s, dérive 5 s persistante, timestamp boot-relatif ignoré,
  désactivation par profil ;
- énergie : deux échantillons, minuit, changement d’heure, trou de mesure,
  persistance reload/update/réinstallation ;
- purge à la suppression de l’appareil ;
- MSS310/MSS305 : mêmes entités et valeurs sans code spécifique ;
- non-régression sur les profils existants.

## 7. Ordre de livraison

1. Schéma v3 et validation `content` ;
2. migration des profils et mise à jour du linter ;
3. compilateur et scheduler ;
4. horloge broker et diagnostics intégration ;
5. accumulateur d’énergie et persistance ;
6. profils MSS310/MSS305 ;
7. validation matérielle et tests de non-régression.

## Références

- `meross_lan` v6.0.3 : `Content.SENSOR_FAST`, polling `smart`, suivi de
  `device_timedelta`, estimation d’énergie.
- `docs/device-profiles.schema.json`
- `docs/specs/PROFILE-AUTHORING.md`
- `meross_local_broker/rootfs/opt/custom_broker/profiles/` et
  `custom_components/meross_local_cloud/profiles/`
