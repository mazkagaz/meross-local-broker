# MSS : profil générique et capacités optionnelles

**Statut : MSP-3 implémenté avec un profil séparé ; validation matérielle MSS620 en MSP-4.**
**Date : 2026-12-09.**

> **Mise à jour MSP-3.** Pour préserver les intégrations antérieures, le
> déploiement utilise un profil distinct `meross.mss.optional`, sélectionné
> uniquement par les moteurs `>=2.7.1` et avec une priorité explicite au-dessus
> de `meross.mss`. Les profils `mss`, `mss305` et `mss310` restent inchangés.
> La fusion éventuelle des entités optionnelles dans `mss` reste MSP-5.

## Objet

Éviter de créer un profil par numéro de série MSS lorsque les différences
relèvent du pays, du format physique ou de la révision matérielle, tout en
gardant la possibilité d’un profil exact ou d’une surcharge broker.

Le document couvre aussi l’exposition des mesures électriques lorsqu’une
appareil annonce `Appliance.Control.Electricity` mais que l’échelle exacte
n’est pas encore validée.

## Constat

- Le matching actuel accepte les préfixes de type, les abilities `all` et
  `any`, et donne priorité au type exact puis au préfixe le plus long.
- `meross.mss` couvre déjà les types `mss*` génériques, mais n’expose que le
  switch.
- `meross.mss305` et `meross.mss310` sont des profils exacts avec mesures.
- `mss620` tombe aujourd’hui dans `meross.mss` par préfixe : il n’a ni profil
  dédié ni mesures, même si son firmware expose `Electricity`.
- La multiplication des variantes régionales ne justifie pas un profil par
  modèle si le protocole et les capacités sont identiques.

## Modèle cible

### Un profil générique, des entités optionnelles

L’approche retenue est :

- un seul profil générique `meross.mss` ;
- le switch ToggleX comme socle ;
- les entités électriques ajoutées **uniquement si** l’appareil annonce les
  abilities correspondantes ;
- les profils exacts `meross.mss305` et `meross.mss310` restent prioritaires ;
- un profil exact `mss620` n’est créé que si le comportement réel l’exige.

| Profil              | Rôle                                       | Priorité          |
| ------------------- | ------------------------------------------ | ----------------- |
| `meross.mss305`     | modèle validé, mesures et échelles connues | exact             |
| `meross.mss310`     | modèle en cours de validation              | exact             |
| `meross.mss`        | socle switch + capacités optionnelles      | préfixe générique |
| profil exact MSS620 | exception future éventuelle                | exact             |

Il n’y a pas de profil `mss6` séparé dans cette conception. Un profil
`mss6 + abilities` gagnerait par préfixe plus long, mais multiplierait les
familles et les profils. À l’inverse, un second profil `mss + abilities` ne
pourrait pas remplacer le `mss` de base sans modification du score : les deux
auraient le même préfixe et le moteur ne sait pas encore départager deux
profils de même préfixe par la spécificité des abilities.

### Contrat de capacité optionnelle

Le profil générique déclare les entités et les namespaces avec un `requires` :

```yaml
entities:
  - key: switch
    platform: switch
    state: ...

  - key: power
    platform: sensor
    requires:
      abilities: [Appliance.Control.Electricity]
    state: ...

payloads:
  Appliance.Control.Electricity:
    requires:
      abilities: [Appliance.Control.Electricity]
```

Deux niveaux sont nécessaires :

- `requires` sur l’entité filtre la création des entités ;
- `requires` sur le payload évite de planifier des GET d’un namespace absent.

Le profil `meross.mss` reste un profil unique. Ses entités optionnelles sont
compilées avec une condition, puis filtrées selon les abilities du descripteur.

### Précédence

1. type exact + sous-type/MAC ;
2. type exact ;
3. profil générique `mss` ;
4. aucun profil, avec avertissement.

Une surcharge broker reste prioritaire sur le profil résolu. Les profils
exacts ne changent pas : `mss305` et `mss310` gagnent toujours sur `mss`.

### Pourquoi cette approche plutôt qu’un profil par famille

