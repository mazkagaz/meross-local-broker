# Plan M2 — activation pilote MSS et énergie

- **Statut** : livré le 2026-12-10 en intégration **5.1.0**, broker **2.1.0**, moteur **3.1.0**.
- **Date** : 2026-12-10.
- **Prérequis** : M1 livré en intégration **5.0.0**, broker **2.0.0**, moteur **3.0.0**.
- **Portée** : capabilities d’énergie, entity module énergie, profils MSS110/MSS305/MSS310 en schéma 4.
- **Décisions amont** : ADR 003, ADR 004, `M0-PLAN`, `M1` livré.

## 1. Objectif

Activer les premiers profils de production en schéma 4 sur les prises MSS,
sans changer les entités, les commandes ni les `unique_id` existants.

M2 doit prouver que le modèle capabilities + entity modules fonctionne sur du
matériel réel avant les familles lumière, thermostat, hub, volet et garage.

## 2. Périmètre

### Inclus

- capabilities `meross.cap.energy.*` ;
- entity module `meross.energy` en schéma 4 ;
- profils schéma 4 exacts `mss110`, `mss305`, `mss310` ;
- goldens MSS110/MSS305/MSS310 ;
- parité de migration par profil ;
- activation contrôlée par version moteur ;
- tests unitaires, fonctionnels, compatibilité et Docker ;
- release **5.1.0 / 2.1.0**, moteur **3.1.0**.

### Exclu

- lumière, thermostat, hub, volet, garage ;
- retrait du schéma 3 ;
- nouvelles familles ;
- refonte de l’UI Tuning ;
- activation sans golden ni validation testeur.

## 3. Capabilities d’énergie

| Capability                       | Namespace                        | Rôle                                 |
| -------------------------------- | -------------------------------- | ------------------------------------ |
| `meross.cap.energy.electricity`  | `Appliance.Control.Electricity`  | power, voltage, current, consumption |
| `meross.cap.energy.electricityx` | `Appliance.Control.ElectricityX` | variante X, échelles mA/mV/mW        |
| `meross.cap.energy.consumptionx` | `Appliance.Control.ConsumptionX` | consommation quotidienne             |
| `meross.cap.energy.consumptionh` | `Appliance.Control.ConsumptionH` | consommation horaire                 |

Chaque capability fournit :

- `provides.fields` : puissance, tension, courant, consommation ;
- `provides.commands` : aucun pour les mesures ;
- `state` : namespace, sélection de canal, chemins ;
- `options_schema` : échelles, unités, mapping ;
- `contract` et hash ;
- tests de parsing et de conversion.

Le module énergie reste propriétaire des entités ; les capabilities ne créent
jamais d’entité.

## 4. Entity module `meross.energy`

Le module fournit :

- `power` (sensor, W) ;
- `voltage` (sensor, V) ;
- `current` (sensor, A) ;
- `consumption` (sensor, kWh), optionnel ;
- `energy_total`, `energy_today` et `energy_hour` (sensors kWh), dérivés par l’accumulateur générique comme en schéma 3.

Composition proposée :

```yaml
group: electricity
candidates:
  - meross.cap.energy.electricityx # priorité 20
  - meross.cap.energy.electricity # priorité 10
```

Les capabilities `consumptionx`/`consumptionh` sont optionnelles et activées
si le namespace est présent. L’absence d’Electricity ne doit créer aucune
entité énergie.

## 5. Profils

M2 active uniquement des **profils exacts** pour les modèles validés.

### M2-C — `mss310` exact

Profil schéma 4 additionnel `meross.mss310.v4` :

- `modules: [meross.toggle, meross.energy]` ;
- switch et entités énergie ;
- mêmes clés, plateformes, canaux et classifiers que le profil schéma 3 ;
- `requires_engine: ">=3.1"`.

### M2-D — `mss305` exact

Profil schéma 4 additionnel `meross.mss305.v4` :

- switch + énergie ;
- mêmes entités que le profil schéma 3 validé ;
- `requires_engine: ">=3.1"`.

