# Compatibilité de release — schéma 4

- **Statut** : normatif pour M1–M4.
- **Décisions** : [ADR 004](../architecture/ADR-004-schema4-compatibility.md).
- **Portée** : intégration 5.0, broker 2.0, moteur 3.0, catalogue signé.

## 1. Versions

| Élément                   | Version                        |
| ------------------------- | ------------------------------ |
| Moteur / schéma de profil | 3.0.0 / 4                      |
| Intégration               | 5.0.0                          |
| Broker                    | 2.0.0                          |
| Catalogue                 | `schema_version: 2` (inchangé) |

## 2. Garde `requires_engine`

Tout profil schéma 4 porte :

```yaml
profile:
  requires_engine: ">=3.0"
```

Sans cette garde, le moteur 2.8 charge le profil et le compile partiellement
en ignorant `modules`. Le validateur, le linter et le générateur de catalogue
refusent un profil schéma 4 sans cette garde.

## 3. Matrice de compatibilité

| #   | Intégration | Broker | Moteur | Profils                       | Résultat attendu            |
| --- | ----------- | ------ | ------ | ----------------------------- | --------------------------- |
| 1   | 5.0         | 2.0    | 3.0    | schéma 3 + 4                  | paire recommandée           |
| 2   | 5.0         | 1.11   | 2.8    | schéma 3                      | legacy, doit fonctionner    |
| 3   | 4.1.7       | 1.11   | 2.8    | schéma 3                      | baseline                    |
| 4   | 4.1.7       | 2.0    | 2.8    | schéma 3 + 4                  | schéma 4 sauté, schéma 3 OK |
| 5   | 5.0         | 2.0    | 3.0    | schéma 3 seul                 | legacy via moteur 3.0       |
| 6   | 5.1         | 2.1    | 3.1    | schéma 4 pilote               | pilote M2                   |
| 7   | 5.0         | 2.0    | 3.0    | catalogue schéma 4            | interdit                    |
| 8   | 5.4         | 2.4    | 3.4    | schéma 4 + modules optionnels | modules optionnels          |
| 9   | non arbitrée | non arbitrée | 3.5 | schéma 4 + exceptions D2-A | aucune release déduite du bump moteur |

**Ligne moteur 3.5 — D2-A du 2027-01-02.** Le moteur courant de `main` est
**3.5.0** après le merge cloud #241 puis la resynchronisation broker. La ligne
ci-dessus ne désigne ni une intégration ni un broker publié : leurs versions
restent à arbitrer en préparation de release. Les documents de version sont
classifiés `main` / release publiée avant réécriture, au plus tard dans la
première PR de préparation de release suivant le merge broker D2-A et avant
tout tag associé.

## 4. Conditions de non-casse

1. Le catalogue reste en `schema_version: 2` en M1–M3.
2. Tout profil schéma 4 porte `requires_engine >=3.0`.
3. Le broker 2.0 sert aussi les profils schéma 3.
4. L’intégration 5.0 compile le schéma 3 via le chemin legacy.
5. M1 n’active aucun profil de production en schéma 4.
6. M2/M3 : un downgrade revient à un profil schéma 3 équivalent ; les entités
   schéma 4 deviennent indisponibles, jamais supprimées automatiquement.
7. Le manifeste moteur 3.0 peut déclencher une notification sur une
   intégration 4.1.x, même sans profil schéma 4. C’est attendu.
8. Les pins de release pointent vers des commits, pas des branches.
9. La configuration broker ne change pas en M1 ; sauvegarde/restauration
   testées.
10. Les identités d’entités ne changent pas pour le schéma 3.
11. Tout profil schéma 4 qui remplace un profil schéma 3 validé passe le test
    de [parité de migration](../testing/SCHEMA4-MIGRATION-PARITY.md) avant
    activation production.
12. Tout profil déclarant `optional` porte `requires_engine >=3.4.0` ; les
    moteurs antérieurs rejettent le profil.
13. Le moteur 3.5.0 conserve la grammaire de `requires_engine` / `min_engine`,
    la garde `optional >=3.4.0` et les profils YAML existants ; D2-A ne migre
    aucun profil de production.
