# Exceptions et quirks — schéma 4

- **Statut** : normatif à partir du moteur 3.0 ; admission et grammaire
  firmware précisées en moteur **3.5.0** (D2-A, 2027-01-02).
- **Décisions** : [ADR 003](../architecture/ADR-003-capability-modules.md),
  [ADR 004](../architecture/ADR-004-schema4-compatibility.md).

## 1. Principe

Une **exception** décrit un fait observé sur un appareil : une ability
manquante, tardive ou trompeuse. Elle est signée dans le profil.

Un **quirk** décrit un comportement non déclaratif : double SET, ordre des
messages, horloge. Il appartient au module, est versionné et testé.

Une exception ne compense jamais un comportement. Un quirk ne compense jamais
une ability absente.

## 2. Schéma des exceptions

```yaml
exceptions:
  abilities:
    add:
      - ability: Appliance.Control.Light
        reason: "MRS100 exposes Light without declaring it"
        evidence:
          kind: document
          id: "devices/mrs100/2026-11-30-backlight-behavior-observations.md"
          date: "2026-11-30"
          url: null
        firmware: ">=7.6.20 <8.0"
        activate: meross.light
        entities: [backlight]
    ignore:
      - ability: Appliance.Control.ToggleX
        reason: "advertised but only Light is usable"
        evidence: { kind: issue, id: "#716", date: "2026-12-01", url: null }
  namespaces:
    observe:
      - namespace: Appliance.Hub.Bind
        reason: "PUSHed but not advertised"
        evidence:
          {
            kind: document,
            id: "meross_lan hub.py",
            date: "2026-12-01",
            url: null,
          }
        activate: meross.cap.hub.bind
    ignore:
      - namespace: Appliance.Control.ConsumptionX
        reason: "empty payload on this firmware"
        evidence:
          {
            kind: capture,
            id: "2026-11-29-mss310",
            date: "2026-11-29",
            url: null,
          }
```

### Champs

| Champ                   | Obligatoire  | Règle                                          |
| ----------------------- | ------------ | ---------------------------------------------- |
| `ability` / `namespace` | oui          | cible                                          |
| `reason`                | oui          | texte court, factuel                           |
| `evidence.kind`         | oui          | `issue`, `capture`, `document`                 |
| `evidence.id`           | oui          | identifiant stable                             |
| `evidence.date`         | oui          | date ISO                                       |
| `evidence.url`          | non          | lien                                           |
| `firmware`              | non          | contrainte D2-A ou `*` ; grammaire ci-dessous |
| `activate`              | non          | module ou capability                           |
| `entities`              | conditionnel | obligatoire si `activate` est un entity module |

### Règles

- `abilities.add` puis `abilities.ignore` modifient le fait set avant
  l’activation. Depuis D2-A, ces records, même avec `activate`, n’alimentent
  pas `observed_caps` ; seul un `namespaces.observe` éligible le fait ;
- `namespaces.observe` ne peut activer qu’une capability **sans champ
  `entities` sur l’exception** ; cela n’interdit pas les entités produites
  ensuite par un module ;
- activer un entity module exige `entities` nommées ;
- un `abilities.ignore` matché ne peut pas retirer une ability requise par une
  candidate effectivement évaluée : erreur de compilation, même si une autre
  candidate gagne ou si le module optionnel est déjà/devient inactif. Une
  simple absence sans ignore reste silencieuse ; une candidate non évaluée,
  exclue ou non atteinte par un early return ne reçoit aucune erreur ajoutée ;
- la précédence n’est pas un simple `ignore` > `observe` > `add` : elle suit
  l’admission et la sélection décrites dans
  [CAPABILITY-MODULE-CONTRACT](CAPABILITY-MODULE-CONTRACT.md) §4, avec les
  différences direct/groupé explicitement suivies ;
- une exception inutilisée depuis deux majeures produit un warning de
  nettoyage ;
- sa suppression exige une majeure de profil ;
- une exception fausse se corrige par un profil, pas par un réglage HA.

### Application normative — décisions C2b