### M2-E — `mss110` exact

Profil schéma 4 additionnel `meross.mss110.v4` :

- **switch uniquement** ;
- **aucune entité énergie** : la capture MSS110 du 2026-11-29 ne contient que
  `Appliance.Control.ToggleX`, sans `Electricity` ;
- même comportement que le profil générique schéma 3 qui sert actuellement
  MSS110 ;
- `requires_engine: ">=3.1"`.

### Profil générique `mss`

Le profil générique `meross.mss` **reste en schéma 3** pendant M2.

Raison : il couvre plusieurs types, dont certains non validés. L’activer en
schéma 4 exposerait ces types sans parité prouvée. Il ne passera en v4 que
lorsque tous les types qu’il matche auront une fixture et une parité validées.

`mss.optional` legacy reste en schéma 3 `<2.8` et n’est pas activé par M2.

### Activation

M2 introduit le moteur **3.1.0** :

- les profils M2 portent `requires_engine: ">=3.1"` et `match.priority: 100` ;
- les profils schéma 3 `mss305`, `mss310` et le profil générique `mss` restent dans le catalogue ;
- l’intégration 5.1 sélectionne les profils v4 par priorité ; l’intégration 5.0 les saute et retombe sur le schéma 3 ;
- l’intégration **5.0.0** (moteur 3.0.0) saute ces profils ;
- l’intégration **5.1.0** (moteur 3.1.0) les charge ;
- le broker **2.1.0** sert schéma 3 et 4 ;
- aucun profil M2 n’est activé avant la release 5.1.0/2.1.0.

## 6. Identité et goldens

Règles bloquantes :

- mêmes `key`, `platform`, `channel`, `legacy_classifiers` ;
- mêmes `unique_id` pour toutes les entités existantes ;
- aucune entité validée ne disparaît ;
- les entités énergie optionnelles suivent les mêmes clés que le profil schéma 3 ;
- un diff d’identité est une erreur de compilation.

Goldens :

- broker : `expected_entities`, `expected_commands` pour MSS110/MSS305/MSS310 ;
- cloud : `unique_ids` MSS110/MSS305/MSS310 ;
- compilation schéma 3 et 4 côte à côte ;
- comparaison avant/après activation.

## 7. Tests

### Unitaires

- parsing/build des quatre capabilities ;
- conversions et échelles ;
- sélection de capability et priorités ;
- absence d’Electricity ;
- collisions de champs/commandes.

### Fonctionnels

- profil schéma 4 MSS310 via l’adapter broker ;
- switch ON/OFF et mesures sur bus MQTT simulé ;
- ancienne intégration : profils M2 sautés ;
- intégration 5.1 + broker 2.1 : profils chargés ;
- broker 2.0 + intégration 5.1 : repli schéma 3 ;
- rollback vers profil schéma 3.

### Parité de découverte MSS310 — bloquant

Le test doit partir des **trames MSS310**, pas d’une liste d’abilities
hardcodée :

1. charger `System.All` et `System.Ability` depuis une fixture de capture
   MSS310 (ou le simulateur qui rejoue les mêmes trames) ;
2. laisser l’adapter découvrir les abilities, le type, le firmware et le digest ;
3. compiler le profil **schéma 3** `meross.mss310` avec ce fait set ;
4. compiler le profil **schéma 4** `meross.mss310` avec le même fait set ;
5. normaliser les deux résultats ;
6. comparer strictement :
   - clés, plateformes, canaux, classifiers ;
   - champs d’état et commandes ;
   - `unique_id` cloud ;
   - entités créées et disponibles.

Tout diff est un échec de M2. Le test doit aussi couvrir :

- abilities complètes MSS110/MSS305/MSS310 ;
- MSS110 : ToggleX seulement, **zéro entité énergie** ;
- abilities vides ou partielles ;
- absence d’Electricity ;
- ancienne intégration qui saute les profils M2.

Règle générale : [parité de migration schéma 3 → 4](../testing/SCHEMA4-MIGRATION-PARITY.md).

