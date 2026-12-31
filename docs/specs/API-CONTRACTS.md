**Français** · [English](API-CONTRACTS.en.md)

# Spécification des contrats API

Version de contrat : **1**.

Les objets décrits sont les charges utiles `data` des réponses authentifiées.
Le broker les valide dans ses tests ; l’intégration embarque une copie
identique et la CI compare les deux dépôts.

## Endpoints couverts

| Contrat                      | Endpoint                              | Usage                         |
| ---------------------------- | ------------------------------------- | ----------------------------- |
| `signin.json`                | `POST /v1/Auth/signIn`                | session, token, clé MQTT      |
| `devlist.json`               | `POST /v1/Device/devList`             | appareils, canaux, ability    |
| `profiles_rev.json`          | `POST /v1/Device/profiles/rev`        | révision et nombre de profils |
| `profiles.json`              | `POST /v1/Device/profiles`            | catalogue signé               |
| `pubkey.json`                | `POST /v1/Device/profiles/pubkey`     | clé publique Ed25519          |
| `roller_shutter_config.json` | `POST /v1/Device/rollerShutterConfig` | cache volet                   |

## Cycle de vie du token de session

- `POST /v1/Auth/signIn` émet un token stocké **haché** (SHA-256) ; plusieurs
  tokens valides peuvent coexister pour le compte local unique.
- Durées de vie : plafond absolu de **180 jours** (`TOKEN_ABSOLUTE_TTL`) et
  expiration **idle** après **7 jours** sans utilisation (`TOKEN_IDLE_TTL`) ;
  `last_used_at` est rafraîchi au plus une fois par heure
  (`TOKEN_TOUCH_INTERVAL`). La première limite atteinte invalide le token :
  `apiStatus 1022` (`token_expired` / `token_idle_expired`) en HTTP 200, et le
  token est supprimé.
- Relever le plafond ne modifie pas les tokens déjà émis : chacun conserve
  son `absolute_expires_at` stocké.
- `POST /v1/Profile/logout` révoque le token présenté ;
  `POST /_admin_/auth/revokeAll` (auth admin `X-Admin-Auth`) révoque **tous**
  les tokens HTTP du compte local. Portée HTTP uniquement : clé MQTT,
  appareils appairés et admin ingress inchangés ; tous les clients HTTP
  (intégration, Web UI, pairer) doivent se réauthentifier.
- `POST /v1/Auth/session` (authentifié, enveloppe signée) retourne dans
  `data` :
  - `session_expires_at` : expiration absolue du token courant ;
  - `session_idle_expires_at` : `last_used_at + 7 j`, **informatif**
    (aucune alerte n’est déclenchée sur cette valeur).

  Les deux instants sont sérialisés en **ISO 8601 UTC** avec l’offset
  `+00:00` (ex. `2027-06-23T03:14:42+00:00`). Un token déjà expiré est refusé
  (`1022`) par le décorateur avant d’atteindre le handler : l’endpoint ne
  retourne jamais de date passée.

## Catalogue et schéma 4

- Le catalogue conserve `schema_version: 2` ; le schéma 4 est un schéma de
  **profil**, pas de catalogue.
- La réponse `profiles.json` peut contenir des profils schéma 3 et 4.
- Tout profil schéma 4 porte `profile.requires_engine: ">=3.0"` ; une
  intégration 4.1.x le saute au lieu de le compiler partiellement.
- Le manifeste moteur expose modules et capabilities ; leurs entrées
  portent un `contract_hash`. Le catalogue, manifeste inclus, est signé
  Ed25519. Le paramètre optionnel `coverage_hash` n’est pas renseigné par le
  builder du runtime broker actuel ; les champs additifs reçus et recopiés ne
  sont pas pour autant validés. La signature prouve l’intégrité du payload
  signé, pas la couverture sémantique. Le calcul et la vérification de couverture
  restent la cible du chantier C (A4/S4-7), détaillée dans
  [COVERAGE-MATRIX](COVERAGE-MATRIX.md) ;
- Aucun endpoint nouveau n’est requis en M1 : les champs sont additifs et
  optionnels dans le contrat v1.
- Une ancienne intégration continue à recevoir les profils schéma 3 servis par
  le broker 2.0.

## Règles d’évolution

- Ajout compatible uniquement : champ optionnel ou nouvelle valeur d’énumération.
- Tout changement cassant incrémente la version du contrat et impose une
  publication coordonnée broker + intégration.
- Les fixtures `contracts/fixtures/*.json` doivent rester identiques dans les
  deux dépôts.

## Datations

- Les instants sont stockés en **UTC naïf** dans SQLite et manipulés en
  **UTC aware** par l’application. Le type `UTCDateTime` fait la conversion.
- Les endpoints tuning et admin sérialisent les dates en ISO 8601 UTC avec le
  suffixe `Z`.
- `POST /v1/Auth/session` sérialise ses deux instants en ISO 8601 UTC avec
  l’offset `+00:00` (pas le suffixe `Z`).
- Les endpoints Meross (`devList`, `_admin_/events`) conservent leur format de
  date HTTP GMT ; les filtres `fromTimestamp`/`toTimestamp` restent des epochs
  UTC.
- Aucune date naïve ou heure locale ne doit être exposée par l’API.

## Emplacements

- Schémas : `meross_local_broker/rootfs/opt/custom_broker/contracts/`
- Validation broker : `test_http_api.py`, `test_profiles.py`
- Comparaison inter-repos : `tests/test_contracts.py` de l’intégration
- Index détaillé : `contracts/README.md`
