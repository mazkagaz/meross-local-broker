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
