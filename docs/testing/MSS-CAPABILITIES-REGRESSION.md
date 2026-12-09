# MSS capabilities — plan de non-régression

**Statut : MSP-3 livré ; MSP-4 en cours de validation matérielle.**
**Date : 2026-12-09.**

> Campagne MSS620 : sollicitation testeur envoyée le 2026-12-09. Le profil
> `mss.optional` est livré dans le broker 1.10.5 ; aucune validation
> matérielle n’est encore prononcée.

> **Évolution 2026-12-09.** Le plan général des modules de comportement est
> dans [BEHAVIOR-MODULES](BEHAVIOR-MODULES.md). Le plan MSS620 reste suivi
> séparément.

## Objectif

Garantir qu’une release intermédiaire du support `mss` optionnel ne modifie
aucun profil existant et reste compatible avec une intégration plus ancienne.

Le plan couvre les deux dépôts : broker et intégration.

## Matrice de compatibilité

| Broker                         | Intégration                   | Comportement attendu                                       |
| ------------------------------ | ----------------------------- | ---------------------------------------------------------- |
| ancien                         | ancienne                      | comportement actuel inchangé                               |
| nouveau, sans profil optionnel | ancienne                      | catalogue identique, aucun changement                      |
| nouveau, avec profil optionnel | ancienne                      | `mss.optional` ignoré par `requires_engine`, `mss` utilisé |
| nouveau, avec profil optionnel | nouvelle                      | `mss.optional` sélectionné si abilities, sinon `mss`       |
| nouveau                        | nouvelle, profil exact MSS620 | profil exact prioritaire                                   |

## Tests broker

| ID       | Test                                      | Critère                                      |
| -------- | ----------------------------------------- | -------------------------------------------- |
| T-MSS-B1 | Lint de tous les profils                  | 0 erreur, 0 warning                          |
| T-MSS-B2 | Compilation de tous les profils existants | entités, namespaces et polling inchangés     |
| T-MSS-B3 | Matching MSS110/MSS305/MSS310/MSXH0       | mêmes profils qu’avant                       |
| T-MSS-B4 | `mss.optional` avec `Electricity`         | profil optionnel sélectionné                 |
| T-MSS-B5 | `mss.optional` sans `Electricity`         | `mss` sélectionné, aucune entité électrique  |
| T-MSS-B6 | abilities vides                           | aucun profil MSS, comportement actuel        |
| T-MSS-B7 | profil exact MSS620                       | priorité sur `mss.optional`                  |
| T-MSS-B8 | `requires_engine` trop récent             | profil optionnel ignoré, catalogue non cassé |

## Tests intégration

| ID       | Test                                     | Critère                                              |
| -------- | ---------------------------------------- | ---------------------------------------------------- |
| T-MSS-C1 | Registre avec ancien moteur              | `mss.optional` dans `skipped_profiles`, `mss` chargé |
| T-MSS-C2 | Compilation sans ability                 | aucune entité et aucun polling `Electricity`         |
| T-MSS-C3 | Compilation avec ability                 | entités `power`/`voltage`/`current` présentes        |
| T-MSS-C4 | Unique IDs                               | identiques à ceux du profil générique                |
| T-MSS-C5 | Profils exacts                           | `mss305`/`mss310` inchangés                          |
| T-MSS-C6 | Parité broker/cloud                      | fixture et sortie compilée identiques                |
| T-MSS-C7 | Ancien catalogue                         | aucun champ `requires` requis                        |
| T-MSS-C8 | Nouveau catalogue + ancienne intégration | aucune entité optionnelle créée                      |

## Tests fonctionnels

| ID       | Test                                       | Critère                                     |
| -------- | ------------------------------------------ | ------------------------------------------- |
| T-MSS-F1 | MSS620 simulé avec `ToggleX + Electricity` | switch + entités électriques                |
| T-MSS-F2 | MSS620 simulé sans `Electricity`           | switch seulement                            |
| T-MSS-F3 | MSS310/MSS305/MSS110                       | aucune régression d’entités ni de commandes |
| T-MSS-F4 | Capture MSS620 réelle                      | abilities, ON/OFF et payload vérifiés       |
| T-MSS-F5 | Polling                                    | aucun GET `Electricity` sans ability        |

## Portes de release

Chaque release intermédiaire doit passer :

1. tests broker complets ;
2. tests cloud complets ;
3. tests Angular si l’UI est touchée ;
4. lint des profils et parité broker/cloud ;
5. preflight local ;
6. CI PR complète ;
7. CI post-merge ;
8. tag et release seulement après ces étapes.

## Ordre des releases

1. **Intégration** : support `requires` et priorité de matching, sans profil.
2. **Broker** : synchronisation moteur et schéma, sans profil.
3. **Broker** : `mss.optional` avec `requires_engine`, `mss` inchangé.
4. **Validation MSS620** par capture réelle.
5. **Nettoyage différé** : fusion dans `mss` seulement après politique de
   version minimale d’intégration.

Aucune release ne doit modifier `mss` directement avant l’étape 5.
