[English](DEVICE-TUNING.md) · **Français**

# Tuning des appareils

La page de tuning permet d’exporter, importer, modifier et tester les profils
d’appareils, puis d’envoyer des commandes typées à un appareil. Elle est
accessible uniquement via l’ingress admin de Home Assistant : icône **tune**
dans l’en-tête, ou route `/tuning`.

Aucune action de cette page ne fonctionne hors ingress. Le catalogue livré
n’est jamais modifié : seules les surcharges sous `/data/device_profiles` sont
écrites, après validation.

> **Schéma 4.** Une surcharge peut déclarer `modules`, leurs `options` et des
> `exceptions`. Le champ `select` force une capability, `priority` change le
> choix automatique, et `enabled: false` la désactive. Voir
> [PROFILE-SCHEMA-4](../specs/PROFILE-SCHEMA-4.md) et
> [EXCEPTIONS-AND-QUIRKS](../specs/EXCEPTIONS-AND-QUIRKS.md).

## Onglet Profils

- Liste des profils effectifs : version, source (`bundled`/`override`), hash et
  nombre d’appareils impactés. Par défaut, seuls les profils détectés sont
  affichés ; la recherche couvre tout le catalogue et l’option **Show all**
  affiche aussi les profils non détectés (choix mémorisé).
- La révision et les hashes sont tronqués avec la valeur complète en infobulle
  et un bouton de copie.
- Éditeur YAML avec validation continue : erreurs avec ligne et colonne,
  avertissements du moteur partagé, diff unifié contre la base effective
  (`bundled` ou `override`).
- **Apply override** : confirmation avec impact, écriture atomique, sauvegarde
  préalable, verrou optimiste par hash et rechargement du catalogue.
- **Revert to bundled** : supprime la surcharge (avec backup préalable).
- **Backups** : liste horodatée ; chaque restauration est elle aussi
  sauvegardée avant écriture.
- **Import** : fichier YAML ou ZIP, validation et dry-run d’abord, application
  après confirmation. Les doublons d’id, entrées hors limites et chemins
  d’archive sont refusés.
- **Export** : YAML d’un profil ou ZIP (surcharges ou catalogue effectif) avec
  manifeste.

Limites serveur : 256 Ko et 5000 lignes par profil, profondeur 32, 100 alias
et 20000 nœuds ; import 2 Mo et 200 profils. Les fichiers sont écrits avec fsync et permissions
restreintes.

## Onglet Simple capture

- sélection de l’appareil et affichage de son descripteur, de son profil, de
  ses entités et de ses commandes déclarées ;
- **Commands** : commandes générées par substitution des canaux et valeurs
  (`$channel`, `$value`), avec confirmation à usage unique, cooldown et audit ;
- panneau **Capture** compact et sticky à gauche : état, compteur de frames,
  démarrage/arrêt et téléchargement ZIP. Un seul panneau pour tout l’onglet.
- option **Capture all MQTT topics (#)** : capture brute de tous les topics.
  Avertissement : le ZIP peut contenir des jetons, identifiants, secrets et
  le trafic de tous les comptes ; ne jamais le publier.

## Onglet Advanced capture

Onglet autonome, sans dépendance avec Simple capture.

- panneau **Capture** compact et sticky à gauche : démarrer, arrêter,
  télécharger le ZIP et envoyer la trame ;
- menus repliés pour `Device`, `Namespace`, `Method`, `From`, `To`, `Header`,
  `Payload`, `Timeout` et `Options` ;
- le choix du device renseigne automatiquement `To` avec
  `/appliance/<uuid>/subscribe` ;
- la trame JSON complète est affichée et éditable en bas de l’onglet : les
  menus la pré-remplissent, puis le JSON final est celui envoyé ;
- cooldown, timeout et taille bornés ; confirmation explicite pour
  `System.Factory`, `Config.Key` et `Config.Wifi` ; audit.

## Codes d’erreur utiles

- `400` : YAML ou commande invalide, valeur/canal hors contraintes.
- `404` : profil, appareil ou backup inconnu.
- `409` : conflit de hash, appareil hors ligne, jeton expiré/réutilisé,
  commande déjà en cours.
- `429` : cooldown de lecture ou de commande (`Retry-After`).
- `503` : broker MQTT local indisponible.
- `504` : l’appareil n’a pas répondu dans le délai.

## Fichiers

| Chemin                      | Contenu                                            |
| --------------------------- | -------------------------------------------------- |
| `/data/device_profiles`     | surcharges YAML (catalogue livré en lecture seule) |
| `/data/profile_backups`     | backups horodatés (20 par profil)                  |
| `/data/profile_audit.jsonl` | audit des profils et des commandes                 |
| `/data/capture`             | sessions de capture et brouillons                  |

Les jetons de confirmation et les identifiants MQTT de lecture restent en
mémoire et ne sont jamais persistés.

## Aucun profil associé à un appareil

Si la fiche affiche **No profile matches this device**, le broker n’a pas encore
reçu le document de capacités (`Appliance.System.Ability`). Depuis la 1.4.4,
l’agent le demande automatiquement dès que l’appareil est en ligne et traite la
réponse sur `/_agent` (les demandes hors ligne ne consomment plus le cooldown) ;
la page se rafraîchit toutes les 20 s et recharge la fiche dès que le profil
apparaît. Un document vide ou corrompu est considéré comme absent.

Le bouton **Refresh ability** (1.4.2+) reste disponible en secours : il demande
immédiatement le document avec une identité app et recharge l’inventaire. Si
l’appareil ne répond jamais à cette requête, le matching reste indisponible
pour ce modèle.

Le panneau principal (liste **Paired devices**, mode avancé) affiche aussi la
version du profil appliqué et un badge **Custom** lorsque le profil vient de
`/data/device_profiles`.

## Voir aussi

- [Ajouter une fonctionnalité sans coder — exemple MRS100](OVERRIDE-MRS100-MOVEMENT.fr.md) :
  capture, surcharge et validation d’un capteur `Movement`.