- pas de prolifération de préfixes `mss1`, `mss3`, `mss6` ;
- un MSS620, MSS620r ou un futur `mss*` avec électricité est couvert ;
- un MSS sans électricité reste sur le switch seul ;
- les profils exacts conservent leurs échelles et leurs quirks ;
- le matching ne change pas ;
- le prix est dans le schéma et le compilateur, pas dans le moteur de matching.

### Quand le matching a lieu

Le matching n’est pas continu. Il se produit à des moments précis.

#### Intégration Home Assistant

Dans `broker_adapter.async_setup()` :

1. la liste des appareils est récupérée ;
2. chaque appareil est décrit avec `async_describe()` ;
3. `async_identify()` attend successivement :
   - `Appliance.System.All` ;
   - puis `Appliance.System.Ability` ;
4. le descripteur est construit avec ces deux réponses ;
5. `_match_profiles()` est appelé **après** la boucle de description.

Le délai de description est de **5 secondes** (`_DESCRIBE_TIMEOUT`).
`_match_profiles()` utilise ensuite `frozenset(descriptor["abilities"])`
comme source des abilities.

Si un appareil ne répond pas à `System.All` ou `System.Ability`, sa description
échoue ; il n’entre pas dans les descripteurs et n’est pas matché. Ce n’est pas
un cas d’ability « arrivée plus tard » : c’est une description incomplète.

Si l’appareil répond à `System.Ability` avec un payload vide, la description
peut réussir avec `abilities = frozenset()`. Dans ce cas, le profil générique
qui exige `ToggleX`/`Electricity` ne matchera pas ; seul un profil exact sans
contrainte d’ability pourrait encore matcher.

#### Changement de catalogue

L’intégration vérifie la révision du catalogue toutes les **60 secondes**
(`CATALOG_CHECK_INTERVAL`). Quand elle change :

- le catalogue est rechargé ;
- les mises à jour sont signalées ;
- le matching n’est pas réappliqué automatiquement ;
- un rechargement de l’intégration ou l’installation du profil relance le
  setup et donc le matching.

#### Broker

Le broker demande `System.All` et `System.Ability` lors de la découverte et
rafraîchit les abilities si elles ont plus de **24 heures**
(`_ABILITY_REFRESH_INTERVAL_SECONDS`), avec un cooldown de **300 secondes**
(`_ABILITY_REQUEST_COOLDOWN_SECONDS`).

Le broker ne pousse pas un profil vers l’intégration. Il utilise le matching :

- pour la politique d’horloge, avec un cache indexé par révision du catalogue,
  date de mise à jour des abilities, type et sous-type ;
- dans l’admin et le tuning, à la demande.

#### Conséquence pour le profil générique

Pour tout appareil décrit avec succès, les abilities sont nécessairement
présentes au moment du matching. L’approche `mss` + entités optionnelles n’est
donc pas fragilisée par un ordre d’arrivée des messages.

Le vrai cas limites est l’échec de description : appareil hors ligne, timeout
de 5 s ou réponse invalide. Dans ce cas, il n’y a pas de profil à appliquer
tant que le setup n’est pas relancé.

Une ability qui change après le setup ne déclenche pas de re-matching des
entités de l’intégration : le broker peut réévaluer sa politique d’horloge,
mais l’intégration doit être rechargée pour recréer les entités selon le
nouveau profil.

### Schéma et compilation

Le schéma doit ajouter un champ `requires` :

```yaml
requires:
  abilities:
    - Appliance.Control.Electricity
```

Emplacements possibles :

- sur une entité ;
- sur un namespace/payload.

Le compilateur doit :

1. conserver la condition dans l’entité compilée ;
2. exclure les entités dont l’ability est absente ;
3. exclure le polling des namespaces optionnels absents ;
4. ne pas créer d’entités mortes pour les MSS sans `Electricity`.

Le filtrage peut se faire :

- à la compilation, en passant les abilities du descripteur ;
- ou après compilation, dans l’adaptateur, avant la création du runtime.

La première option est préférable : elle évite de compiler des entités qui ne
seront jamais utilisées et rend le résultat déterministe.

Les `unique_id` restent ceux du profil générique ; une entité optionnelle
apparaît seulement quand sa capacité est présente. Un rechargement est
nécessaire si les abilities changent après le setup.

