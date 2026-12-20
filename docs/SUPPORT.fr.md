# Appareils supportés

**Dernière vérification :** 2026-12-19

Le projet prend en charge les familles pour lesquelles un profil broker est
livré. Le MRS100 est la référence de test, pas le seul appareil supporté.

> **Migration schéma 4 :** le broker sert le moteur de profils `3.4.0`. Les
> profils schéma 4 utilisent `v4` (repli complet) et `v4s` (slim, moteur
> `>=3.3`) ; le profil générique `meross.mss.v4s` exige le moteur `>=3.4.0`. Le
> schéma 3 reste pris en charge via la ligne d’intégration `4.1.7`. La matrice
> matérielle ci-dessous n’est pas modifiée par cette migration.

<!-- BEGIN DEVICE TABLE -->

| Famille                      | Catégorie                    | Profil + tests | Matériel réel                     | Remarques                                                         |
| ---------------------------- | ---------------------------- | -------------- | --------------------------------- | ----------------------------------------------------------------- |
| MRS100 (volets)              | Volets                       | Oui            | Référence — validé                | —                                                                 |
| MSS110 (prises)              | Prises                       | Oui            | Validé (firmware 2.2.4)           | [#31](https://github.com/mazkagaz/meross-local-cloud/issues/31)   |
| MSL610 (lumière)             | Éclairage                    | Oui            | Validé                            | —                                                                 |
| MSS310 (prises)              | Prises                       | Oui            | En cours                          | [#199](https://github.com/mazkagaz/meross-local-cloud/issues/199) |
| MSXH0 (diffuseur)            | Diffuseurs                   | Oui            | Validé (firmware 3.1.5)           | —                                                                 |
| MSS305 (prises)              | Prises                       | Oui            | Validé (firmware 8.3.15)          | [#52](https://github.com/mazkagaz/meross-local-cloud/issues/52)   |
| MSS425f (multiprise)         | Multiprises                  | Oui            | Validé (firmware 4.2.3)           | [#187](https://github.com/mazkagaz/meross-local-cloud/issues/187) |
| MSS510X (prises)             | Prises                       | Oui            | Rapporté fonctionnel (2026-12-04) | —                                                                 |
| MSG100 (portes de garage)    | Portes de garage             | Oui            | Rapporté fonctionnel (2026-12-04) | —                                                                 |
| Autres familles du catalogue | Autres familles du catalogue | Oui            | Non validé                        | —                                                                 |

<!-- END DEVICE TABLE -->

**Profil + tests** : le broker livre un profil et les entités/commandes de
l'intégration sont couvertes par des tests automatisés. **Matériel réel** :
`Validé` signifie confirmé sur matériel réel ; `Rapporté fonctionnel` est un
retour communautaire non reproduit en interne ; `En cours` signifie que le
support est en travaux ; `Non validé` signifie que le profil est livré mais que
le matériel n'est pas confirmé.

## Catalogue de profils livrés

Le broker livre des profils pour les familles ci-dessous. Un profil couvre les
entités et les commandes, pas une validation matérielle ; la matrice ci-dessus
et les issues liées suivent l'état réel des appareils.

Les profils schéma 4 slim (`v4s`) sont livrés pour les familles avec un contrat
slim validé : garage, MSH300, MRS100, MSL610, MSS110, MSS305, MSS310, MTS200 et
MTS300. Les autres familles du catalogue restent en schéma 3 ou en repli `v4`
complet. Le profil générique de famille `meross.mss.v4s` est livré pour les
types MSS sans profil exact ; les autres profils génériques de famille (MSL,
MRS, EM, diffuseurs) ne sont pas encore livrés et sont suivis dans
[#290](https://github.com/mazkagaz/meross-local-broker/issues/290). Les profils
à préfixe de famille du schéma 3 (`meross.mss`, `meross.mss.optional`) restent
livrés en repli. Cette revue est suivie via `PROF-1`..`PROF-4` dans la roadmap.

<!-- BEGIN PROFILE TABLE -->

| Profil              | Types de modèles                         |
| ------------------- | ---------------------------------------- |
| meross.em           | em, em06                                 |
| meross.garage       | msg, rsg                                 |
| meross.garage.v4    | msg, rsg                                 |
| meross.garage.v4s   | msg, rsg                                 |
| meross.hp110        | hp110                                    |
| meross.map100       | map                                      |
| meross.mfc          | mfc                                      |
| meross.mod          | mod                                      |
| meross.mrs          | mrs                                      |
| meross.mrs100       | mrs100                                   |
| meross.mrs100.v4    | mrs100                                   |
| meross.mrs100.v4s   | mrs100                                   |
| meross.ms600        | ms600                                    |
| meross.msh300       | msh                                      |
| meross.msh300.v4    | msh                                      |
| meross.msh300.v4s   | msh                                      |
| meross.msl          | msl, msl100, msl320, msl320cp            |
| meross.msl120       | msl120                                   |
| meross.msl610       | msl610                                   |
| meross.msl610.v4    | msl610                                   |
| meross.msl610.v4s   | msl610                                   |
| meross.mss          | mss, mss2, mss3, mop, p11, r10, r11, r21 |
| meross.mss110.v4    | mss110                                   |
| meross.mss110.v4s   | mss110                                   |
| meross.mss305       | mss305                                   |
| meross.mss305.v4    | mss305                                   |
| meross.mss305.v4s   | mss305                                   |
| meross.mss310       | mss310                                   |
| meross.mss310.v4    | mss310                                   |
| meross.mss310.v4s   | mss310                                   |
| meross.mss425       | mss425, msp844                           |
| meross.mss425f      | mss425f                                  |
| meross.mss5         | mss5                                     |
| meross.mss.optional | mss, mss2, mss3, mop, p11, r10, r11, r21 |
| meross.mss.v4s      | mss, mss2, mss3                          |
| meross.msxh0        | msxh0                                    |
| meross.mts200       | mts2                                     |
| meross.mts200.v4    | mts2                                     |
| meross.mts200.v4s   | mts2                                     |
| meross.mts300       | mts3, mts9                               |
| meross.mts300.v4    | mts3, mts9                               |
| meross.mts300.v4s   | mts3, mts9                               |

<!-- END PROFILE TABLE -->

Pour les familles sans statut matériel, ouvrez un
[rapport d'appareil](https://github.com/mazkagaz/meross-local-cloud/issues/new?template=device-report.yml)
avec le modèle et le firmware ; les attentes seront précisées au fil des
retours. Les fichiers de profils sont dans
[`device_profiles/`](../meross_local_broker/rootfs/opt/custom_broker/device_profiles).
