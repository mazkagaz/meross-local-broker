# ADR 003 — Capabilities partagées et modules d’entités

- **Statut** : accepté pour la conception ; implémentation non commencée.
- **Date** : 2026-12-10.
- **Portée** : broker, moteur de profils partagé, intégration Home Assistant.
- **Relation avec l’ADR 002** : l’étend et remplace partiellement sa description
  des sous-modules internes. L’ADR 002 reste la référence pour l’introduction
  des modules typés.

## Contexte

L’ADR 002 a introduit les modules de comportement typés pour couvrir l’énergie,
le thermostat, les hubs, les volets et le garage. Le corpus montre maintenant
que les mêmes fonctions apparaissent dans plusieurs familles :

- `Appliance.Control.ToggleX` dans 77 types et 16 familles ;
- `Appliance.Control.Light` dans 53 types et 12 familles ;
- `Appliance.Control.Electricity` dans 47 types et 8 familles ;
- `Appliance.Hub.Sensor.TempHum` et `Appliance.Hub.Mts100.*` dans 12 types ;
- `Appliance.Control.TimerX` / `TriggerX` dans 8 types.

Des sous-modules internes à chaque module dupliqueraient ces définitions. Le
profil doit pouvoir déclarer ce que l’appareil sait faire, les modules doivent
composer des capabilities partagées, et un profil exact doit pouvoir imposer
un choix observé sur son matériel.

## Décision

Adopter trois niveaux :

1. **entity module** — possède le type et le comportement d’une entité HA
   (`light`, `switch`, `climate`, `cover`, `sensor`, `hub`) ;
2. **capability partagée** — fournit des champs, des commandes et des
   conversions ; ne crée jamais d’entité ;
3. **variante** — option de capability, pas un nœud supplémentaire du graphe.

Le profil possède l’**identité** de l’entité (`key`, `platform`, `channel`,
`legacy_classifiers`). Le module possède le comportement. La capability possède
les champs et les commandes.

### Composition

- le module déclare ses capabilities dans un manifeste signé ;
- les capabilities sont partagées par plusieurs entity modules ;
- la composition est un **DAG** résolu au compile, pas au runtime ;
- profondeur maximale : 3 niveaux ;
- une capability ne compose pas d’autre capability en v1 ;
- les variantes sont des options ;
- les hubs sont des **templates** de sous-appareils, pas une hiérarchie de
  modules ;
- aucun module ne peut créer une entité qu’il ne déclare pas.

### Priorités et choix du profil

Chaque groupe exclusif peut déclarer plusieurs candidats avec une priorité.
L’algorithme est :

1. candidats du module ;
2. filtrage par abilities et exceptions ;
3. `enabled: false` du profil ;
4. `select` du profil, qui **force** le candidat ;
5. tri par priorité ;
6. le plus haut gagne ; égalité = erreur.

`priority` est le défaut automatique ; `select` est l’imposition explicite.
Un `select` hors du groupe ou incompatible avec les abilities est une erreur.

### Surcharges

- le profil peut surcharger les options, les paramètres et les définitions
  déclaratives ;
- la surcharge ne peut pas changer l’identité d’une entité ;
- une surcharge de comportement passe par un quirk, pas par une option ;
- les champs autorisés sont en liste blanche ;
- une option inconnue est une erreur.

### Exceptions et quirks

- les abilities manquantes ou tardives sont déclarées dans un bloc
  `exceptions` signé, avec `reason`, `evidence`, `firmware` et `activate` ;
- une exception ne décrit pas un comportement : c’est un fait ;
- un comportement non déclaratif est un **quirk** de module, versionné,
  fermé et testé ;
- les quirks transverses sont dans un petit registre global réservé
  (`device_clock`, `duplicate_send`, `message_order`, `tls_session`).

### Compatibilité

- le schéma de profil passe à **4** ;
- le catalogue reste en `schema_version: 2` ;
- un profil schéma 4 exige `requires_engine: ">=3.0"` ;
- le moteur 3.0 compile le schéma 3 (legacy) et le schéma 4 ;
- l’intégration 5.0 et le broker 2.0 sont la paire cible ;
- le broker 2.0 sert les profils schéma 3 et 4 ;
- un ancien moteur saute un profil schéma 4 grâce à `requires_engine` ;
- aucun profil de production n’est activé en schéma 4 avant le pilote M2.

## Conséquences

- le schéma 4, le manifeste de modules/capabilities et les outils CI doivent
  être figés avant le portage des familles ;
- le profil reste la source de l’identité et du matching ;
- les capabilities sont testées isolément et composées par les modules ;
- les goldens par appareil deviennent obligatoires ;
- la documentation de profil, de module et de compatibilité doit être séparée ;
- l’ADR 002 ne décrit plus les sous-modules internes comme cible.

## Alternatives rejetées

### Sous-modules internes à chaque module

Rejeté : duplication des mêmes capabilities dans 8 à 16 familles, dérive et
tests multipliés.

### Bijection `namespace = module`

Rejeté : un namespace peut nourrir plusieurs capabilities et une capability
peut consommer plusieurs namespaces.

### Runtime de capability propriétaire de l’entité

Rejeté : plusieurs propriétaires d’état, ordre des commandes ambigu, cycle de
vie difficile.

### Héritage de profil `extends`

Rejeté pour la v1 : précédence, cycles, versions et couplage caché. Les
profils exacts restent autonomes.

### Quirk global unique

Rejeté : couplage de release, rayon d’action trop large. Les quirks sont
module-scoped, avec un petit registre global réservé.

## Références

- [ADR 002 — Modules de comportement](ADR-002-behavior-modules.md)
- [ADR 004 — Schéma 4 et compatibilité](ADR-004-schema4-compatibility.md)
- [Schéma de profil 4](../specs/PROFILE-SCHEMA-4.md)
- [Contrat module/capability](../specs/CAPABILITY-MODULE-CONTRACT.md)
- [Exceptions et quirks](../specs/EXCEPTIONS-AND-QUIRKS.md)
- [Compatibilité de release](../specs/RELEASE-COMPATIBILITY.md)