## Électricité sans échelle validée

Une ability `Electricity` prouve l’existence du namespace, pas la justesse des
échelles.

Proposition :

- exposer les entités avec une échelle par défaut fournie par le profil
  générique ;
- marquer la mesure comme `default` / `provisional` ;
- ne jamais la présenter comme validée matériellement ;
- permettre une calibration locale ;
- ne pas utiliser la calibration pour modifier le profil signé.

Les entités concernées sont la tension, le courant, la puissance et, si le
profil la déclare, l’énergie. L’énergie dérivée doit être calculée après
application de la calibration de puissance.

## Calibration éditable

Ajouter, pour les profils qui l’autorisent, des entités `number` de calibration :

- `Voltage scale` ;
- `Current scale` ;
- `Power scale` ;
- éventuellement `Energy scale` si une consommation brute existe.

Caractéristiques proposées :

- valeur par défaut 1.0, multiplicateur de l’échelle du profil ;
- catégorie diagnostic/configuration ;
- persistance par appareil ;
- reset vers la valeur du profil ;
- plage bornée et refus des valeurs nulles ou négatives ;
- état `calibrated` / `default` visible.

Un changement de calibration de puissance doit invalider ou réinitialiser les
totaux d’énergie dérivés, sinon les kWh mélangent deux échelles.

## voltageRatio et electricityRatio

### Ce que le device renvoie

Exemple observé :

```json
{
  "electricity": {
    "channel": 0,
    "current": 33,
    "voltage": 2237,
    "power": 3233,
    "config": { "voltageRatio": 188, "electricityRatio": 100 }
  }
}
```

Le protocole public documente :

- `current` en mA ;
- `voltage` en dixièmes de volt ;
- `power` en mW ;
- `voltageRatio` et `electricityRatio` comme champs de configuration, sans
  formule d’application ;
- `SET` sur `ConsumptionConfig` refusé.

### Valeurs recueillies

| Source                                  | Modèle    | Matériel / firmware | voltageRatio | electricityRatio | maxElectricityCurrent | Exemple brut                                                          |
| --------------------------------------- | --------- | ------------------- | -----------: | ---------------: | --------------------: | --------------------------------------------------------------------- |
| capture locale 2026-12-08, MSS310 ciblé | `mss310`  | `us` / 2.1.17       |          188 |              100 |                absent | courant 33–37, tension 2218–2237, puissance 1410–3233                 |
| même capture, second MSS310             | `mss310`  | `un` / 2.1.16       |          188 |              100 |                absent | courant 33–51, tension 2218–2256, puissance 940–4643                  |
| trace meross_lan                        | `mss310`  | `us` / 2.1.17       |          186 |              121 |                absent | courant 0, tension 2380, puissance 0                                  |
| trace meross_lan                        | `mss310r` | `un` / 2.1.4        |          188 |              100 |                absent | courant 0–95, tension 2162–2180, puissance 0–1710                     |
| trace meross_lan                        | `mss305`  | `un` / 8.3.15       |          188 |              101 |                 14000 | courant 290, tension 2331, puissance 5297                             |
| trace meross_lan                        | `mts960`  | `eu` / 4.2.6        |   187 ou 188 |       102 ou 100 |                absent | courant ≈ 7900, tension 2312, puissance ≈ 1,84 × 10⁶                  |
| trace meross_lan                        | `mts200`  | `us` / 7.6.7        |          101 |              104 |                 16000 | courant 0, tension 2484                                               |
| logs ioBroker                           | MSS310    | non précisé         |          188 |              100 |                absent | courant 34, tension 2256, puissance 808 ; courant 81, puissance 11129 |
| forum La Fibre                          | MSS310    | non précisé         |          188 |              102 |                absent | courant 65, tension 2350, puissance 8360                              |

Les valeurs de `maxElectricityCurrent` ressemblent à une limite de courant
(11000, 14000, 16000), pas à un facteur d’échelle.

### Pourquoi meross_lan les ignore

- `devices/mss.py` applique des échelles fixes : puissance et courant ÷ 1000,
  tension ÷ 10 ;
