# Meross Local Broker — Roadmap

**Last verified:** 2026-12-02  
**Current version:** 1.7.16

## Déjà livré

Cette section est une synthèse. L’historique exhaustif reste dans le changelog et les releases GitHub.

- architecture locale broker + API + intégration ;
- sécurité MQTT/TLS, CA locale, tokens hachés, Argon2id et intégrité MQTT ;
- catalogue de profils YAML, surcharges, révision et signature Ed25519 ;
- Web UI d’administration, capture MQTT unifiée et page de tuning ;
- prise en charge MRS100, MSS110, MSS310 et MSL610 ;
- rétroéclairage et cible MRS100 ;
- logs admin avec identifiants bruts et secrets masqués ;
- téléchargement redacted ;
- séquence de session MQTT `Bind` / `Clock` / `ConsumptionConfig` ;
- durcissement des accès au broker et releases jusqu’à **1.7.16** ;
- Web UI sous Angular 22.3 et Node 24.

Voir [le changelog](../meross_local_broker/CHANGELOG.md) et les [releases](https://github.com/mazkagaz/meross-local-broker/releases).

Status values: `done`, `in-progress`, `planned`, `blocked`, `deferred`.

| Phase                                | Status      | Scope                                                      | Validation / notes                                                                      |
| ------------------------------------ | ----------- | ---------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| 1 — Security baseline                | done        | Logs, CORS, admin auth, ingress-only administration        | Covered by broker tests and CI                                                          |
| 2 — Tokens and MQTT integrity        | done        | Hashed sessions, Argon2id, signature/freshness/anti-replay | Covered by broker tests and CI                                                          |
| 3 — Ingress and HTTPS                | done        | HTTP 2003 ingress-only, HTTPS 2004 for LAN, CA trust       | Integration and pairer trust the CA                                                     |
| 4A — paho-mqtt 2.x                   | done        | Broker, bridge, tuning and E2E simulator migration         | [PR #106](https://github.com/mazkagaz/meross-local-broker/pull/106), CI run 46825223574 |
| 4B — SQLAlchemy 2.x                  | done        | Database/session layer and existing SQLite data            | [PR #108](https://github.com/mazkagaz/meross-local-broker/pull/108), CI run 46886580405 |
| 4C — Mosquitto 2.1.2 + go-auth 3.0.0 | planned     | MQTT broker build, auth plugin, TLS/ACL                    | Not started; staged migration required                                                  |
| 5 — Debian trixie / Python 3.13      | planned     | Multi-stage container, non-root runtime, pinned digests    | Depends on phase 4                                                                      |
| 6 — Web UI toolchain                 | done        | Angular 22.3 and Node 24 adopted                           | [PR #104](https://github.com/mazkagaz/meross-local-broker/pull/104), CI run 46738478764 |
| MSS305 support                       | in-progress | Profile/entities and MQTT session warm-up                  | Waiting for a physical power-cycle capture                                              |
| MSS310 measurements                  | in-progress | Validate electricity polling and scales on real hardware   | Needs tester confirmation                                                               |
| Test suite review                    | planned     | Complete audit of unit, functional, E2E and CI gates       | Follow-up to the 4A gate gaps; scope to define                                          |

## Rules

- Every pull request that changes behaviour must update this file.
- A pull request with no roadmap impact must contain the exact line `Roadmap: none` in its description.
- Release versions and tags are authoritative; this file describes intent and status.
- Do not mark a phase `done` without a linked validation test or PR.
