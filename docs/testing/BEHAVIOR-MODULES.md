# Modules de comportement — plan de test

**Date : 2026-12-09, mise à jour 2026-12-10.**
**Statut : plan v1 ; modules energy/thermostat/hub/cover/garage livrés et
dormants. Le schéma 4 est suivi séparément.**
**Portée :** contrat de modules, compilation, runtime, compatibilité, hub,
non-régression et validation matérielle.

> **Schéma 4.** Ce plan couvre les modules v1. Les capabilities partagées, la
> compatibilité de release et les fixtures par appareil sont traitées dans
> [SCHEMA4-COMPATIBILITY](SCHEMA4-COMPATIBILITY.md) et
> [DEVICE-FIXTURES](DEVICE-FIXTURES.md).

## 1. Objectifs

Garantir que l’introduction des modules :

- ne régresse aucun profil ni aucune entité validée ;
- conserve les identités historiques ;
- respecte la propriété du profil sur ses namespaces et entités ;
- ne crée pas d’entité sans manifeste compatible ;
- couvre les comportements attendus de meross_lan ;
- reste testable dans le broker et l’intégration.

## 2. Tests du contrat

| ID    | Test                          | Critère                                        |
| ----- | ----------------------------- | ---------------------------------------------- |
| BM-T1 | Module factice                | `validate`, `compile`, `runtime` conformes     |
| BM-T2 | Module inconnu                | erreur explicite, aucune application partielle |
| BM-T3 | Option inconnue               | erreur explicite                               |
| BM-T4 | `requires` non satisfait      | module inactif, aucune entité                  |
| BM-T5 | Module non listé              | aucune contribution                            |
| BM-T6 | `requires_engine` insuffisant | module non chargé                              |
| BM-T7 | Collision de module           | erreur de compilation                          |
| BM-T8 | Registre fermé                | aucun chargement depuis `/data` ou un profil   |

## 3. Compilation

| ID     | Test                         | Critère                                            |
| ------ | ---------------------------- | -------------------------------------------------- |
| BM-C1  | Profil sans module           | compilation identique à l’existant                 |
| BM-C2  | Profil avec module           | entités et namespaces attendus                     |
| BM-C3  | Namespace du profil consommé | aucune modification de champs, contenu ou polling  |
| BM-C4  | Namespace ajouté par module  | propriétaire module, polling et `content` corrects |
| BM-C5  | Entité de module             | identité calculée par le moteur                    |
| BM-C6  | Entité du profil + même clé  | collision, erreur                                  |
| BM-C7  | `behavior.requires`          | filtre avant activation                            |
| BM-C8  | Abilities absentes           | aucun namespace/entité optionnel                   |
| BM-C9  | Manifeste compilé            | liste déterministe et reproductible                |
| BM-C10 | Ordre des modules            | aucun effet sémantique                             |

## 4. Runtime

| ID    | Test                  | Critère                                |
| ----- | --------------------- | -------------------------------------- |
| BM-R1 | Dispatch nominal      | valeurs mises à jour                   |
| BM-R2 | Namespace non possédé | module n’écrit pas hors de ses entités |
| BM-R3 | Commande module       | `CommandRequest` correct               |
| BM-R4 | Commande refusée      | erreur isolée, runtime stable          |
| BM-R5 | Erreur de module      | appareil isolé, autres modules intacts |
| BM-R6 | Polling module        | passe par le scheduler                 |
| BM-R7 | Snapshot              | état sérialisable et stable            |
| BM-R8 | Reprise               | état restauré sans doublon             |

## 5. Compatibilité

| ID    | Test                                  | Critère                                    |
| ----- | ------------------------------------- | ------------------------------------------ |
| BM-K1 | Ancien broker + nouvelle intégration  | profils sans module inchangés              |
| BM-K2 | Nouveau broker + ancienne intégration | profils incompatibles ignorés              |
| BM-K3 | Profil N-1                            | appareil fonctionnel, notification émise   |
| BM-K4 | Module absent                         | profil concerné non appliqué partiellement |
| BM-K5 | Hash de module différent              | incompatibilité détectée                   |
| BM-K6 | Notification N-1                      | message clair, dédupliqué, non bloquant    |
| BM-K7 | Manifeste signé                       | vérification avant application             |

## 6. Cycle de vie et identité

| ID    | Test                     | Critère                                 |
| ----- | ------------------------ | --------------------------------------- |
| BM-L1 | Entité validée           | identité inchangée                      |
| BM-L2 | Namespace absent         | entité indisponible, pas supprimée      |
| BM-L3 | Sous-appareil hors ligne | entité indisponible                     |
| BM-L4 | Ajout de module          | anciennes entités conservées            |
| BM-L5 | Dépréciation             | migration explicite, validation requise |
| BM-L6 | Redémarrage              | aucune recréation ni doublon            |
| BM-L7 | Diff compilé             | ajouts/retraits correctement signalés   |

## 7. Hub

| ID    | Test                    | Critère                            |
| ----- | ----------------------- | ---------------------------------- |
| BM-H1 | Templates statiques     | mêmes entités qu’avant             |
| BM-H2 | Découverte contrôlée    | uniquement templates enregistrés   |
| BM-H3 | Sous-appareil inconnu   | ignoré, aucune création arbitraire |
| BM-H4 | Sous-appareil découvert | identité stable                    |
| BM-H5 | Sous-appareil disparu   | indisponible, non supprimé         |
| BM-H6 | Redémarrage             | pas de recréation                  |
| BM-H7 | Rapport runtime         | séparé du diff de profil           |

## 8. Parité broker/cloud

| ID    | Test               | Critère                    |
| ----- | ------------------ | -------------------------- |
| BM-P1 | Compilation        | mêmes specs des deux côtés |
| BM-P2 | Registre           | mêmes versions et hashes   |
| BM-P3 | Golden frames      | mêmes états et valeurs     |
| BM-P4 | Profil sans module | aucun diff de comportement |

## 9. Validation matérielle

Pour chaque module pilote :

- capture `System.All` + `System.Ability` ;
- capture des namespaces utilisés ;
- vérification ON/OFF et commandes ;
- vérification des échelles ;
- vérification de l’état après reload et redémarrage ;
- absence de régression sur les entités validées ;
- comparaison avec meross_lan lorsque possible.

## 10. Portes de sortie

Un module ne peut être activé pour un appareil que si :

1. les tests du contrat passent ;
2. la compilation est déterministe ;
3. le manifeste compilé est stable ;
4. aucune identité ne change ;
5. les tests de compatibilité N/N-1 passent ;
6. la notification N-1 est testée ;
7. les tests broker/cloud passent ;
8. la validation matérielle est faite ;
9. la documentation de compétence est mise à jour.

## 11. Ordre des campagnes

1. module factice ;
2. module énergie sur un appareil pilote ;
3. module thermostat ;
4. module hub ;
5. modules volets/garage/lumières ;
6. généralisation.

Chaque campagne est indépendante et réversible.
