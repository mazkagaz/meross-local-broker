# Contrat de module de comportement — v1

> **Contrat legacy.** Le schéma 4 utilise
> [CAPABILITY-MODULE-CONTRACT](CAPABILITY-MODULE-CONTRACT.md) : modules
> d’entités, capabilities partagées, priorités/`select`, `EntityPlan` et
> compatibilité de contrat. Ce document reste la référence pour les modules
> existants jusqu’à M4.

**Date : 2026-12-09.**
**Statut : spécification de conception validée ; implémentation non commencée.**
**Portée :** moteur de profils partagé, broker et intégration Home Assistant.

## 1. Principes normatifs

1. Le profil est la source de vérité du matching, de l’identité, des entités de
   base, des namespaces et des révisions signées.
2. Un module est du code de moteur livré avec l’intégration et le broker.
3. Un profil ne contient jamais de code : il référence un module et des options.
4. Le registre des modules est fermé.
5. Le moteur reste indépendant de Home Assistant.
6. Le profil est l’autorité sur ses entités et ses namespaces.

## 2. Déclaration dans le profil

```yaml
behavior:
  - name: meross.energy
    version: "1"
    requires:
      abilities: [Appliance.Control.Electricity]
    options:
      source: power
```

| Champ      | Obligatoire | Rôle                                 |
| ---------- | ----------- | ------------------------------------ |
| `name`     | oui         | Nom stable du module.                |
| `version`  | oui         | Version majeure du contrat consommé. |
| `requires` | non         | Conditions d’application.            |
| `options`  | non         | Données validées par le module.      |

Règles :

- `behavior` est une liste ;
- un module ne peut apparaître qu’une fois par profil ;
- un module inconnu est une erreur ;
- une option inconnue est une erreur ;
- `profile.requires_engine` doit couvrir le `MIN_ENGINE` du module ;
- un module non listé ne peut pas s’appliquer ;
- l’ordre des modules n’a pas de sémantique.

## 3. Registre

Le moteur expose un registre fermé :

```text
name → {version → ModuleDefinition}
```

`ModuleDefinition` contient :

- `NAME` ;
- `VERSION` ;
- `MIN_ENGINE` ;
- `OPTIONS_SCHEMA` ;
- `SUBDEVICE_DISCOVERY` ;
- `validate(options, context)` ;
- `compile(context, options)` ;
- `runtime(context, options)`.

Le registre est copié avec le moteur par `sync_profile_engine.py`.

## 4. Sélection

- le matching choisit un profil ;
- le profil choisit les modules ;
- le module ne choisit jamais un autre profil ;
- un module peut ne rien produire si ses `requires` ou options ne sont pas
  satisfaits ;
- le profil peut désactiver un module en ne le listant pas.

## 5. Autorité du profil

- une entité du profil ne peut pas être remplacée par un module ;
- une collision de clé est une erreur de compilation ;
- un namespace du profil ne peut pas être modifié par un module ;
- le module ne peut pas modifier le polling d’un namespace du profil ;
- une migration d’entité de base vers un module est explicite et versionnée.

## 6. Propriété des namespaces

| Cas                             | Propriétaire              | Droits du module                                           |
| ------------------------------- | ------------------------- | ---------------------------------------------------------- |
| Namespace déclaré par le profil | profil                    | lecture seule via `require_namespace`                      |
| Namespace ajouté par le module  | module                    | méthodes, champs, `content`, polling, `requires`           |
| Polling                         | propriétaire du namespace | le module ne peut demander un poll que pour ses namespaces |
| Entité du profil                | profil                    | aucune collision, aucun remplacement                       |
| Entité du module                | module                    | clé stable, identité calculée par le moteur                |

## 7. API de compilation

```text
CompileContext
  profile_id
  profile_version
  abilities
  existing_namespaces
  existing_entities
  require_namespace(name) -> NamespaceSpec
  add_namespace(...)
  add_entity(...)
  add_subdevice(...)
  add_subdevice_template(name, ...)
  set_energy(...)
  warn(...)
  error(...)
```

Règles :

