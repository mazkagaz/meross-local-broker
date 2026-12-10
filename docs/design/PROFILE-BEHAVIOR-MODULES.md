# Profils et modules de comportement — conception avant/après

**Date : 2026-12-09, mise à jour 2026-12-10.**
**Statut : décisions v1 ; les sous-modules internes sont remplacés par les
capabilities partagées du schéma 4.**
**Portée :** broker, moteur de profils partagé et intégration Home Assistant.

> **Suite :** [ADR 003](../architecture/ADR-003-capability-modules.md) et
> [ADR 004](../architecture/ADR-004-schema4-compatibility.md). Le schéma 4 est
> décrit dans [PROFILE-SCHEMA-4](../specs/PROFILE-SCHEMA-4.md) ; les modules
> internes ne sont plus la cible.

## 1. Objet

Documenter la cible qui permet de rapprocher le comportement du broker de
celui de meross_lan sans perdre les garanties du produit :

- catalogue central et signé ;
- profils sans code arbitraire ;
- identités stables ;
- séparation broker/intégration ;
- isolation des erreurs ;
- tests et reproductibilité.

Le document décrit l’existant, la cible, les décisions prises et les points
laissés à une décision ultérieure.

## 2. Architecture existante

```mermaid
flowchart LR
    subgraph Devices["Appareils Meross"]
        DEV["MQTT/TLS local"]
    end

    subgraph Broker["Broker local"]
        MQTT["MQTT/TLS 2001"]
        API["API HTTPS 2004"]
        CAT["Catalogue YAML<br/>+ surcharges"]
        SIGN["Validation + signature"]
        ADMIN["Admin / capture / tuning"]
        MQTT --> CAT
        CAT --> SIGN
        SIGN --> API
        ADMIN --> CAT
    end

    subgraph Integration["Intégration HA"]
        ADAPTER["Broker adapter"]
        REG["Registre profils"]
        MATCH["Matching"]
        COMP["Compilateur"]
        RUNTIME["Runtime + scheduler"]
        ENT["Entités HA"]
        ADAPTER --> REG
        REG --> MATCH
        MATCH --> COMP
        COMP --> RUNTIME
        COMP --> ENT
        RUNTIME --> ENT
    end

    DEV -->|"MQTT"| MQTT
    API -->|"catalogue signé"| ADAPTER
    RUNTIME -->|"polls / commandes"| MQTT
    ENT --> HA["Home Assistant"]
```

### Flux actuel

```mermaid
sequenceDiagram
    participant D as Appareil
    participant B as Broker
    participant I as Intégration
    participant E as Entités HA

    D->>B: System.All + System.Ability
    B->>I: descripteur + abilities
    I->>B: catalogue signé + révision
    I->>I: match(type, subtype, MAC, abilities)
    I->>I: compile(profil, abilities)
    I->>E: création des entités
    I->>D: polling / commandes
    D-->>I: PUSH / GETACK / SETACK
    I->>E: mise à jour d’état
```

### Limites de l’existant

| Limite                      | Conséquence                                                  |
| --------------------------- | ------------------------------------------------------------ |
| Schéma déclaratif seulement | une fonction absente du schéma exige une évolution du moteur |
| Entités statiques           | découverte dynamique impossible                              |
| Hubs statiques              | types absents (`ma151`) ignorés                              |
| Énergie générique           | pas d’équivalent complet de `ConsumptionH`/`ConsumptionX`    |
| Diff de profil seulement    | le comportement du moteur n’est pas visible dans le diff     |
| Profils sans modules        | les cas thermostat/configuration sont sous-couverts          |

## 3. Décisions validées

### D1 — Un seul moteur, plusieurs profils

- l’intégration embarque **une seule version de moteur** ;
- le broker peut servir plusieurs générations de profils compatibles ;
- le profil déclare `requires_engine` ;
- l’intégration filtre les profils incompatibles ;
- un profil de génération N-1 peut être utilisé ;
- l’intégration doit alors afficher un **message clair et une notification**
  demandant la mise à jour de l’intégration Meross Local Cloud.