Les fixtures de référence sont les trames MSS110, MSS305 et MSS310. Pour
MSS110, le profil schéma 3 de référence est le profil générique `mss` compilé
avec les seules abilities de la capture, donc **switch seul, sans énergie**.
Le fixture générique `meross_mss` avec toutes les abilities n’est pas une
référence MSS110. Les goldens schéma 4 sont produits par le même compilateur,
puis comparés, pas recopiés à la main.

### Docker / CI

- `test_schema4_engine.py` étendu aux profils MSS ;
- catalogue broker 2.1 ;
- E2E Docker, Supervisor, Standalone ;
- compatibilité ancien/nouveau et pins.

## 8. Découpage en PR

| PR   | Contenu                                        | Dépend de |
| ---- | ---------------------------------------------- | --------- |
| M2-A | capabilities énergie + tests                   | M1        |
| M2-B | entity module `meross.energy` + tests          | M2-A      |
| M2-C | profil additionnel `mss310.v4` + goldens       | M2-B      |
| M2-D | profil additionnel `mss305.v4` + goldens       | M2-C      |
| M2-E | profil additionnel `mss110.v4` + goldens       | M2-D      |
| M2-F | moteur 3.1.0, activation gate et compatibilité | M2-C/D/E  |
| M2-G | release 5.1.0 / 2.1.0, changelogs, pins        | M2-F      |

Chaque PR conserve le schéma 3 fonctionnel.

## 9. Portes de sortie

M2 est terminé quand :

1. les quatre capabilities sont testées ;
2. `meross.energy` compile des entités identiques aux goldens ;
3. `mss110`, `mss305` et `mss310` schéma 4 sont chargés par le moteur 3.1 ;
4. l’intégration 5.0.0 saute les profils M2 ;
5. les `unique_id` MSS110/MSS305/MSS310 sont inchangés ;
6. les tests fonctionnels MSS110/MSS305/MSS310 passent ;
7. la parité schéma 3 / schéma 4 est **exacte** sur les trames de découverte
   et les `unique_id` pour les trois profils ;
8. le profil générique `mss` reste en schéma 3 ;
9. la validation testeur de chaque modèle est prononcée ou son activation
   reste bloquée ;
10. les releases 5.1.0 / 2.1.0 sont vertes ;
11. aucun profil d’une autre famille n’est activé.

## 10. Risques

| Risque                               | Impact                          | Parade                                      |
| ------------------------------------ | ------------------------------- | ------------------------------------------- |
| Échelles Electricity différentes     | mesures fausses                 | goldens par firmware, options de capability |
| Profil générique `mss` v4 trop large | activation de types non validés | reste en schéma 3 pendant M2                |
| Entité énergie ajoutée               | doublon HA                      | clés et classifiers identiques au schéma 3  |
| Ancienne intégration charge M2       | régression                      | `requires_engine >=3.1`                     |
| Rollback incomplet                   | entités indisponibles           | profil schéma 3 de repli                    |
| Pas de validation MSS310             | activation prématurée           | gate testeur explicite                      |

## 11. Note d’exécution

MSS310 a été activé comme parité stricte du profil schéma 3 déjà en
production. Sa validation matérielle reste suivie séparément par l’issue
[#45](https://github.com/mazkagaz/meross-local-cloud/issues/45) ; M3 ne doit
pas ajouter de nouvelle entité énergie sans parité ni validation.

## 12. Références

- [Roadmap — Schema 4](../ROADMAP.md)
- [ADR 003](../architecture/ADR-003-capability-modules.md)
- [ADR 004](../architecture/ADR-004-schema4-compatibility.md)
- [Contrat module/capability](../specs/CAPABILITY-MODULE-CONTRACT.md)
- [Compatibilité de release](../specs/RELEASE-COMPATIBILITY.md)
- [Fixtures appareils](../testing/DEVICE-FIXTURES.md)
- [Parité de migration schéma 3 → 4](../testing/SCHEMA4-MIGRATION-PARITY.md)