- les champs `config` ne sont pas utilisés dans ce calcul ;
- `Appliance.Control.ConsumptionConfig` est traité comme `FACTORY_IGNORE` dans
  l’initialisation des namespaces ;
- le handler MQTT ne fait que répondre au `PUSH` de `ConsumptionConfig` pour
  éviter que certains MSS coupent la connexion ;
- le mainteneur indique ne jamais avoir réussi à modifier ces valeurs.

### Hypothèses à tester

1. `voltageRatio` et `electricityRatio` sont des gains de calibration d’ADC
   appliqués **dans le firmware**, avant l’exposition des valeurs déjà
   converties.
2. Ils ne sont pas applicables côté client sans les comptes ADC bruts ou une
   formule officielle.
3. Ils peuvent servir d’indice de révision/calibration, pas de correction
   automatique.
4. `voltage / voltageRatio` n’est pas constant dans les traces collectées : il
   ne suffit donc pas à déduire une formule linéaire simple.
5. `maxElectricityCurrent` peut servir de borne de validation ou de limite
   d’entité, pas d’échelle.

### Matériel identifié et comptes bruts

La piste décisive est le circuit de mesure, pas seulement l’encodage du JSON.

| Variante MSS310  | SoC                      | Circuit de mesure | Accès connu                                                 |
| ---------------- | ------------------------ | ----------------- | ----------------------------------------------------------- |
| v1               | MT7688KN, MIPS, 8 Mo DDR | HLW8032           | UART console 57600 8N1 ; telnet en mode AP ; dump SPI 2 Mo  |
| v2               | MT7682SN, ARM Cortex-M4  | HLW8032           | firmware FOTA MediaTek, pas de Linux documenté              |
| HW 6.0.0 récente | RTL8710CF                | non confirmé      | pads TX/RX visibles ; relevés à zéro sur le firmware 6.3.21 |

Le HLW8032 est un metteur d’énergie UART, pas un ADC interne :

- trame de 24 octets ;
- registres 24 bits : `V_para`, `V_val`, `I_para`, `I_val`,
  `P_para`, `P_val` ;
- formules constructeur :
  - `V = (V_para / V_val) × Vk`
  - `I = (I_para / I_val) × Ik`
  - `P = (P_para / P_val) × Vk × Ik`
- version non isolée avec 4 × 470 kΩ : `Vk = 1,88` ;
- shunt 1 mΩ : `Ik = 1,00`.

Cela explique directement les ratios Meross :

- `voltageRatio = 188` → `Vk = 1,88` ;
- `electricityRatio = 100` → `Ik = 1,00` ;
- `102` → `1,02` ;
- `121` → `1,21`.

Ce sont donc des **centièmes fixes**, pas un bitfield Q5.3 ni un mot à inverser. Le Q5.3 et l’endianness sont abandonnés comme explications principales.

Pour récupérer les comptes bruts :

1. **Écoute UART du HLW8032** : capter la ligne TX du HLW8032 vers le SoC
   avec un analyseur logique ou un adaptateur USB-UART à 4800 bauds, puis
   décoder les 24 octets. C’est la méthode la plus directe.
2. **Console du SoC v1** : UART 57600 8N1, U-Boot puis console ; le dump SPI
   permet d’extraire le firmware et de chercher le pilote HLW8032.
3. **Firmware v1** : image `mss310-us-v1-rc0115.bin`, uImage/eCos ; rechercher
   les accès UART et les constantes de calibration.
4. **Telnet v1** : disponible en mode AP, mais aucune commande documentée ne
   lit directement le HLW8032.
5. **MQTT** : aucun namespace ne publie `V_para`, `V_val`, etc. Seules les
   valeurs calculées et les ratios sont exposés.

Sécurité : ces prises utilisent une alimentation non isolée ; la masse
numérique peut être reliée au secteur. Toute capture UART doit se faire avec
une alimentation isolée et un équipement adapté, par une personne qualifiée.

### Hypothèse endianness

Les ratios arrivent dans un payload JSON sous forme d’entiers décimaux. Un
client ne peut donc pas « changer l’endianness » d’une valeur déjà décodée :
le firmware a déjà converti ses registres internes en entier JSON.