Le multi-moteur embarqué est rejeté comme mécanisme permanent : il multiplierait
les matrices de test, les identités et les comportements possibles.

### D2 — Le profil est le point d’entrée des modules

- le profil déclare ses modules dans `behavior` ;
- un module non listé ne peut pas s’appliquer ;
- un module peut être listé mais ne rien produire si ses conditions ne sont pas
  remplies ;
- `behavior.requires.abilities` rend ces conditions explicites.

### D3 — Le profil est l’autorité

- une entité définie par le profil ne peut pas être remplacée par un module ;
- une collision de clé est une **erreur de compilation** ;
- le module ne peut pas modifier un namespace ou un polling appartenant au
  profil ;
- une migration d’une entité de base vers un module doit être explicite.

### D4 — Propriété des namespaces et du polling

| Namespace                  | Propriétaire | Règles                                                                               |
| -------------------------- | ------------ | ------------------------------------------------------------------------------------ |
| Déjà déclaré par le profil | profil       | le module le consomme en lecture ; il ne modifie ni champs, ni `content`, ni polling |
| Ajouté par le module       | module       | le module déclare méthodes, champs, `content`, polling et `requires`                 |
| Polling                    | propriétaire | aucun module ne force un polling plus rapide sur un namespace du profil              |

Un module peut demander un poll uniquement pour les namespaces qu’il possède.

### D5 — Cycle de vie sans régression

Pour un appareil validé :

- aucune suppression d’entité ;
- aucun renommage ;
- aucun changement d’identité ;
- aucun changement de plateforme ou de commandes existantes ;
- une entité peut devenir indisponible si l’appareil ou le namespace disparaît ;
- des entités peuvent être ajoutées ;
- une dépréciation doit être explicite, versionnée et validée.

### D6 — Manifeste de modules

Le catalogue signé expose un manifeste :

- version du moteur ;
- hash du registre ;
- nom, version, version minimale de moteur et hash de chaque module.

L’intégration vérifie ce manifeste avant d’appliquer un profil qui référence un
module.

### D7 — Diff compilé et découvertes runtime

- les entités déterministes sont comparées dans un **manifeste compilé** ;
- les sous-appareils découverts au runtime sont listés séparément ;
- aucune suppression automatique.

### D8 — Hub hybride

- les templates statiques restent dans le profil ;
- un module hub peut enregistrer des templates supplémentaires et découvrir des
  sous-appareils via des namespaces hub connus ;
- aucune découverte arbitraire ;
- un sous-appareil découvert n’est jamais recréé ni supprimé automatiquement.

### D9 — Ordre de mise en œuvre

1. contrat de modules et module factice ;
2. module énergie sur un pilote limité ;
3. module thermostat ;
4. module hub ;
5. modules volets, garage, lumières ;
6. généralisation mesurée aux autres familles.

Matter/BLE reste hors périmètre de cette évolution.

## 4. Architecture cible

```mermaid
flowchart LR
    subgraph Catalog["Catalogue broker"]
        PROF["Profils YAML<br/>profil noyau"]
        OVER["Surcharges"]
        MODREG["Registre de modules"]
        MAN["Manifeste<br/>modules + hashes"]
        SIGN["Signature Ed25519"]
        PROF --> SIGN
        OVER --> SIGN
        MODREG --> MAN
        MAN --> SIGN
    end

    subgraph Engine["Moteur partagé"]
        REG["Registre profils"]
        MATCH["Matching"]
        COMP["Compilateur"]
        MOD["Modules"]
        SPEC["Specs compilées"]
        REG --> MATCH
        MATCH --> COMP
        COMP --> MOD
        MOD --> SPEC
    end

    subgraph Runtime["Runtime"]
        SCHED["Scheduler"]
        DISP["Dispatch"]
        HUB["Découverte hub"]
        STATE["État + énergie"]
        SPEC --> SCHED
        SPEC --> DISP
        SPEC --> HUB
        DISP --> STATE
        HUB --> STATE
    end

    SIGN -->|"catalogue + manifeste"| REG
    STATE --> ENT["Entités HA"]
```