- `firmware` est une contrainte d'application : une spec valide qui ne
  correspond pas, y compris avec firmware device absent/malformed, n'est pas
  appliquée et ne produit pas d'erreur de profil ; une spec invalide est au
  contraire fail-closed avec erreur stable, même si le device firmware est
  absent (`C2b-EX-01`, grammaire D2-A ci-dessous) ;
- `namespaces.observe` crée un `NamespaceSpec` minimal ; ses champs métier sont
  repris de la capability activée, pas inventés (`C2b-NS-01`, `C2b-NS-04`) ;
- `namespaces.observe` peut activer une capability sans champ `entities` sur
  l'exception ; l'activation d'un entity module exige `entities`
  (`C2b-NS-02`, `C2b-EX-02`) ;
- `namespaces.ignore` ou `abilities.ignore` matché veto la candidate évaluée
  qui requiert la cible, avec erreur stable, y compris en `unknown` pour un
  namespace et même si le module optionnel est inactif (`C2b-NS-03`) ;
- toute exception appliquée ou refusée conserve sa provenance dans le contrat
  D2-A : cible, action, firmware, evidence, activate, entities, raison,
  used_by (`C2b-EX-03`). Le contrat records V2 et l'omission de `used_by`
  restent D2-B.

### Grammaire firmware D2-A — moteur 3.5.0

- la grammaire est limitée à `exceptions.*.firmware` ; `requires_engine` et
  `min_engine` conservent leur grammaire existante. Seuls six whitespace ASCII
  sont acceptés : espace, tabulation, LF, CR, tabulation verticale et saut de
  page. Tout autre whitespace Unicode, dont NBSP et U+2003, est rejeté ;
- `None`, ou un texte dont le strip ASCII produit une chaîne vide ou `"*"`,
  représente une contrainte absente et matche sans lire le firmware device.
  Cela couvre le vide, le whitespace-only ASCII et `"*"` paddé. Toute autre
  valeur non textuelle est invalide ;
- les opérateurs sont `>=`, `<=`, `==`, `>` et `<` ; l’opérateur absent signifie
  l’égalité. Aucun espace n’est accepté entre opérateur et version. Le token
  commence par un chiffre puis est validé intégralement par
  `packaging.Version` ; les clauses sont combinées par ET et consommées
  intégralement. `=` simple et tout trailing garbage sont rejetés ;
- l’ordre de validation est structure → spec firmware → firmware device. Pour
  une entrée structurellement valide, une spec invalide produit `applied:
  false` et `"<path>: invalid firmware constraint"`, sans recopier la spec ni
  le firmware brut. Une spec valide avec device absent/malformed est une
  simple non-correspondance sans erreur de profil ;
- les paths utilisent l’index de la liste YAML d’origine, par exemple
  `exceptions.abilities.add[0].firmware` ou
  `exceptions.namespaces.observe[2].firmware`. L’ordre des erreurs est
  abilities `add` puis `ignore`, namespaces `observe` puis `ignore`, puis
  l’ordre YAML dans chaque liste. En cas de plusieurs cibles ignorées pour une
  même erreur d’admission, la première après tri lexicographique est utilisée ;
- restent ouverts : records V2 D2-B, durcissement JSON/redaction D4, rejet
  technique des `subdevices[].exceptions`, interaction produit `unknown` ×
  `abilities.ignore` et alignement `ACT-03-R2`. Aucun nouvel usage production
  de `activate:` n’est autorisé par D2-A.

### Runtime firmware — décisions C2c

- l'intégration fournit `descriptor.fw_version` à la compilation, valeur `str`
  ou `None` (`FW-INT-01`) ;
- une découverte réussie est autoritative : un firmware absent remplace la
  valeur par `None` ; un échec de découverte conserve la dernière valeur
  connue (`FW-INT-02`) ;
- le firmware fait partie de la clé de cache de compilation (`FW-02`) ;
- si le firmware est inconnu, une exception portant une spec firmware valide
  n'est pas appliquée et est tracée (`FW-03`) ; une spec invalide reste une
  erreur de compilation selon la grammaire D2-A, même avec firmware `None` ;