Si l’on suppose malgré tout que les entiers sont des mots de 16 bits dont les
octets auraient été inversés, on obtient :

| Valeur |    Hex | Octets inversés | Valeur inversée | Lecture plausible  |
| -----: | -----: | --------------: | --------------: | ------------------ |
|    186 | 0x00BA |           BA 00 |           47616 | non                |
|    187 | 0x00BB |           BB 00 |           47872 | non                |
|    188 | 0x00BC |           BC 00 |           48128 | non                |
|    101 | 0x0065 |           65 00 |           25856 | non                |
|    100 | 0x0064 |           64 00 |           25600 | non                |
|    102 | 0x0066 |           66 00 |           26112 | non                |
|    104 | 0x0068 |           68 00 |           26624 | non                |
|    121 | 0x0079 |           79 00 |           30976 | non                |
|  11000 | 0x2AF8 |           F8 2A |           63530 | 63,5 A, improbable |
|  14000 | 0x36B0 |           B0 36 |           45110 | 45,1 A, improbable |
|  16000 | 0x3E80 |           80 3E |           32830 | 32,8 A, improbable |

Les valeurs inversées ne sont pas cohérentes avec des ratios de calibration
ni avec des limites de courant plausibles. L’hypothèse little/big endian ne
produit pas de lecture meilleure que la lecture décimale directe.

Elle pourrait seulement être pertinente si l’on observait les octets bruts
d’un registre ou d’une trame binaire, ce qui n’est pas le cas ici.

### Hypothèse 5 bits + 3 bits (Q5.3)

Un découpage plus intéressant est **5 bits de poids fort + 3 bits de poids
faible**, soit un entier et une fraction en huitièmes.

| Valeur | Binaire  | 5 bits hauts | 3 bits bas | Lecture Q5.3 |
| -----: | -------- | -----------: | ---------: | -----------: |
|    186 | 10111010 |           23 |          2 |       23,250 |
|    187 | 10111011 |           23 |          3 |       23,375 |
|    188 | 10111100 |           23 |          4 |       23,500 |
|    101 | 01100101 |           12 |          5 |       12,625 |
|    100 | 01100100 |           12 |          4 |       12,500 |
|    102 | 01100110 |           12 |          6 |       12,750 |
|    104 | 01101000 |           13 |          0 |       13,000 |
|    121 | 01111001 |           15 |          1 |       15,125 |

Observations :

- tous les ratios observés tiennent dans 8 bits ;
- la partie haute reste dans une plage plausible de 5 bits (12 à 23) ;
- la partie basse reste dans 0–6, donc dans les 8 valeurs possibles de 3 bits ;
- les trois valeurs MSS310 `186/187/188` partagent exactement la même partie
  haute `23` et ne diffèrent que de 2, 3 ou 4 huitièmes ;
- les valeurs `100/101/102` partagent la partie haute `12` et diffèrent de
  4, 5 ou 6 huitièmes ;
- `104` passe à `13,000` et `121` à `15,125`, ce qui ressemble à une
  progression par pas de 1/8.

C’était la piste la plus prometteuse avant l’identification du HLW8032.
Depuis, `Vk = 1,88` et `Ik = 1,00` expliquent directement `188` et `100` en
centièmes : le Q5.3 n’est plus retenu comme explication principale.

Deux lectures restent possibles :

1. **coefficient fixe Q5.3** : `188` = 23,5, `100` = 12,5 ;
2. **5 bits de facteur + 3 bits de plage** : la partie basse sélectionnerait
   une plage de charge. Cette seconde lecture est moins probable ici : dans
   la capture, le couple reste constant alors que la puissance varie, et les
   valeurs basses ressemblent davantage à des huitièmes qu’à un sélecteur.

Il reste à trouver la formule qui applique ce coefficient aux comptes ADC.
Sans comptes bruts, on ne peut pas vérifier si `23,5` est un rapport de
diviseur, un gain ou une constante de conversion.

### Hypothèse bitfield / facteurs multiples

Une autre lecture est possible : les entiers pourraient être des champs
compactés contenant plusieurs facteurs de calibration, par exemple un facteur
par niveau de charge. Les valeurs observées ne confirment pas cette lecture.

