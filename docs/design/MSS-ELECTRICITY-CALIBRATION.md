# MSS — calibration électrique et ratios

- **Statut** : document de design (migration PROF-2, 2026-12-20).
- **Provenance** : migre la partie calibration de
  `docs/design/MSS-FAMILIES-AND-ELECTRICITY.md` (daté 2026-12-09), supprimé
  par cette PR et conservé dans l’historique Git. Aucune référence de lignes
  ne pointe ce fichier supprimé : la substance ci-dessous est autoportante.
  Les tables de captures détaillées du document source (ratios observés par
  source, écarts mesurés publiquement) restent consultables dans l’historique
  Git.
- **Sources des faits** : `mss.yaml` et `mss_optional.yaml`
  (`meross_local_broker/rootfs/opt/custom_broker/device_profiles/`), le
  document source cité ci-dessus.

> **Sécurité : ces prises utilisent une alimentation non isolée ; la masse
> numérique peut être reliée au secteur. Toute capture UART doit se faire avec
> une alimentation isolée et un équipement adapté, par une personne
> qualifiée.**

## 1. Échelles par défaut consignées dans les profils

Échelles Meross par défaut, déclarées dans `mss.yaml` et `mss_optional.yaml`
(champs du payload `Appliance.Control.Electricity` et `state` des entités,
vérifié dans les deux profils) :

| Grandeur | Échelle | Unité | Lecture brute |
| -------- | ------- | ----- | ------------- |
| `current` | `0.001` | A | mA |
| `voltage` | `0.1` | V | dixièmes de volt |
| `power` | `0.001` | W | mW |
| `consumption` | `0.001` | kWh | — |

Les variantes MSS sont calibrées en firmware ; `voltageRatio` /
`electricityRatio` ne sont pas appliqués côté client (commentaire porté par
`mss_optional.yaml` : « Default Meross scales. MSS variants are calibrated in
firmware; voltageRatio/electricityRatio are not applied client-side »).

## 2. Ratios `voltageRatio` / `electricityRatio`

### 2.1 Ce que renvoie l’appareil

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

Le protocole public documente `current` en mA, `voltage` en dixièmes de volt,
`power` en mW, et `voltageRatio`/`electricityRatio` comme champs de
configuration **sans formule d’application** ; le `SET` sur
`Appliance.Control.ConsumptionConfig` est refusé.

### 2.2 Lecture en centièmes — provenance

L’identification « centièmes fixes » vient du **document source lui-même**
(`MSS-FAMILIES-AND-ELECTRICITY.md`, voir provenance en tête) : sa conclusion
provisoire était que l’hypothèse de **facteurs fixes en centièmes** est plus
parcimonieuse que celle d’un bitfield. La roadmap (ligne « MSS electricity
calibration ») n’en est que l’écho ; le présent document est la référence.

Substance de l’analyse du document source, migrée :

- le circuit de mesure identifié est un **HLW8032**, metteur d’énergie UART
  (trame de 24 octets, registres 24 bits `V_para`/`V_val`, `I_para`/`I_val`,
  `P_para`/`P_val`), pas un ADC interne ;
- formules constructeur : `V = (V_para / V_val) × Vk`,
  `I = (I_para / I_val) × Ik`, `P = (P_para / P_val) × Vk × Ik` ;
- version non isolée avec 4 × 470 kΩ : `Vk = 1,88` ; shunt 1 mΩ : `Ik = 1,00` ;
- d’où la lecture directe des ratios Meross : `voltageRatio = 188` →
  `Vk = 1,88` ; `electricityRatio = 100` → `Ik = 1,00` ; `102` → `1,02` ;
  `121` → `1,21`. Ce sont des **centièmes fixes**, pas un bitfield Q5.3 ni un
  mot à inverser.

Hypothèses écartées par le document source (conclusions migrées) :

- **endianness** : les ratios arrivent en entiers décimaux JSON déjà décodés ;
  les valeurs à octets inversés (ex. `188` → 48128) ne sont cohérentes ni avec
  des ratios de calibration ni avec des limites de courant plausibles ;
