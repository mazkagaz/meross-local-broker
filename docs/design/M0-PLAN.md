# Plan M0 — socle contractuel et outillage schéma 4

- **Statut** : plan de conception ; aucun code métier.
- **Date** : 2026-12-10.
- **Portée** : broker, moteur partagé, CI, fixtures ; intégration en lecture.
- **Décisions** : [ADR 003](../architecture/ADR-003-capability-modules.md),
  [ADR 004](../architecture/ADR-004-schema4-compatibility.md).
- **Spécifications** : [PROFILE-SCHEMA-4](../specs/PROFILE-SCHEMA-4.md),
  [CAPABILITY-MODULE-CONTRACT](../specs/CAPABILITY-MODULE-CONTRACT.md),
  [RELEASE-COMPATIBILITY](../specs/RELEASE-COMPATIBILITY.md),
  [COVERAGE-MATRIX](../specs/COVERAGE-MATRIX.md).

## 1. Objectif

Figer le socle du schéma 4 et poser les garde-fous qui rendent M1 sûr :

- schémas validés en CI ;
- manifeste moteur généré et vérifiable ;
- compatibilité parent/capability contrôlée ;
- couverture et fixtures obligatoires ;
- compatibilité ancien/nouveau moteur testée.

M0 ne livre **aucune capability de production** et ne modifie **aucun profil**.

## 2. Périmètre

### Inclus

- validation des schémas JSON ;
- génération et vérification du manifeste moteur ;
- garde `requires_engine` ;
- outillage de compatibilité capability/parent ;
- outillage de couverture ;
- fixtures et goldens par appareil ;
- tests de matrice ancien/nouveau ;
- branchement CI et documentation de sortie.

### Exclu

- moteur 3.0 complet et runtime des capabilities ;
- profils schéma 4 de production ;
- activation M2 ;
- releases 5.0.0 / 2.0.0 / 3.0.0 ;
- UI Tuning schéma 4 ;
- migration des familles.

## 3. Entrées déjà fusionnées

- ADR 003 et ADR 004 ;
- schéma de profil 4 ;
- contrat module/capability ;
- exceptions et quirks ;
- compatibilité de release ;
- matrice de couverture ;
- schémas JSON ;
- plan de test de compatibilité ;
- plan de fixtures.

M0 part de ces documents ; il ne les réécrit pas.

## 4. Lots

### M0.1 — Validation des schémas

**But.** Aucun profil ou manifeste invalide ne peut entrer dans le catalogue.

Livrables :

- `tools/check_json_schemas.py` ou tests équivalents ;
- validation des schémas avec `Draft202012Validator.check_schema` ;
- profils d’exemple valides : profil, module, capability, manifeste, couverture ;
- refus d’un profil schéma 4 sans `profile.requires_engine >=3.0` ;
- refus d’un `select` hors groupe ;
- refus d’une capability avec `provides.entities` ;
- test d’un profil schéma 3 legacy toujours accepté.

Critères :

- un schéma invalide fait échouer la CI ;
- un exemple invalide est rejeté avec un chemin d’erreur lisible ;
- un exemple valide passe.

### M0.2 — Manifeste moteur

**But.** Générer un manifeste déterministe, prêt à être signé.

Livrables :

- extension de `ModuleDefinition` / `ModuleRegistry` avec les champs du
  schéma 4 (`composes`, capabilities, `contract_hash`, quirks) ;
- générateur `tools/generate_engine_manifest.py` ;
- vérificateur `tools/check_engine_manifest.py` ;
- manifeste JSON généré, jamais édité à la main ;
- hash de contrat normalisé ;
- hash de couverture (placeholder tant que M1 n’existe pas) ;
- test de déterminisme : deux générations donnent le même JSON.

Critères :

- le manifeste généré correspond au code ;
- un manifeste modifié à la main est refusé ;
- le fingerprint est stable ;
- le manifeste est couvert par la signature du catalogue.

### M0.3 — Compatibilité capability / parent

**But.** Détecter une rupture avant qu’elle n’atteigne un profil.

Livrables :

- `tools/check_capability_compat.py` ;
- diff de contrat base → PR : additif ou cassant ;
- refus d’une suppression/renommage/changement de type sans majeure ;
- matrice parents N/N-1 × capabilities ;
- matrice inverse ;
- compilation de profils synthétiques ;
- comparaison des goldens entités/commandes/`unique_id` ;
- vérification du hash de contrat et de la parité broker/intégration.