| Champ                 | Décimal |    Hex | Binaire          |
| --------------------- | ------: | -----: | ---------------- |
| voltageRatio          |     186 | 0x00BA | 10111010         |
| voltageRatio          |     187 | 0x00BB | 10111011         |
| voltageRatio          |     188 | 0x00BC | 10111100         |
| voltageRatio          |     101 | 0x0065 | 01100101         |
| electricityRatio      |     100 | 0x0064 | 01100100         |
| electricityRatio      |     101 | 0x0065 | 01100101         |
| electricityRatio      |     102 | 0x0066 | 01100110         |
| electricityRatio      |     104 | 0x0068 | 01101000         |
| electricityRatio      |     121 | 0x0079 | 01111001         |
| maxElectricityCurrent |   11000 | 0x2AF8 | 0010101011111000 |
| maxElectricityCurrent |   14000 | 0x36B0 | 0011011010110000 |
| maxElectricityCurrent |   16000 | 0x3E80 | 0011111010000000 |

Observations :

- les ratios tiennent sur un octet utile (`0x00BA` à `0x00BC`, `0x0064` à
  `0x0079`) ;
- aucune position de bit réservée ne se dégage : les nibbles hauts et bas
  varient indépendamment et aucun motif de version ou de niveau de charge
  n’apparaît ;
- `maxElectricityCurrent` vaut exactement 11000, 14000 ou 16000, ce qui
  ressemble à des milliampères décimaux (11, 14 et 16 A) plutôt qu’à un
  bitfield ;
- les ratios peuvent se lire naturellement en centièmes : 188 → 1,88,
  186 → 1,86, 100 → 1,00, 102 → 1,02, 121 → 1,21. C’est l’hypothèse la plus
  simple ;
- dans une même capture, le couple de ratios reste constant alors que la
  puissance varie de 1,4 à 3,2 W : le champ ne change pas avec le niveau de
  charge.

Conclusion provisoire : l’hypothèse de **facteurs fixes en centièmes** est
plus parcimonieuse que celle d’un bitfield. Cela n’exclut pas que le firmware
utilise ces coefficients pour plusieurs plages internes, mais les valeurs
publiées ne permettent pas de le démontrer.

Pour chercher dans cette direction, il faudrait :

- beaucoup plus d’exemplaires par modèle, avec ratios et erreurs mesurées ;
- vérifier si les nibbles ou octets hauts sont corrélés à une révision
  matérielle ;
- capturer les ratios à plusieurs niveaux de charge sur le même appareil ;
- chercher un namespace ou un debug exposant les comptes ADC bruts ;
- comparer les valeurs à celles d’un compteur BL0937/HLW8012 si le matériel
  exact est identifié.

## Écarts mesurés publiquement

Aucune source publique trouvée ne fournit, pour **la même unité**, à la fois :

- une mesure de référence ;
- les valeurs MQTT brutes ;
- les ratios `voltageRatio` / `electricityRatio` ;
- le firmware et le matériel.

Les données disponibles se répartissent donc en deux familles.

### Écarts mesurés sans ratios

| Source                        | Modèle | Charge / référence                                   | Écart rapporté                             | Ratios      |
| ----------------------------- | ------ | ---------------------------------------------------- | ------------------------------------------ | ----------- |
| ocentrum, test 2026           | MSS310 | bouilloire 2940 W, PF 1,00, réf. SMETS2 + Fluke 1738 | **+2,4 %**                                 | non fournis |
| ocentrum, test 2026           | MSS310 | compresseur de réfrigérateur 82 W, PF 0,63           | **−11,7 %**                                | non fournis |
| ocentrum, test 2026           | MSS310 | pompe de vidange 38 W, PF 0,55                       | **−14,2 %**                                | non fournis |
| ocentrum, test 2026           | MSS310 | 2,1 W et 0,8 W                                       | affiché **0 W**                            | non fournis |
| chip.de, test 2022 (rapporté) | MSS310 | 0,5 / 2 / 8 / 60 / 1500 W                            | −100 % / +3,0 % / +2,3 % / +4,7 % / +2,0 % | non fournis |
| akkutest (rapporté)           | MSS310 | charges non détaillées                               | environ **±2 %**                           | non fournis |
| smarthomedeck (rapporté)      | MSS310 | PC de jeu, 320 W vraie puissance, PF 0,85            | environ **+20 %** (385 W affichés)         | non fournis |