- un firmware non nul modifié déclenche une recompilation ; `None` ne
  déclenche pas de recompilation à lui seul ; une recompilation déclenchée
  autrement utilise `None` (`FW-04-R1`, `FW-04-R2`, `FW-04-R3`).

### Activation d'un entity module — décisions C2c

- `activate` vers un entity module ne peut viser qu'un module déjà déclaré
  par le profil (`ACT-01`) ;
- `entities` est un sous-ensemble des entités déclarées (`ACT-02-R1`) ;
- une entité listée optionnelle absente est un no-op tracé (`ACT-02-R2`) ;
- une entité listée non optionnelle absente est une erreur (`ACT-02-R3`) ;
- une entité non listée n'est pas activée par l'exception (`ACT-02-R4`) ;
- module non déclaré = erreur (`ACT-03-R1`) ; module actif avec `entities`
  invalides = erreur (`ACT-03-R3`) ;
- **contradiction ouverte** : la formulation historique `ACT-03-R2` annonçait
  un no-op tracé pour un module déclaré mais optionnel/inactif, alors que
  l’implémentation actuelle produit une erreur. D2-A ne tranche pas ce point ;
  l’alignement du contrat et des docs est explicitement reporté à D2-B, sans
  nouvel usage production de `activate:` ;
- l'activation ou le no-op conserve sa provenance (`ACT-04`).

## 3. Abilities : contrats cloud et broker, limites B3

### 3.1 Contrat cloud `describe`

Pour un descripteur retourné, le rapport initial et le matching ne sont
conservés que si la construction du descripteur ou du rapport et le tri des
abilities réussissent ; sinon le descripteur est exclu et le rapport devient
`abilities_failed`. En post-appel, `describe_error` peut provenir de ces échecs ;
seule l’erreur de tri prévue par le code conserve `ability_missing` ou
`ability_invalid`.

| État / catégorie | Sens | Traitement actuel |
| ---------------- | ---- | ----------------- |
| `abilities_ok` | mapping `ability` non vide | `source: ability`, `error_category: null`, matching actuel si la construction et le tri réussissent |
| `abilities_empty` | mapping présent et vide | `source: ability`, `error_category: null`, liste vide pour le matching actuel si la construction et le tri réussissent, sans fallback |
| `abilities_failed` / `ability_missing` | racine `ability` absente | descripteur retourné ; traitement actuel conservé si sa construction et le tri réussissent, sinon exclusion |
| `abilities_failed` / `ability_invalid` | valeur non mapping ou malformée | même distinction : un descripteur itérable peut conserver le traitement actuel ; un échec de construction ou de tri l’exclut |
| `abilities_failed` / `timeout` | `TimeoutError` de l’appel, direct ou dans la cause | pas de descripteur ; retry B2 selon la politique livrée |
| `abilities_failed` / `describe_error` (appel) | exception de l’appel non timeout | pas de descripteur ; pas de retry B2 |
| `abilities_failed` / `describe_error` (post-appel) | échec de construction du descripteur ou du rapport, y compris tri ou latence | descripteur exclu ; pas de retry ; la catégorie finale suit le code, avec conservation de `ability_missing`/`ability_invalid` uniquement pour l’échec de tri prévu |
| `abilities_partial` | **différé** | aucun état produit ; prédicat et consommateur à définir dans une spec séparée |

Séquence cloud livrée en B2 :

1. appel initial avec timeout **15 s**, puis timeouts **30 s** pour les retries ;
2. **4 appels maximum**, attentes **1/3/9 s** avec jitter **±20 %** ;
3. retry uniquement sur `TimeoutError`, direct ou dans la chaîne explicite
   `__cause__` avec garde de cycle ; pas de retry sur les autres erreurs ;
4. **4 workers maximum**, déduplication par première occurrence d’UUID,
   tentatives séquentielles par UUID et appareils hors ligne inclus ;
