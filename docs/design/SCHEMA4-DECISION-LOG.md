# Journal des décisions — schéma 4

- **Date** : 2026-12-10.
- **Statut** : décisions de conception validées ; implémentation non commencée.
- **Portée** : broker, moteur partagé, intégration, pairer.
- **Documents normatifs** : [ADR 003](../architecture/ADR-003-capability-modules.md),
  [ADR 004](../architecture/ADR-004-schema4-compatibility.md).

Ce journal distille les décisions du dossier de conception. Il ne remplace pas
les ADR ni les spécifications.

## 1. Architecture

| ID   | Décision                                                             | Statut |
| ---- | -------------------------------------------------------------------- | ------ |
| 14.1 | Profils exacts autonomes ; pas d’`extends` en v1                     | validé |
| 14.2 | DAG de capabilities partagées ; profondeur max 3 ; hubs en templates | validé |
| 14.3 | Surcharges hybrides, liste blanche, identité figée                   | validé |
| 14.4 | Exceptions signées pour les abilities runtime                        | validé |
| 14.5 | Registre de quirks fermé par module + global réservé                 | validé |
| 14.6 | Nommage mixte `meross.cap.*`, `meross.proto.*`, `meross.<module>.*`  | validé |
| 14.7 | Entité créée si active + fenêtre de dépréciation                     | validé |
| 14.8 | Support N et N-1 majeures                                            | validé |

## 2. Schéma et contrats

| ID    | Décision                                                                            | Statut |
| ----- | ----------------------------------------------------------------------------------- | ------ |
| 17.1  | Schéma 4, bloc `modules`, `schema_version: 4`                                       | validé |
| 17.2  | Composition statique, groupes, priorités, `select`                                  | validé |
| 17.3  | Profil propriétaire de l’identité ; module du comportement ; capability sans entité | validé |
| 17.4  | Contrat de capability versionné + CI de compatibilité                               | validé |
| 17.5  | Liste initiale des capabilities partagées                                           | validé |
| 17.6  | Exceptions : preuve, firmware, observabilité, options                               | validé |
| 17.7  | Quirks : manifeste, portée, tests, registre global                                  | validé |
| 17.8  | Nommage, promotion, alias                                                           | validé |
| 17.9  | Migration M0–M4 et tests par appareil                                               | validé |
| 17.10 | Couverture, statuts et gates CI                                                     | validé |
| 17.11 | Abilities : 15 s par défaut, 30 s en escalade, états distincts                      | validé |
| 17.12 | Dépréciation deux majeures, nettoyage déclenché par le user                         | validé |
| 17.13 | Tests unitaires, goldens, matrice, négatifs                                         | validé |
| 17.14 | Intégration 5.0 / broker 2.0 / moteur 3.0 / schéma 4                                | validé |

## 3. Implémentation

| ID   | Décision                                               | Statut |
| ---- | ------------------------------------------------------ | ------ |
| 16.1 | Manifestes Python typés + JSON généré                  | validé |
| 16.2 | Capabilities pures + runtime dans l’entity module      | validé |
| 16.3 | Sous-ensemble JSON Schema étendu ; options séparées    | validé |
| 16.4 | `EntityPlan` intermédiaire puis `EntitySpec`           | validé |
| 16.5 | Rapport de couverture JSON canonique + Markdown        | validé |
| 16.6 | Signature du catalogue complet                         | validé |
| 16.7 | Double compilateur v3/v4, primitives partagées         | validé |
| 16.8 | Releases M1–M4, pins croisés, matrice de compatibilité | validé |

## 4. Règles issues de la vérification

- le catalogue reste en `schema_version: 2` en M1–M3 ;
- tout profil schéma 4 porte `requires_engine: ">=3.0"` ;
- le broker 2.0 sert les profils schéma 3 et 4 ;
- l’intégration 5.0 compile le schéma 3 ;
- M1 n’active aucun profil de production en schéma 4 ;
- aucun `unique_id` ne change ;
- aucune suppression automatique d’entité ;
- les pins pointent vers des commits.

## 5. Références

- [ADR 003](../architecture/ADR-003-capability-modules.md)
- [ADR 004](../architecture/ADR-004-schema4-compatibility.md)
- [Schéma de profil 4](../specs/PROFILE-SCHEMA-4.md)
- [Contrat module/capability](../specs/CAPABILITY-MODULE-CONTRACT.md)
- [Compatibilité de release](../specs/RELEASE-COMPATIBILITY.md)
- [Couverture](../specs/COVERAGE-MATRIX.md)