- un module peut consommer un namespace existant sans le redéclarer ;
- un module peut ajouter un namespace absent ;
- une collision de namespace, de sous-appareil ou de clé est une erreur ;
- le moteur attribue les `uid` ;
- les entités doivent utiliser les plateformes connues ;
- une entité avec `requires` est filtrée par le compilateur ;
- les options sont sérialisables ;
- une erreur de module n’invalide que l’appareil concerné ;
- le module ne peut pas lire de fichiers, ouvrir un réseau ou importer HA.

## 8. API de runtime

```text
RuntimeContext
  uuid
  profile_id
  abilities
  compiled_specs
  device_state
  request_poll(namespace)
  register_subdevice(template_name, subdevice_id)

BehaviorRuntime
  dispatch(namespace, method, payload, sample_time) -> int
  handle_command(entity_key, command, value, state) -> CommandRequest | None
  discover_subdevices(namespace, method, payload) -> iterable[SubDeviceDiscovery]
  snapshot() -> mapping
  close()

CommandRequest
  namespace: str
  method: str = "SET"
  payload: mapping

SubDeviceDiscovery
  template_name: str
  subdevice_id: str
```

Contraintes :

- `dispatch` ne lève jamais vers la couche MQTT ;
- le runtime écrit dans les `EntityState` fournis ;
- plusieurs modules peuvent recevoir le même namespace ; chacun ne modifie que
  ses propres entités ;
- `handle_command` ne fait pas d’I/O ; il retourne une requête ;
- `request_poll` ne fait que signaler un besoin au scheduler ;
- `discover_subdevices` est réservé aux modules hub déclarant la capacité ;
- seuls les templates enregistrés peuvent être instanciés ;
- `snapshot` est sérialisable et namespacé par module ;
- `close` ne supprime aucune entité.

## 9. Identité et cycle de vie

- l’identité utilise la même fonction que les entités de profil ;
- aucun `uid` fourni par le module ;
- clé stable, canal éventuel, classificateurs historiques ;
- aucune suppression automatique ;
- une entité peut devenir indisponible, pas disparaître ;
- un sous-appareil découvert n’est jamais recréé ;
- un sous-appareil disparu n’est pas supprimé ;
- une dépréciation est explicite, versionnée et validée.

## 10. Compatibilité

- un seul moteur est embarqué ;
- plusieurs générations de profils peuvent coexister ;
- `requires_engine` filtre les profils incompatibles ;
- un profil N-1 peut être utilisé ;
- l’intégration émet alors une notification demandant sa mise à jour ;
- le manifeste de modules est signé avec le catalogue ;
- un module absent, incompatible ou de hash différent interdit l’application
  partielle du profil ;
- aucune entité de module n’est créée sans manifeste cohérent.

## 11. Sécurité

- aucun chargement depuis un profil ou `/data` ;
- aucun `eval`, `exec` ou import arbitraire ;
- options en données uniquement ;
- modules livrés avec le paquet ;
- hashes du registre exposés ;
- pas d’accès aux secrets, comptes, ACL ou transport ;
- les modules ne contournent ni le scheduler ni le rate limiting.

## 12. Validation et tests

Chaque module doit fournir :

- tests d’options et de validation ;
- tests de compilation ;
- tests de collision ;
- tests de dispatch et de commande ;
- tests d’erreur et de reprise ;
- tests d’identité ;
- tests de parité broker/cloud ;
- tests fonctionnels avec un profil réel ;
- validation matérielle avant déclaration d’alignement.

Le moteur possède un module factice de conformité.

## 13. Périmètre v1

Inclus :

- modules typés ;
- entités de configuration et de diagnostic ;
- énergie ;
- découverte contrôlée de sous-appareils ;
- manifeste et compatibilité N-1.

Exclus :

- modules utilisateur ;
- découverte arbitraire ;
- remplacement d’entités de base ;
- modules propres à un modèle ;
- Matter/BLE ;
- persistance propre à un module ;
- polling parallèle.

## 14. Points à figer avant implémentation

- visibilité par défaut des entités de configuration/diagnostic ;
- forme exacte du manifeste ;
- premier appareil pilote ;
- périmètre matériel hub ;
- détail du schéma d’options ;
- politique de durée N-1.