Critères :

- une rupture sans majeure échoue ;
- un ajout mineur passe sans changer les goldens ;
- un parent ancien compile avec la capability courante ;
- un parent courant compile avec l’ancienne capability.

### M0.4 — Couverture

**But.** Rendre les trous de couverture visibles et bloquants.

Livrables :

- `tools/check_coverage.py` ;
- entrées : manifeste, catalogue, inventaire des namespaces, fixtures ;
- statuts `covered/infrastructure/exception/unsupported/unknown/deprecated` ;
- rapport JSON canonique + Markdown généré ;
- hash de couverture ;
- gates : `unknown` interdit sur un profil de production, `unsupported`
  motivé, namespace absent de l’inventaire refusé.

Critères :

- le rapport est reproductible ;
- un namespace de production inconnu fait échouer la CI ;
- un `unsupported` sans preuve échoue ;
- le hash est stable hors champs volatils.

### M0.5 — Fixtures et goldens

**But.** Garantir qu’aucun appareil existant ne régresse.

Livrables :

- arborescence `tests/fixtures/devices/<type>/` ;
- fixtures pour tous les profils existants ;
- statuts `validated/in-progress/reported/unsupported` ;
- broker : goldens `expected_entities.json`, `expected_commands.json` ;
- cloud : `tests/fixtures/unique_ids/<profil>.json`, car le `unique_id`
  dépend de l’UUID appareil et des règles HA ;
- baseline générée depuis le compilateur schéma 3 actuel ;
- waivers motivés pour les appareils non couverts.

Critères :

- tous les profils existants ont une fixture ou un waiver ;
- la baseline est identique avant/après M0 ;
- un diff d’entité/commande côté broker et un diff de `unique_id` côté cloud
  exigent une revue ;
- les appareils `validated` ne régressent pas.

### M0.6 — Compatibilité ancien/nouveau

**But.** Vérifier les cas de release avant M1.

Livrables :

- test profil schéma 4 sans garde → refus ;
- test moteur 2.8 + profil `>=3.0` → skip ;
- test catalogue `schema_version: 2` ;
- test broker 2.0 sert schéma 3 + 4 ;
- test intégration 5.0 + broker 1.11 ;
- test intégration 4.1.x + broker 2.0 ;
- test downgrade M1 sans perte ;
- test des pins croisés.

Critères :

- aucun profil schéma 4 n’est compilé par un moteur 2.8 ;
- aucun profil schéma 3 ne disparaît du broker 2.0 ;
- aucun `unique_id` ne change ;
- les pins pointent vers des commits.

### M0.7 — CI et sortie

**But.** Rendre M0 bloquant et documenté.

Livrables :

- jobs CI pour schémas, manifeste, compatibilité, couverture, fixtures ;
- lien avec le feature-test gate existant ;
- mise à jour de `preflight.py` ;
- mise à jour de la roadmap : S4-0 terminé, S4-1 prêt ;
- documentation de sortie M0.

Critères :

- CI verte sur `main` ;
- preflight local vert ;
- aucun job lourd inutile ;
- aucun profil de production modifié.

## 5. Découpage en PR

| PR   | Contenu                                                      | Dépend de       |
| ---- | ------------------------------------------------------------ | --------------- |
| M0-A | validation des schémas + exemples + garde `requires_engine`  | docs fusionnées |
| M0-B | manifeste moteur : génération, vérification, hash de contrat | M0-A            |
| M0-C | outil de compatibilité capability/parent + tests             | M0-B            |
| M0-D | outil de couverture + rapport + gates                        | M0-B            |
| M0-E | fixtures, baseline et goldens par appareil                   | M0-A            |
| M0-F | matrice ancien/nouveau, CI, preflight, roadmap               | M0-C/D/E        |

Chaque PR est documentaire ou outillage ; aucune n’active de profil.

## 6. Critères de sortie M0

M0 est terminé quand :

1. les schémas JSON sont validés en CI ;
2. un profil schéma 4 sans `requires_engine` est refusé ;
3. le manifeste moteur est généré, vérifié et signable ;
4. l’outil de compatibilité détecte une rupture de contrat ;
5. l’outil de couverture bloque un `unknown` de production ;
6. tous les profils existants ont une fixture ou un waiver ;
7. la baseline entités/commandes/`unique_id` est identique ;
8. les tests ancien/nouveau passent ;
9. `preflight.py` et la CI sont verts ;
10. aucun profil de production n’a changé.