5. `async_identify()` enchaîne System.All puis System.Ability, avec un timeout
   couvrant l’appel complet ;
6. budget describe `ceil(N_uniques / 4) × 120,6 s` et enveloppes pré/post-describe
   indépendantes de **20 s** ;
7. matching de l’appareil principal sur les abilities du descripteur, **sans
   fallback digest ou `control`**. Le matching cloud des sous-appareils est un
   chemin distinct, construit sans abilities, et n’est pas modifié par D10.

### 3.2 Chemin broker persistance et matching

Le broker demande `System.Ability` avec un refresh de 24 h et un cooldown de
300 s, refuse la demande hors ligne et ne persiste qu’un dictionnaire non vide ;
une ability vide est ignorée avec un warning. À la lecture, absent, JSON
invalide, payload non dictionnaire et dictionnaire vide produisent le même
`frozenset()` vide, sans statut known/unknown/empty/failed/partial.

Cette persistance alimente aussi le matching broker : elle est distincte du
rapport cloud `describe`, pas limitée à l’admin/tuning. Toute restriction de ces
consommateurs serait un changement produit/code séparé.

`payload.all.digest` conserve ses usages distincts pour les hubs, sous-appareils
et canaux. Aucun digest ou `control` ne reconstitue les abilities pour le
matching ou l’activation.

### 3.3 Limites B3

`abilities_partial` est différé : partiel transport et partiel de contenu sont
distincts, et toute observabilité bornée du split All/Ability fera l’objet d’une
spec additive et versionnée séparée, sans matching. `allow_unknown_abilities`
est différé faute de consommateur et de preuve. Namespaces tardifs,
recompilation runtime et repairs sont hors B3 (D8).

## 4. Observabilité

L’exemple ci-dessous illustre des concepts, pas le schéma d’export actuel. Le
sous-objet cloud `describe` et ses cinq champs sont définis dans
`SECURITY-DIAGNOSTICS.md` cloud ; ce bloc ne redéfinit pas le schéma des champs
`profile` exportés par `diagnostics.py`. L’absence de `profile.digest` dans cet
exemple est volontaire : une empreinte de contenu de profil, un chemin
`state.digest` et le document `System.All.digest` sont trois objets distincts ;
aucun ne prouve la complétude des abilities. La couverture reste le chantier C.

```yaml
abilities:
  raw: [...]
  effective: [...]
  state: abilities_ok
  source: ability
  attempts: 2
  latency_ms: 1840
exceptions:
  - kind: ability
    target: Appliance.Control.Light
    action: add
    reason: "..."
    evidence: { kind: document, id: "...", date: "2026-11-30" }
    firmware: ">=7.6.20 <8.0"
    applied: true
    used_by: [meross.light]
    entities: [backlight]
modules:
  - { name: meross.light, version: "3", active: true }
capabilities:
  - { name: meross.cap.onoff.togglex, active: true, selected_by: profile }
coverage:
  - { namespace: Appliance.Control.Light, status: exception }
```

Le log ci-dessous et les règles associées sont des **propositions
conceptuelles dont le statut d’implémentation n’est pas établi** ; ils ne
décrivent pas un comportement actuel garanti. Toute activation éventuelle
devra être spécifiée dans un chantier d’observabilité séparé :

```text
profile meross.mrs100: exception ability add Control.Light
(firmware >=7.6.20, evidence devices/mrs100/...), activated meross.light
```

Les règles « pas de log par polling » et « détail du fait set en `DEBUG` »
suivent la même réserve : leur statut d’implémentation n’est pas établi et
elles ne constituent ni un gate ni une garantie actuelle.

## 5. Repairs et notifications

Pas de notification pour une exception normale. Les repairs abilities suivants
sont des propositions hors B3, **non livrées** :

- `abilities_failed` ou `abilities_empty` persistant : « capacités non lues »,
  avec **Réessayer** et **Ouvrir un rapport** — cycle de vie et tests à spécifier
  dans un chantier produit séparé (D8) ;
- un appareil matché via `allow_unknown_abilities` : « support partiel » — champ
  différé (D5), donc aucun repair actif sur ce chemin ;