Ces tests sont utiles pour établir qu’un écart existe, mais ils ne permettent pas de relier l’écart aux ratios du même appareil.

### Ratios observés sans mesure de référence

| Source                     | Modèle / firmware        | voltageRatio | electricityRatio | maxElectricityCurrent | Valeurs brutes                                                              |
| -------------------------- | ------------------------ | -----------: | ---------------: | --------------------: | --------------------------------------------------------------------------- |
| discussion meross_lan #152 | MSS310, firmware inconnu |          188 |              100 |                absent | tension ~250 V rapportée, courant jugé trop haut, aucune référence chiffrée |
| forum La Fibre             | MSS310, firmware inconnu |          188 |              102 |                absent | I 65, U 2350, P 8360 ; comparaison à un wattmètre à 15 €, sans chiffres     |
| trace meross_lan           | mss310 us / 2.1.17       |          186 |              121 |                absent | I 0, U 2380, P 0                                                            |
| trace meross_lan           | mss310r un / 2.1.4       |          188 |              100 |                absent | I 0–95, U 2162–2180, P 0–1710                                               |
| trace meross_lan           | mss305 un / 8.3.15       |          188 |              101 |                 14000 | I 290, U 2331, P 5297                                                       |
| capture locale 2026-12-08  | mss310 us / 2.1.17       |          188 |              100 |                absent | I 33–37, U 2218–2237, P 1410–3233                                           |
| capture locale 2026-12-08  | mss310 un / 2.1.16       |          188 |              100 |                absent | I 33–51, U 2218–2256, P 940–4643                                            |

### Ce qu’il faudrait collecter pour conclure

Pour chaque appareil :

1. modèle, sous-type, matériel, firmware ;
2. ratios lus via `Appliance.Control.ConsumptionConfig` et via `Electricity` ;
3. charge stable connue, avec facteur de puissance ;
4. mesure de référence simultanée : tension, courant, puissance active ;
5. valeurs MQTT brutes et valeurs converties par l’intégration ;
6. répétition sur au moins deux niveaux de charge.

La fiche minimale serait :

| Appareil  | HW/FW     | Charge    | Référence V/I/P/PF | Brut V/I/P | Ratios    | Converti V/I/P | Erreur    | Calibration appliquée              |
| --------- | --------- | --------- | ------------------ | ---------- | --------- | -------------- | --------- | ---------------------------------- |
| à remplir | à remplir | à remplir | à remplir          | à remplir  | à remplir | à remplir      | à remplir | échelle fixe, ratios non appliqués |

Tant que ces triplets ne sont pas disponibles, les ratios restent des
métadonnées de diagnostic et non une correction.

## Décisions proposées

- profil générique `mss` + capacités optionnelles, plutôt qu’un profil par
  numéro de série ;
- composition générée à la construction ;
- pas de sonde active dans le flux normal ;
- électricité exposée avec échelle par défaut et état provisoire ;
- calibration locale éditable, persistante et réinitialisable ;
- ratios Meross conservés comme métadonnées de diagnostic tant qu’aucune
  formule n’est prouvée ;
- profil exact ou surcharge broker pour toute exception réelle.

## Questions ouvertes

- Les entités optionnelles doivent-elles être filtrées à la compilation ou à
  la création du runtime ?
- Quelles capacités doivent rester optionnelles : `Electricity`, `ConsumptionX`,
  `ConsumptionConfig`, autres ?
- Les abilities suffisent-elles à choisir le profil énergie pour tous les MSS ?
- Les échelles par défaut doivent-elles être portées par le profil générique
  ou par des profils exacts ?
- Faut-il exposer l’énergie dérivée si la puissance est seulement provisoire ?
- La calibration doit-elle être stockée côté intégration ou côté broker pour
  être partagée entre consommateurs ?
- Peut-on obtenir un jour les comptes ADC ou une formule officielle pour
  exploiter réellement `voltageRatio`/`electricityRatio` ?