## 7. Risques

| Risque                             | Impact                     | Parade                                     |
| ---------------------------------- | -------------------------- | ------------------------------------------ |
| Corpus de fixtures incomplet       | faux sentiment de sécurité | waiver obligatoire, revue                  |
| Manifeste généré divergent         | catalogue incohérent       | génération + vérification CI               |
| Goldens schéma 3 fragiles          | bruit de revue             | baseline figée avant refactor              |
| Outil de compatibilité trop strict | bloque des ajouts valides  | règles additif/mineur explicites           |
| CI plus lente                      | cycles de revue            | jobs ciblés, pas de suite complète inutile |
| Couverture baseline inconnue       | gates impossibles          | inventaire initial + statuts explicites    |

## 8. Plan des releases

Le plan complet reste normatif dans
[RELEASE-COMPATIBILITY](../specs/RELEASE-COMPATIBILITY.md) et
[ADR 004](../architecture/ADR-004-schema4-compatibility.md). Il est rappelé ici
pour que M0 ne soit pas lu isolément.

| Étape  | Intégration | Broker | Moteur           | Profils             | Contenu                                                                                     |
| ------ | ----------- | ------ | ---------------- | ------------------- | ------------------------------------------------------------------------------------------- |
| **M0** | —           | —      | —                | —                   | socle contractuel, schémas, manifeste, outils, fixtures                                     |
| **M1** | 5.0.0       | 2.0.0  | 3.0.0 / schéma 4 | schéma 3 + 4        | moteur, manifeste, catalogue ; **aucune activation production**                             |
| **M2** | 5.1.0       | 2.1.0  | 3.1.0            | pilote schéma 4     | `meross.toggle` + `meross.cap.onoff`, `meross.energy` + capabilities ; MSS110/MSS305/MSS310 |
| **M3** | 5.2.0       | 2.2.0  | 3.x              | familles            | light, thermostat, hub, cover, garage                                                       |
| **M4** | 6.0.0       | 3.0.0  | 4.0              | schéma 4 généralisé | retrait du chemin schéma 3                                                                  |

### Ordre M1

1. figer M0 et le schéma 4 ;
2. release intégration 5.0.0 ;
3. synchroniser le broker, release broker 2.0.0 ;
4. mettre à jour les pins croisés ;
5. CI croisée et parité ;
6. aucune activation production.

### Règles de release

- le catalogue reste en `schema_version: 2` ;
- tout profil schéma 4 porte `requires_engine >=3.0` ;
- l’intégration 5.0 compile le schéma 3 et 4 ;
- le broker 2.0 sert le schéma 3 et 4 ;
- l’intégration 4.1.x saute le schéma 4 ;
- M1 ne change aucune entité ni `unique_id` ;
- M2/M3 activent des profils pilotes, avec profil schéma 3 de repli ;
- M4 retire le legacy après N-1 ;
- les pins pointent vers des commits.

## 9. Préparation de M1

À la sortie de M0, M1 peut commencer :

- moteur 3.0 et double compilateur ;
- manifeste signé ;
- schéma 4 accepté ;
- profils schéma 3 inchangés ;
- aucun profil de production en schéma 4 ;
- tests de compatibilité prêts.

M1 reste une release de socle : **aucune activation production**.

## 10. Références

- [Roadmap — Schema 4](../ROADMAP.md)
- [ADR 003](../architecture/ADR-003-capability-modules.md)
- [ADR 004](../architecture/ADR-004-schema4-compatibility.md)
- [PROFILE-SCHEMA-4](../specs/PROFILE-SCHEMA-4.md)
- [CAPABILITY-MODULE-CONTRACT](../specs/CAPABILITY-MODULE-CONTRACT.md)
- [RELEASE-COMPATIBILITY](../specs/RELEASE-COMPATIBILITY.md)
- [COVERAGE-MATRIX](../specs/COVERAGE-MATRIX.md)
- [SCHEMA4-COMPATIBILITY](../testing/SCHEMA4-COMPATIBILITY.md)
- [DEVICE-FIXTURES](../testing/DEVICE-FIXTURES.md)