14. D2-A change l’admission des exceptions et rend fail-closed une spec
    `exceptions.*.firmware` invalide : c’est une erreur de compilation
    intentionnelle. Une spec valide avec firmware device absent/malformed
    reste une non-correspondance sans erreur. Matching, early returns et
    `_apply_module_activations()` sont inchangés.
15. La synchronisation suit cloud d’abord, merge, puis pin broker et parité des
    fichiers partagés. Aucun numéro d’intégration/broker, tag ou changelog
    n’est déduit du seul bump moteur ; les documents O4 sont traités en
    préparation de release.

## 5. Ordre de release

1. figer le schéma et les outils côté cloud ;
2. commit cloud ;
3. synchroniser le broker et committer ;
4. mettre à jour les pins croisés ;
5. CI croisée et parité ;
6. taguer l’intégration 5.0.0, puis le broker 2.0.0.

Pins :

- release cloud : commit broker 2.0.0 ;
- release broker : commit cloud 5.0.0.

## 6. Découpage

| Étape       | Intégration | Broker | Moteur | Contenu                                                   |
| ----------- | ----------- | ------ | ------ | --------------------------------------------------------- |
| M1 socle    | 5.0.0       | 2.0.0  | 3.0.0  | schéma, manifestes, outils ; aucune activation production |
| M2 pilote   | 5.1.0       | 2.1.0  | 3.1.0  | toggle/onoff + energy ; MSS110/MSS305/MSS310              |
| M3 familles | 5.2.0       | 2.2.0  | 3.x    | light, thermostat, hub, cover, garage                     |
| M4 legacy   | 6.0.0       | 3.0.0  | 4.0    | retrait du chemin schéma 3                                |

## 7. Tests de non-régression

| Test                                  | Cas                                                    |
| ------------------------------------- | ------------------------------------------------------ |
| `test_schema4_requires_engine_guard`  | profil schéma 4 sans `requires_engine` → refus         |
| `test_optional_module_schema4`        | module optionnel actif/inactif, garde `>=3.4.0`        |
| `test_firmware_invalid_constraint_is_stable_and_fail_closed` | spec firmware invalide → erreur stable, `applied: false` |
| `test_observe_and_ignore_admission`   | observe/ignore et `abilities=None` dans le chemin public Docker |
| `test_old_engine_skips_schema4`       | moteur 2.8 + profil `>=3.0` → skip                     |
| `test_catalog_schema_stays_2`         | catalogue M1–M3 en schéma 2                            |
| `test_broker2_keeps_schema3_profiles` | broker 2.0 sert les profils schéma 3                   |
| `test_integration5_with_broker111`    | 5.0 + 1.11 → schéma 3 compilé                          |
| `test_old_integration_with_broker2`   | 4.1.7 + 2.0 → skip schéma 4, schéma 3 OK               |
| `test_downgrade_m1`                   | 5.0 → 4.1.7 sans perte d’entité                        |
| `test_downgrade_m2_rollback`          | pilote schéma 4 → profil schéma 3, entité indisponible |
| `test_release_pins_match`             | pins croisés cloud/broker                              |
| `test_entity_identity_goldens`        | `unique_id` inchangé pour schéma 3                     |

## 8. Cas explicitement non supportés

- intégration 4.1.x avec catalogue `schema_version: 4` ;
- profil schéma 4 sans `requires_engine >=3.0` ;
- broker 2.0 ne servant que le schéma 4 ;
- downgrade M2/M3 sans profil schéma 3 de repli ;
- mélange schéma 3/4 dans un même profil.

## 9. Rollback

- profil schéma 4 désactivable ;
- broker 2.0 conserve le chemin schéma 3 ;
- moteur 3.0 supporte les deux ;
- pas de suppression d’entité automatique ;
- migration documentée pour M4.

## 10. Références

- [ADR 004](../architecture/ADR-004-schema4-compatibility.md)
- [Tests de compatibilité](../testing/SCHEMA4-COMPATIBILITY.md)
- [Schéma de profil 4](PROFILE-SCHEMA-4.md)