- une exception inutilisée : réservé au rapport de maintenance, pas au repair
  utilisateur.

## 6. Options du testeur et de l’utilisateur

Le testeur ne modifie jamais le catalogue signé. Il peut :

- importer une **surcharge de profil** via Tuning → Profiles, avec `modules`,
  `options` et `exceptions` ;
- revenir au profil bundled ;
- lancer une capture et fournir les diagnostics ;
- tester une capability désactivée ou forcée.

L’utilisateur peut :

- mettre à jour l’intégration/le broker ;
- désactiver une capability ou un module optionnel via une surcharge avancée ;
- utiliser une commande brute ;
- ouvrir un rapport avec diagnostics.

Il ne peut pas éditer une exception dans l’UI HA standard, désactiver une
ability déclarée, créer une exception depuis un repair ou modifier un quirk.

## 7. Quirks

### Manifeste

```yaml
quirks:
  - name: msl120d_double_set
    version: "1"
    entities: [light]
    params_schema:
      type: object
      properties:
        when: { type: string, enum: [color_temp] }
      additionalProperties: false
    applies_to: [meross.light]
    tests: [unit, functional]
    side_effects: [duplicate_set]
```

### Invocation

```yaml
modules:
  - name: meross.light
    version: "3"
    quirks:
      - name: msl120d_double_set
        params: { when: color_temp }
```

### Règles

- registre fermé par module ;
- registre global réservé : `device_clock`, `duplicate_send`,
  `message_order`, `tls_session` ;
- pas de création d’entité, pas de namespace ;
- paramètres validés ;
- idempotent, effets de bord déclarés ;
- version majeure si signature ou sémantique change ;
- tests unitaire et fonctionnel obligatoires ;
- quirk listé dans le manifeste moteur inclus au catalogue signé ;
- un quirk inutilisé est signalé comme une exception inutilisée.

### Portée et précédence normatives — décisions C2b

- un quirk de module déclare `entities` ; la liste est obligatoire, non vide,
  et ne contient que des entités déclarées par le module (`QK-01-R1`,
  `QK-03-R1`, `QK-03-R2`) ;
- une cible non déclarée est une erreur (`QK-04-R1`) ; une cible déclarée mais
  non émise est un no-op tracé si elle est optionnelle, une erreur sinon
  (`QK-04-R2`) ;
- un quirk de module n'est actif que s'il est invoqué par le profil dans
  `modules[].quirks` ; une déclaration seule n'active rien (`QK-05-R1`,
  `QK-05-R2`) ;
- précédence : profil > module > builder (`QK-02-R1`) ;
- un doublon exact est dédupliqué ; un conflit dans une même couche est une
  erreur (`QK-02-R2`, `QK-02-R3`) ;
- même `(name, version)` inter-couches : la couche supérieure surcharge les
  paramètres (`QK-06-R1`) ; même couche avec paramètres différents : erreur
  (`QK-06-R2`) ; même nom avec version différente : erreur (`QK-06-R3`) ;
  paramètres invalides : erreur avant précédence (`QK-06-R4`) ;
- le profil ne peut pas modifier `entities` déclarées par le module
  (`QK-06-R5`) ;
- les quirks déjà portés par les templates ou builders existants conservent
  leur portée actuelle tant qu'ils ne sont pas migrés (`QK-01-R2`).

## 8. Dépréciation et nettoyage

- durée par défaut : deux majeures ;
- désactivation : entité `unavailable`, notification/repair ;
- le user déclenche le nettoyage : « Supprimer maintenant » ou « Conserver » ;
- à l’expiration, le repair réapparaît ;
- aucune suppression automatique ;
- clé et `unique_id` réservés ;
- réactivation : même identité.

## 9. Références

- [Schéma de profil 4](PROFILE-SCHEMA-4.md)
- [Contrat module/capability](CAPABILITY-MODULE-CONTRACT.md)
- [Compatibilité de release](RELEASE-COMPATIBILITY.md)
