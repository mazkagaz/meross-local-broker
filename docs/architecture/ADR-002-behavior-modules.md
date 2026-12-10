# ADR 002 — Modules de comportement pour les profils

- **Statut** : accepté pour la conception ; partiellement remplacé par
  l’[ADR 003](ADR-003-capability-modules.md) pour les sous-modules et les
  capabilities partagées.
- **Date** : 2026-12-09.
- **Portée** : broker, moteur de profils partagé, intégration Home Assistant.
- **Suite** : [ADR 003 — Capabilities partagées](ADR-003-capability-modules.md)
  et [ADR 004 — Schéma 4 et compatibilité](ADR-004-schema4-compatibility.md).

## Contexte

Le catalogue déclaratif actuel garantit la signature, la révision, les
surcharges et les identités stables. Il limite cependant la capacité à décrire
les comportements riches observés dans meross_lan :

- entités de configuration thermostat ;
- calendriers et timers ;
- énergie et historiques ;
- réglages garage et volet ;
- diagnostics MS600 ;
- effets lumière ;
- découverte de sous-appareils hub.

L’objectif est de réduire cet écart sans adopter la découverte intégrale de
meross_lan et sans perdre les garanties du produit.

## Décision

Adopter une architecture **profil noyau + modules de comportement typés**.

- Le profil reste la source de vérité du matching, de l’identité, des
  namespaces, des entités de base et de la révision signée.
- Le profil déclare explicitement les modules dans `behavior`.
- Les modules sont du code de moteur, livrés avec l’intégration et le broker.
- Les profils ne contiennent pas de code.
- Les modules peuvent consommer un namespace du profil ou ajouter un namespace,
  mais ne peuvent pas modifier l’existant.
- Une entité du profil ne peut pas être remplacée par un module ; une collision
  est une erreur.
- Le catalogue signé expose un manifeste des modules.
- L’intégration vérifie ce manifeste et applique la compatibilité N-1.
- Un repli sur un profil N-1 émet une notification demandant la mise à jour de
  l’intégration.
- Les entités déterministes sont diffées via un manifeste compilé ; les
  découvertes runtime sont rapportées séparément.
- Les hubs conservent des templates statiques et peuvent utiliser une
  découverte contrôlée par module.

## Décisions associées

1. Un seul moteur est embarqué, plusieurs générations de profils peuvent
   coexister.
2. Le profil possède ses namespaces et leur polling ; le module possède ceux
   qu’il ajoute.
3. Aucun appareil validé ne doit perdre une entité, changer son identité ou
   régresser silencieusement.
4. Le profil est l’autorité sur ses entités.
5. `behavior.requires.abilities` rend les conditions d’application explicites.
6. L’ordre de mise en œuvre est : contrat, énergie, thermostat, hub, autres
   familles.
7. Matter/BLE reste hors périmètre.

## Alternatives rejetées

### Embarquer plusieurs moteurs

Rejeté comme mécanisme permanent : duplication, matrices de tests, identités et
comportements divergents. Une version N-1 de profil suffit via la négociation
de compatibilité.

### Découverte intégrale à la meross_lan

Rejeté : perte de déterminisme, de signature, de diff et de maîtrise des
identités.

### Enrichissement implicite des namespaces

Rejeté : règles de fusion, de polling et de propriété ambiguës.

### Statu quo

Rejeté : ne permet pas de combler l’écart de compétence avec meross_lan.

## Conséquences

- Le moteur et le schéma évoluent avant les gros portages.
- Le broker et l’intégration doivent partager le registre de modules.
- Le manifeste ajoute une contrainte de compatibilité et une notification.
- Les tests de non-régression d’entités deviennent obligatoires.
- Les documents de conception et de test sont la référence.
- Aucun profil existant n’est modifié par cet ADR.

## Risques

| Risque                        | Parade                                       |
| ----------------------------- | -------------------------------------------- |
| Complexité du contrat         | modules génériques, options limitées         |
| Divergence broker/intégration | manifeste signé, tests de parité             |
| Régression d’entités          | cycle de vie sans suppression, tests de diff |
| Repli N-1 silencieux          | notification explicite                       |
| Dette de modules par modèle   | revue de conception                          |

## Références

- [Conception avant/après](../design/PROFILE-BEHAVIOR-MODULES.md)
- [Contrat de module](../specs/MODULE-BEHAVIOR-CONTRACT.md)
- [Plan de test](../testing/BEHAVIOR-MODULES.md)
- [Roadmap](../ROADMAP.md)
