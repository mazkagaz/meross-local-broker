# Politique d’échec CI

Cette politique s’applique aux trois dépôts.

## Règles

1. **Runs remplacés** : un nouveau commit sur la même branche ou PR annule le
   run précédent via `concurrency` + `cancel-in-progress`. Cela évite de
   poursuivre un résultat devenu obsolète.
2. **Dépendances** : un job qui dépend d’un job échoué est arrêté par `needs`.
   Il ne doit pas tenter de produire un résultat partiel.
3. **Validations indépendantes** : Tests, Lint, Docs, Roadmap et les autres
   checks indépendants continuent après l’échec d’un voisin. Le signal complet
   permet de corriger plusieurs problèmes en une passe.
4. **Matrices** : `fail-fast: false` pour les architectures et les fuseaux.
   Une erreur sur amd64 ne doit pas cacher un résultat aarch64, et inversement.
   Les deux résultats restent agrégés par le job de qualité.
5. **Gate final** : `Quality`/`Runtime` agrègent les jobs et le gate final ne
   passe jamais au vert si un check requis a échoué. Un job `skipped` n’est
   accepté que lorsqu’il est explicitement conditionné par les changements.
6. **Release** : le signal complet est obligatoire. On n’annule pas les
   validations indépendantes après le premier échec.

## Ce qu’on n’active pas

- pas de `fail-fast` global sur des validations indépendantes ;
- pas de gate qui transforme un job non exécuté en succès ;
- pas de reprise automatique d’un job après un échec de build.

La concurrence annule les runs **obsolètes**, pas les runs qui échouent.

## Budgets de durée

Les gates relisent les durées des jobs du run courant via l’API Actions et
émettent un `::warning` informatif en cas de dépassement. Un dépassement ne
bloque pas le gate.

| Dépôt  | Job                      | Budget |
| ------ | ------------------------ | -----: |
| Broker | Tests                    |  240 s |
| Broker | Tests (Europe/Paris)     |  180 s |
| Broker | Tests (America/New_York) |  150 s |
| Broker | E2E Docker               |  180 s |
| Broker | Supervisor               |  180 s |
| Broker | Standalone               |  120 s |
| Broker | Web UI                   |  120 s |
| Broker | Image                    |  300 s |
| Broker | Lint                     |   60 s |
| Cloud  | Tests                    |  120 s |
| Cloud  | Hassfest                 |   60 s |
| Pairer | Build                    |  120 s |
| Pairer | Package                  |  140 s |
| Pairer | Android smoke            |  240 s |

Les jobs courts (Quality, CI, Docs, Roadmap, etc.) ont un budget de 30 s.
Les budgets sont des seuils d’alerte, pas des timeouts.
