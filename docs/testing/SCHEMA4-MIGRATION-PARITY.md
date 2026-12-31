# Parité de migration schéma 3 → schéma 4

- **Statut** : normatif pour toute activation d’un profil schéma 4.
- **Portée** : broker, moteur partagé, intégration, fixtures.
- **Principe** : aucun profil schéma 4 ne remplace un profil schéma 3 validé
  sans une preuve de parité stricte.

## 1. Règle

Pour **chaque** profil schéma 4 qui remplace un profil schéma 3 validé, la CI
doit exécuter un test de migration qui produit **deux jeux d’entités
parfaitement identiques** à partir du même fait set.

Un profil est considéré validé s’il est :

- `validated` dans les fixtures ;
- validé matériellement (D5/testeur) ;
- ou utilisé comme référence de migration par une famille déjà validée.

Un profil seulement `reported` ou `in-progress` ne peut pas servir de base à
une activation production sans validation explicite.

## 2. Ce que le test doit faire

1. charger les trames `System.All` et `System.Ability` d’un MSS/appareil
   concerné, depuis une capture ou un simulateur qui rejoue les mêmes trames ;
2. laisser l’adapter découvrir :
   - le type, le sous-type, le firmware ;
   - les abilities ;
   - le digest et les namespaces observés ;

Ces éléments sont des observations de parité ; ils ne reconstituent pas les
abilities et ne choisissent aucun fallback. `payload.all.digest` conserve ses
usages distincts pour les hubs, sous-appareils et canaux.

3. compiler le profil **schéma 3** avec ce fait set ;
4. compiler le profil **schéma 4** avec le **même** fait set ;
5. normaliser les deux résultats ;
6. comparer strictement.

## 3. Comparaison obligatoire

| Élément                 | Règle                                          |
| ----------------------- | ---------------------------------------------- |
| clés d’entité           | identiques                                     |
| plateformes             | identiques                                     |
| canaux                  | identiques                                     |
| classifiers historiques | identiques                                     |
| noms et métadonnées     | identiques                                     |
| champs d’état           | identiques, y compris chemins et échelles      |
| commandes               | identiques, payload compris                    |
| polling / namespaces    | identiques                                     |
| `unique_id` cloud       | identiques                                     |
| entités créées          | même ensemble, même disponibilité              |
| sous-appareils          | mêmes templates, types, entités et classifiers |

La provenance (`module`, `capability`, version) est exclue de la comparaison
fonctionnelle, mais conservée dans le rapport.

## 4. Cas obligatoires

- abilities complètes ;
- abilities vides ;
- absence d’une ability optionnelle (par exemple Electricity) ;
- variantes de firmware connues ;
- ancienne intégration qui saute le profil schéma 4 ;
- intégration cible qui charge le profil schéma 4 ;
- rollback vers le profil schéma 3 ;
- runtime et sous-appareils lorsqu’ils existent ;
- cas dégradés : offline, namespace absent, payload incomplet et reconnexion.

Les cas `abilities_partial` sont différés (D3) tant qu’un référentiel de
complétude et un consommateur ne sont pas actés. Une fixture peut documenter un
sous-ensemble d’abilities pour vérifier la parité, sans le nommer
`abilities_partial` ni en déduire un fallback digest.

## 5. Fixtures

```text
tests/fixtures/migrations/<profil>/
├── frames.jsonl          # System.All, System.Ability, digest/PUSH : observations brutes
├── ability.json          # fait set attendu après découverte, jamais déduit du digest
├── v3_profile.yaml       # profil schéma 3 de référence
├── v4_profile.yaml       # profil schéma 4 candidat
├── expected_entities.json
├── expected_commands.json
└── expected_unique_ids.json
```

Les goldens sont générés depuis le compilateur schéma 3, puis comparés au
résultat schéma 4. Ils ne sont jamais recopiés à la main.

## 6. CI

- un test de migration par profil activé ;
- le test est bloquant avant toute activation production ;
- un diff d’entité, de commande, de classifier ou de `unique_id` fait échouer
  la PR ;
- le rapport indique le premier chemin divergent ;
- le test tourne côté broker (EntitySpec) et côté cloud (`unique_id`).

## 7. Différence intentionnelle

Une différence n’est acceptable que si :

- elle est explicitement décidée et documentée ;
- elle est justifiée par un changement de comportement voulu ;
- elle touche une version majeure de profil ;
- elle est accompagnée d’une note de migration utilisateur ;
- elle est exclue du gate « migration sans friction » avec une référence.

Une différence non documentée est un bug de migration.

## 8. Règle M3

Chaque nouveau profil schéma 4, **même s’il n’est pas encore publié**, doit
prouver qu’il reproduit le profil schéma 3 de référence. La comparaison porte
aussi sur les runtimes, les commandes dépendantes de plusieurs champs et les
templates de sous-appareils.

La parité structurelle ne vaut pas validation matérielle. Un profil M3 n’est
publié dans le catalogue qu’après validation du modèle ; les profils dormants
restent des fixtures et ne sont jamais matchés en production.

## 9. Périmètre M2

- `meross.mss110` : obligatoire avant activation ; référence ToggleX seule,
  sans entité énergie ;
- `meross.mss305` : obligatoire avant activation ;
- `meross.mss310` : obligatoire avant activation ;
- `meross.mss` générique : reste en schéma 3 pendant M2 et ne sera activé
  qu’après parité de tous les types qu’il matche ;
- les autres familles suivront la même règle en M3.

## 10. Références

- [Fixtures et non-régression par appareil](DEVICE-FIXTURES.md)
- [Compatibilité de release](../specs/RELEASE-COMPATIBILITY.md)
- [Plan M2](../design/M2-PLAN.md)
