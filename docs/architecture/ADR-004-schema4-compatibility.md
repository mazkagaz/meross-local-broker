# ADR 004 — Schéma 4 et compatibilité de release

- **Statut** : accepté pour la conception ; implémentation non commencée.
- **Date** : 2026-12-10.
- **Portée** : broker, intégration, moteur partagé, catalogue signé.
- **Complète** : ADR 003.

## Contexte

Le schéma 4 introduit les modules d’entités, les capabilities partagées, les
exceptions signées et les quirks module-scoped. Il change le contrat produit :

- schéma de profil ;
- manifeste de modules et de capabilities ;
- DAG de composition ;
- contrats de capability ;
- rapport de couverture.

La release doit se faire sans casser les installations existantes :

- une ancienne intégration ne doit pas compiler partiellement un profil schéma 4 ;
- un ancien broker ne doit pas servir un catalogue incompréhensible ;
- un downgrade ne doit pas supprimer d’entité ;
- les identités HA ne doivent pas changer.

## Décision

### Versions

| Élément                   | Version cible                    |
| ------------------------- | -------------------------------- |
| Moteur / schéma de profil | **3.0.0 / 4**                    |
| Intégration               | **5.0.0**                        |
| Broker                    | **2.0.0**                        |
| Catalogue                 | **reste en `schema_version: 2`** |

Le schéma 4 est un schéma **de profil**, pas de catalogue. Changer le schéma du
catalogue ferait rejeter tout le catalogue par une ancienne intégration.

### Garde obligatoire

Tout profil schéma 4 doit porter :

```yaml
profile:
  requires_engine: ">=3.0"
```

Sans ce champ, le moteur 2.8 charge le profil et le compile partiellement en
ignorant `modules` : il crée des entités sans comportement. Le validateur de
schéma, le linter et le générateur de catalogue doivent **refuser** un profil
schéma 4 sans cette garde.

### Coexistence

- le moteur 3.0 compile le schéma 3 (legacy, figé) et le schéma 4 ;
- le broker 2.0 sert les profils schéma 3 et 4 ;
- l’intégration 5.0 accepte un broker 1.11 en schéma 3 et un broker 2.0 en
  schéma 3/4 ;
- une ancienne intégration saute les profils schéma 4 via `requires_engine` ;
- aucun profil de production n’est activé en schéma 4 avant le pilote M2 ;
- un profil ne mélange jamais schéma 3 et schéma 4.

### Matrice de compatibilité

| #   | Intégration | Broker | Moteur | Profils            | Résultat attendu            |
| --- | ----------- | ------ | ------ | ------------------ | --------------------------- |
| 1   | 5.0         | 2.0    | 3.0    | schéma 3 + 4       | paire recommandée           |
| 2   | 5.0         | 1.11   | 2.8    | schéma 3           | legacy, doit fonctionner    |
| 3   | 4.1.7       | 1.11   | 2.8    | schéma 3           | baseline                    |
| 4   | 4.1.7       | 2.0    | 2.8    | schéma 3 + 4       | schéma 4 sauté, schéma 3 OK |
| 5   | 5.0         | 2.0    | 3.0    | schéma 3 seul      | legacy via moteur 3.0       |
| 6   | 5.1         | 2.1    | 3.1    | schéma 4 pilote    | pilote M2                   |
| 7   | 5.0         | 2.0    | 3.0    | catalogue schéma 4 | interdit                    |

### Découpage des releases

| Étape       | Intégration | Broker | Moteur           | Contenu                                                                                     |
| ----------- | ----------- | ------ | ---------------- | ------------------------------------------------------------------------------------------- |
| M1 socle    | 5.0.0       | 2.0.0  | 3.0.0 / schéma 4 | schéma, manifestes, outils ; aucune activation production                                   |
| M2 pilote   | 5.1.0       | 2.1.0  | 3.1.0            | `meross.toggle` + `meross.cap.onoff`, `meross.energy` + capabilities ; MSS110/MSS305/MSS310 |
| M3 familles | 5.2.0       | 2.2.0  | 3.x              | light, thermostat, hub, cover, garage                                                       |
| M4 legacy   | 6.0.0       | 3.0.0  | 4.0              | retrait du chemin schéma 3                                                                  |

### Ordre et pins

1. figer le schéma et les outils côté cloud ;
2. commit cloud ;
3. synchroniser le broker et committer ;
4. mettre à jour les pins croisés ;
5. exécuter la CI croisée et la parité ;
6. taguer l’intégration 5.0.0, puis le broker 2.0.0.

Les pins pointent vers des **commits**, pas des branches :

- release cloud : commit broker 2.0.0 ;
- release broker : commit cloud 5.0.0.

## Conséquences

- le validateur doit exiger `requires_engine >=3.0` sur tout profil schéma 4 ;
- le catalogue doit rester en schéma 2 pendant M1–M3 ;
- le broker 2.0 doit conserver les profils schéma 3 ;
- l’intégration 5.0 doit conserver le compilateur schéma 3 ;
- les tests de compatibilité ancien/nouveau sont bloquants ;
- un downgrade M1 est sans perte d’entité ;
- un downgrade M2/M3 exige un profil schéma 3 de repli et ne supprime jamais
  automatiquement d’entité.

## Alternatives rejetées

### Livraison en un seul lot

Rejeté : pas de pilote, pas de retour arrière mesuré, risque trop large.

### Catalogue en schéma 4

Rejeté : les intégrations 4.1.x rejetteraient tout le catalogue.

### Profils schéma 4 sans `requires_engine`

Rejeté : compilation partielle par le moteur 2.8, entités sans comportement.

### Broker 2.0 ne servant que le schéma 4

Rejeté : perte d’appareils pour les intégrations 4.1.x.

### Suppression automatique des entités au downgrade

Rejeté : perte d’historique et d’identité. La dépréciation est explicite.

## Références

- [ADR 003 — Capabilities partagées](ADR-003-capability-modules.md)
- [Compatibilité de release](../specs/RELEASE-COMPATIBILITY.md)
- [Schéma de profil 4](../specs/PROFILE-SCHEMA-4.md)
- [Tests de compatibilité](../testing/SCHEMA4-COMPATIBILITY.md)
