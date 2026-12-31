# Tests de compatibilité — schéma 4

- **Statut** : normatif pour M1–M4.
- **Référence** : [RELEASE-COMPATIBILITY](../specs/RELEASE-COMPATIBILITY.md).

## 1. Matrice exécutée

Chaque release M1–M4 exécute :

| Cas | Intégration | Broker | Moteur | Attendu            |
| --- | ----------- | ------ | ------ | ------------------ |
| A   | 5.0         | 2.0    | 3.0    | schéma 3 + 4       |
| B   | 5.0         | 1.11   | 2.8    | schéma 3           |
| C   | 4.1.7       | 1.11   | 2.8    | baseline           |
| D   | 4.1.7       | 2.0    | 2.8    | schéma 4 sauté     |
| E   | 5.0         | 2.0    | 3.0    | schéma 3 seul      |
| F   | 5.0         | 2.0    | 3.0    | schéma 4 seul      |
| G   | 5.0         | 2.0    | 3.0    | catalogue 4 refusé |

## 2. Tests bloquants

- `test_schema4_requires_engine_guard` : profil schéma 4 sans garde → refus ;
- `test_old_engine_skips_schema4` : moteur 2.8 + `>=3.0` → skip ;
- `test_old_engine_compiles_without_guard` : vérifie le comportement dangereux
  et interdit le profil ;
- `test_catalog_schema_stays_2` : catalogue en schéma 2 ;
- `test_broker2_keeps_schema3_profiles` : profils schéma 3 présents ;
- `test_integration5_with_broker111` : compilation schéma 3 ;
- `test_old_integration_with_broker2` : skip schéma 4, schéma 3 OK ;
- `test_downgrade_m1` : aucune perte d’entité ;
- `test_downgrade_m2_rollback` : profil schéma 3 de repli ;
- `test_release_pins_match` : pins croisés ;
- `test_entity_identity_goldens` : `unique_id` inchangé.

## 3. Procédure

1. compiler le catalogue broker épinglé avec l’intégration cible ;
2. vérifier les profils chargés/sautés et les notifications ;
3. comparer les entités, commandes et `unique_id` aux goldens ;
4. vérifier la signature Ed25519 du catalogue, sans en déduire une
   couverture sémantique ;
5. exécuter la matrice N/N-1 ;
6. archiver avec la release les rapports de tests et le manifeste
   d’evidence (`manifest.json`) produits par le workflow de release.

Le `coverage_hash`, les gates de couverture sémantique et l’archivage d’un
rapport `coverage-v1` ne sont pas des contrôles actuels de cette procédure :
ils restent la cible du chantier C (A4/S4-7), décrite dans
[COVERAGE-MATRIX](../specs/COVERAGE-MATRIX.md).

## 4. Échecs attendus

Un test de compatibilité échoue si :

- un profil schéma 4 est chargé par un moteur 2.8 ;
- le catalogue change de schéma majeur ;
- un profil schéma 3 disparaît du broker 2.0 ;
- une entité ou un `unique_id` change sans migration ;
- un pin pointe vers une branche ou un commit instable ;
- une ancienne intégration compile un profil schéma 4.

## 5. Références

- [ADR 004](../architecture/ADR-004-schema4-compatibility.md)
- [RELEASE-COMPATIBILITY](../specs/RELEASE-COMPATIBILITY.md)
- [Fixtures appareils](DEVICE-FIXTURES.md)