## 5. Compilation et runtime

```mermaid
sequenceDiagram
    participant B as Broker
    participant I as Intégration
    participant R as Registre
    participant C as Compilateur
    participant M as Module
    participant E as Entité HA

    B->>I: profils + manifeste signé
    I->>R: charger et vérifier
    I->>C: compile(profil, abilities)
    C->>M: validate(options)
    C->>M: compile(context, options)
    M-->>C: namespaces + entités + runtime
    C-->>I: specs + manifeste compilé
    I->>E: créer / mettre à jour
    E->>I: commande
    I->>M: handle_command
    M-->>I: CommandRequest
    I->>B: SET
```

## 6. Compatibilité et notification N-1

### Sélection

1. l’intégration charge le catalogue ;
2. elle filtre les profils dont `requires_engine` dépasse son moteur ;
3. elle matche les profils compatibles ;
4. si un profil plus récent aurait matché mais a été écarté, elle le signale ;
5. si un profil N-1 est utilisé, elle émet une notification non bloquante.

### Notification

La notification doit :

- demander la mise à jour de l’intégration Meross Local Cloud ;
- indiquer la version minimale requise ;
- être dédupliquée ;
- ne pas bloquer l’appareil ;
- ne contenir aucun secret ;
- être visible dans les diagnostics.

Aucun profil n’est appliqué partiellement.

### Manifeste

Le manifeste permet de détecter :

- un module absent ;
- une version incompatible ;
- un hash différent pour une même version ;
- un broker et une intégration désynchronisés.

Un profil qui dépend d’un module incompatible n’est pas appliqué partiellement.

## 7. Sélection des modules

```yaml
behavior:
  - name: meross.energy
    version: "1"
    requires:
      abilities: [Appliance.Control.Electricity]
    options:
      source: power
```

Règles :

- le profil liste les modules ;
- un module non listé ne s’applique jamais ;
- `requires` rend la condition visible ;
- une option inconnue est une erreur ;
- une collision est une erreur ;
- le module reçoit les abilities et les options validées.

## 8. Cycle de vie des entités

| Situation                | Comportement                                    |
| ------------------------ | ----------------------------------------------- |
| Nouvel appareil          | création normale                                |
| Nouvelle fonction        | ajout d’entités                                 |
| Namespace absent         | entité indisponible, jamais supprimée           |
| Sous-appareil hors ligne | entité indisponible                             |
| Module/profil mis à jour | ajouts seulement, sauf dépréciation explicite   |
| Erreur de conception     | migration exceptionnelle, versionnée et validée |
| Surcharge utilisateur    | responsabilité de l’utilisateur                 |

La visibilité par défaut des entités de configuration/diagnostic reste à
préciser dans le contrat de module.

## 9. Découverte hub

```mermaid
flowchart TD
    H["Hub"] --> P["Profil hub<br/>templates statiques"]
    H --> M["Module hub<br/>templates + discovery"]
    P --> E["Sous-appareils connus"]
    M --> D["Sous-appareil découvert"]
    D --> V["Validation template"]
    V --> ID["Identité stable"]
    ID --> E2["Entités runtime"]
    E2 --> R["Rapport runtime"]
```

Le périmètre exact des types et namespaces sera confirmé par le matériel avant
implémentation.

## 10. Risques

| Risque                        | Parade                                       |
| ----------------------------- | -------------------------------------------- |
| Complexité du contrat         | modules génériques, options limitées         |
| Divergence broker/intégration | manifeste signé et tests de parité           |
| Régression d’entités          | cycle de vie sans suppression, tests de diff |
| Découverte hub imprévisible   | templates enregistrés uniquement             |
| Dette de modules par modèle   | revue de conception, modules de famille      |
| Repli N-1 silencieux          | notification explicite                       |

## 11. Points différés

- visibilité par défaut des entités de configuration/diagnostic ;
- périmètre exact de la découverte hub ;
- premier appareil pilote du module énergie ;
- durée de la fenêtre N-1 ;
- détails du manifeste et de l’API de module.

Les documents de contrat et de test précisent les règles déjà arrêtées.
