# H3/H4 — suivi post-redressement

Statut : `H3_REOPENED` — audit code/specs corrigé ; H3 en attente des inputs ; H4 non autorisé.
Date : 2026-12-13
Référence : `M3.2-SPEC-ALIGNMENT.md` §4.5–4.6.

## Règles

- H3 reprend après GC7, avec les inputs matériels requis ;
- H4 ne démarre qu’après H3 et sur instruction explicite ;
- la release de correction 5.3.0 / 2.3.0 a été publiée hors H3/H4 ;
- aucune release H1+H2+H3+H4 n’est forcée avant H3 ;
- le tag `v5.2.3` et la branche `release/5.2.3` restent inchangés ;
- les actions E9-FUT sont suivies ici.

## H3 — validation matérielle et captures

| ID    | Action                                        | Dépendance | Statut         | Preuve                                       |
| ----- | --------------------------------------------- | ---------- | -------------- | -------------------------------------------- |
| H3-01 | Validation matérielle MSS/MTS/MSG/MSH/MRS/MSL | GC7        | WAITING_INPUTS | audit corrigé ; appareils/captures à fournir |
| H3-02 | Captures ConsumptionX/H                       | H3-01      | WAITING_INPUTS | captures à fournir                           |
| H3-03 | Captures Schedule/ScheduleB                   | H3-01      | WAITING_INPUTS | captures à fournir                           |
| H3-04 | Décision MultipleConfig                       | H3-02/03   | NOT-STARTED    | décision tracée                              |

## H3 — prérequis d’exécution

L’audit code/specs `FAIL` a été corrigé par le plan de correction et la release
5.3.0 / 2.3.0. H3 est désormais limité par les inputs matériels.

Les validations matérielles nécessitent des appareils ou des captures fournis
par le user :

```text
MSS / MTS / MSG / MSH / MRS / MSL
ConsumptionX / ConsumptionH
Schedule / ScheduleB
```

Sans ces éléments, H3-01 reste `WAITING_INPUTS` ; aucune validation ne doit être
inventée.

## H4 — portes de sortie

| ID    | Action                                         | Dépendance | Statut        | Preuve                                           |
| ----- | ---------------------------------------------- | ---------- | ------------- | ------------------------------------------------ |
| H4-01 | Versions et changelogs H1+H2+H3+H4             | H3         | NOT-STARTED   | diff versions/changelogs                         |
| H4-02 | Release cloud depuis `main`, version > `5.2.3` | H4-01      | DONE-SEPARATE | release 5.3.0 hors H4 ; H4 reste dépendant de H3 |
| H4-03 | Suppression de `TWO-LINES`                     | H4-02      | NOT-STARTED   | README/ROADMAP alignés                           |
| H4-04 | Publication broker signée cosign               | H4-02      | NOT-STARTED   | run + digest + cosign verify                     |
| H4-05 | Décision sur `release/5.2.3`                   | H4-02      | NOT-STARTED   | décision tracée                                  |

## Actions E9 reprises

| ID        | Action                             | Jalon     | Statut     |
| --------- | ---------------------------------- | --------- | ---------- | --------------------- |
| E9-FUT-01 | Conserver tag/branche release      | permanent | ACTIVE     |
| E9-FUT-02 | `main` reste 5.2.2 jusqu’à release | H4-02     | SUPERSEDED | release 5.3.0 publiée |
| E9-FUT-03 | `TWO-LINES` documenté              | E9        | COMPLETED  |
| E9-FUT-04 | Release cloud > 5.2.3              | H4-02     | DONE       | v5.3.0                |
| E9-FUT-05 | Supprimer `TWO-LINES`              | H4-03     | OPEN       |
| E9-FUT-06 | Broker signé                       | H4-04     | OPEN       |
| E9-FUT-07 | Ne pas déplacer `v5.2.3`           | permanent | ACTIVE     |
| E9-FUT-08 | Sort de `release/5.2.3`            | H4-05     | OPEN       |
| E9-FUT-09 | Transfert M3.2/H3-H4               | E10       | COMPLETED  |

## Release de correction

```text
cloud  : v5.3.0, 90ec751
broker : v2.3.0, 666d161
pin    : 8ad2411
H3/H4  : hors release
```

## État

```text
H3 : H3_REOPENED — WAITING_INPUTS
H4 : NOT-STARTED
G8 : validé
GC7 : non demandé
release H1+H2+H3+H4 : aucune
```
