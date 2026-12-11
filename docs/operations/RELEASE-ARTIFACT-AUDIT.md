# Audit des artefacts de release — 2.2.2

- **Date** : 2026-12-11
- **Objet** : écart entre le tag d’image `2.2.2` et la version réellement
  publiée.

## Constat

| Image                             | `io.hass.version` | Moteur | Profils                               | Création             | Run Builder           |
| --------------------------------- | ----------------- | ------ | ------------------------------------- | -------------------- | --------------------- |
| `amd64-meross_local_broker:2.2.0` | 2.2.0             | 3.2.0  | 26, sans slim                         | 2026-12-11 00:40 UTC | `2.2.0`               |
| `amd64-meross_local_broker:2.2.2` | 2.2.2             | 3.3.0  | 28, avec `mrs100.v4s` et `msl610.v4s` | 2026-12-11 19:56 UTC | push `main` `b3ca8ec` |

L’image `2.2.2` ne correspond pas à la release 2.2.2 : elle a été construite
depuis `main` après des fusions M3.2, alors que `config.yaml` était encore en
2.2.2. Le Builder publiait `version` et `latest` à chaque push `main`, donc le
tag `2.2.2` a été écrasé par une build intermédiaire.

Aucun run du workflow `Release` ni tag Git `v2.2.2` n’existe pour cette image.
Le digest d’origine n’est plus accessible par tag.

## Conséquence

Un utilisateur qui installe `2.2.2` peut recevoir du code M3.2 partiel sous un
numéro de version qui ne le décrit pas. C’est un défaut d’artefact, pas un
défaut du code `main`.

## Mesure corrective

Le workflow `Builder` vérifie désormais les quatre références d’image
(`amd64`/`aarch64` × `version`/`latest`) avant de construire :

- si toutes existent, la version est considérée publiée et le job de build est
  ignoré ;
- si au moins une manque, la version peut être publiée ;
- sur une pull request, la build reste exécutée sans push.

Cela empêche un push `main` ultérieur d’écraser une version déjà publiée.

## Politique

- une version publiée ne doit jamais être réécrite ;
- une correction de code après publication impose une nouvelle version ;
- l’image `2.2.2` n’est pas réécrite : elle sera remplacée par la prochaine
  version publiée ;
- toute anomalie de tag doit être consignée dans ce document et dans le journal
  du plan M3.2.

## Audit inter-dépôts — 2026-12-11

| Dépôt  | Constat                                                                                                          | Sévérité | Preuve                                                   |
| ------ | ---------------------------------------------------------------------------------------------------------------- | -------- | -------------------------------------------------------- |
| Broker | `2.2.2` et `latest` servent du code M3.2 intermédiaire sous version 2.2.2                                        | **P0**   | digest `latest` = digest `2.2.2`, moteur 3.3, 28 profils |
| Broker | le tag Git `v2.2.2` pointe le bon commit `79cd9f7` avec moteur 3.2                                               | info     | tag annoté, config 2.2.2                                 |
| Broker | aucun tag Git ni run `Release` ne correspond à l’image 2.2.2 reconstruite à 19:56 UTC                            | **P1**   | Builder `main` `b3ca8ec`, 2026-12-11 19:56               |
| Cloud  | release `v5.2.2` pointe `00f1b46`, manifeste 5.2.2, seul l’asset d’évidence est publié                           | info     | release GitHub                                           |
| Cloud  | la 5.2.2 installée contient encore la régression des 3 entités update ; le correctif est sur `main` sans version | **P0**   | P0 identité, PR #147                                     |
| Pairer | release `v2.5.1` pointe `bfe84f9`, APK signé publié                                                              | info     | release GitHub                                           |
| Pairer | un rerun de release réuploade l’APK avec `--clobber`                                                             | **P1**   | `.github/workflows/release.yaml`                         |
| Tous   | aucun ruleset de protection des tags                                                                             | **P1**   | API rulesets vide sur les 3 dépôts                       |

### Points de contrôle ajoutés à H2

- le Builder vérifie les quatre références d’image avant publication ;
- une erreur réseau ou d’authentification pendant cette vérification est
  bloquante : elle ne doit jamais être interprétée comme « tag absent » ;
- la relance du workflow Builder sur `main` doit ignorer la version 2.2.2 ;
- les tags Git et les assets de release ne doivent pas être réécrits.

### Décisions encore nécessaires

- traitement de `latest` actuellement corrompu jusqu’à la prochaine version ;
- protection des tags dans les trois dépôts ;
- interdiction du `--clobber` sur l’APK pairer ;
- version de release portant le correctif d’identité cloud.
