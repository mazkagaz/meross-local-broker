# Exceptions et quirks — schéma 4

- **Statut** : normatif à partir du moteur 3.0.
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
| `firmware`              | non          | plage semver ou `*`                            |
| `activate`              | non          | module ou capability                           |
| `entities`              | conditionnel | obligatoire si `activate` est un entity module |

### Règles

- `abilities.add` et `abilities.ignore` modifient le fait set avant
  l’activation ;
- `namespaces.observe` ne peut activer qu’une capability **sans entité** ;
- activer un entity module exige `entities` nommées ;
- `abilities.ignore` ne peut pas retirer une ability requise par un module
  actif : erreur de compilation, sauf module désactivé ;
- priorité : `ignore` > `observe` > `add` > abilities initiales, puis
  `enabled` du profil, puis quirks ;
- une exception inutilisée depuis deux majeures produit un warning de
  nettoyage ;
- sa suppression exige une majeure de profil ;
- une exception fausse se corrige par un profil, pas par un réglage HA.

### Application normative — décisions C2b

- `firmware` est une contrainte d'application : une exception dont la plage ne
  correspond pas, ou dont le firmware est inconnu, n'est pas appliquée et est
  tracée (`C2b-EX-01`) ;
- `namespaces.observe` crée un `NamespaceSpec` minimal ; ses champs métier sont
  repris de la capability activée, pas inventés (`C2b-NS-01`,
  `C2b-NS-04`) ;
- `namespaces.observe` peut activer une capability sans entité ; l'activation
  d'un entity module exige `entities` (`C2b-NS-02`, `C2b-EX-02`) ;
- `namespaces.ignore` ou `abilities.ignore` ne peut pas retirer une ability
  requise par un module actif : erreur de compilation (`C2b-NS-03`) ;
- toute exception appliquée ou refusée conserve sa provenance complète :
  cible, action, firmware, evidence, activate, entities, raison, used_by
  (`C2b-EX-03`).

### Runtime firmware — décisions C2c

- l'intégration fournit `descriptor.fw_version` à la compilation, valeur `str`
  ou `None` (`FW-INT-01`) ;
- une découverte réussie est autoritative : un firmware absent remplace la
  valeur par `None` ; un échec de découverte conserve la dernière valeur
  connue (`FW-INT-02`) ;
- le firmware fait partie de la clé de cache de compilation (`FW-02`) ;
- si le firmware est inconnu, les exceptions firmware ne sont pas appliquées
  et sont tracées (`FW-03`) ;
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
- module non déclaré = erreur (`ACT-03-R1`) ; module déclaré mais
  optionnel/inactif = no-op tracé (`ACT-03-R2`) ; module actif avec
  `entities` invalides = erreur (`ACT-03-R3`) ;
- l'activation ou le no-op conserve sa provenance (`ACT-04`).

## 3. Abilities : états et timing

| État                | Sens                      | Matching                               |
| ------------------- | ------------------------- | -------------------------------------- |
| `abilities_ok`      | ability non vide          | normal                                 |
| `abilities_empty`   | describe OK, ability vide | digest, puis `allow_unknown_abilities` |
| `abilities_failed`  | describe échoué           | retry, pas de match par défaut         |
| `abilities_partial` | ability incomplète        | digest + warning                       |

Séquence :

1. describe avec timeout **15 s par défaut** ;
2. 3 tentatives (1 s, 3 s, 9 s, jitter) ;
3. escalade à **30 s maximum** pour l’appareil concerné ;
4. describes en parallèle borné (4 proposés) ;
5. lecture de `System.Ability` ;
6. fallback sur les clés du digest ;
7. namespaces observés pour la couverture seulement ;
8. matching après résolution ou statut explicite.

`allow_unknown_abilities: true` est opt-in, défaut `false`. Un namespace tardif
met à jour la couverture, pas l’activation. Une recompilation runtime est
opt-in, débouncée, et n’ajoute jamais d’entité sans identité déclarée.

## 4. Observabilité

Le diagnostic HA contient :

```yaml
profile: { id, version, digest, source }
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

Une exception appliquée produit un log `INFO` unique au setup :

```text
profile meross.mrs100: exception ability add Control.Light
(firmware >=7.6.20, evidence devices/mrs100/...), activated meross.light
```

Pas de log par polling. Le détail du fait set est en `DEBUG`.

## 5. Repairs et notifications

Pas de notification pour une exception normale. Une notification/repair est
créée pour :

- `abilities_failed` ou `abilities_empty` persistant : « capacités non lues »,
  avec **Réessayer** et **Ouvrir un rapport** ;
- un appareil matché via `allow_unknown_abilities` : « support partiel » ;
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
- quirk listé au manifeste signé ;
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