- **Q5.3 (5 bits + 3 bits)** : piste la plus prometteuse avant
  l’identification du HLW8032 (`188` = 23,5 et `100` = 12,5 en Q5.3), mais
  `Vk = 1,88`/`Ik = 1,00` expliquent directement `188`/`100` en centièmes —
  le Q5.3 n’est plus retenu comme explication principale ;
- **bitfield / facteurs multiples** : aucune position de bit réservée ne se
  dégage des valeurs observées ; `maxElectricityCurrent` vaut exactement
  11000, 14000 ou 16000, ce qui ressemble à des milliampères décimaux
  (11, 14, 16 A) plutôt qu’à un bitfield.

### 2.3 Nuance et statut actuel

- L’identification porte sur la **lecture** des ratios (centièmes) ; la
  **formule qui les applique aux comptes ADC reste non prouvée** — sans
  comptes bruts, on ne peut pas vérifier si le coefficient est un rapport de
  diviseur, un gain ou une constante de conversion.
- `voltage / voltageRatio` n’est pas constant dans les traces collectées :
  il ne suffit pas à déduire une formule linéaire simple.
- `maxElectricityCurrent` peut servir de borne de validation ou de limite
  d’entité, pas d’échelle.
- Tant que la formule n’est pas prouvée, les ratios restent des **métadonnées
  de diagnostic, pas une correction**.

## 3. Décisions conservées

Reprises du document source et conservées par PROF-2 :

- **calibration locale éditable, persistante, réinitialisable** : entités de
  calibration par profil qui l’autorise (tension, courant, puissance,
  éventuellement énergie), valeur par défaut 1.0 comme multiplicateur de
  l’échelle du profil, catégorie diagnostic/configuration, persistance par
  appareil, reset vers la valeur du profil, plage bornée avec refus des
  valeurs nulles ou négatives, état `calibrated`/`default` visible ;
- un changement de calibration de puissance **invalide ou réinitialise les
  totaux d’énergie dérivés**, sinon les kWh mélangent deux échelles ;
- la calibration ne modifie pas le profil signé ;
- les ratios Meross sont conservés comme **métadonnées de diagnostic** tant
  qu’aucune formule n’est prouvée.

## 4. Conditions de validation d’échelle

Pour conclure sur les échelles, il faudrait collecter, pour chaque appareil :

1. modèle, sous-type, matériel, firmware ;
2. ratios lus via `Appliance.Control.ConsumptionConfig` et via `Electricity` ;
3. charge stable connue, avec facteur de puissance ;
4. mesure de référence simultanée : tension, courant, puissance active ;
5. valeurs MQTT brutes et valeurs converties par l’intégration ;
6. répétition sur au moins deux niveaux de charge.

Fiche minimale (table vierge) :

| Appareil | HW/FW | Charge | Référence V/I/P/PF | Brut V/I/P | Ratios | Converti V/I/P | Erreur | Calibration appliquée |
| -------- | ----- | ------ | ------------------ | ---------- | ------ | -------------- | ------ | --------------------- |
| à remplir | à remplir | à remplir | à remplir | à remplir | à remplir | à remplir | à remplir | échelle fixe, ratios non appliqués |

Tant que ces triplets (référence / brut / ratios) ne sont pas disponibles pour
une même unité, les ratios restent des métadonnées de diagnostic et non une
correction.

## 5. Questions ouvertes

Questions du document source propres à la calibration (celles relatives au
profil générique ne migrent pas : elles sont réglées par
`PROFILE-GENERIC-V4-REVIEW.md`, sections A/B/C) :

- **vive** — faut-il exposer l’énergie dérivée si la puissance est seulement
  provisoire ?
- **vive** — les échelles par défaut doivent-elles être portées par le profil
  générique ou par des profils exacts ?
- la calibration doit-elle être stockée côté intégration ou côté broker pour
  être partagée entre consommateurs ?
- peut-on obtenir un jour les comptes ADC ou une formule officielle pour
  exploiter réellement `voltageRatio`/`electricityRatio` ?
