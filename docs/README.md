# Documentation du broker

## Organisation

- `architecture/` — vue système, décisions structurantes et diagrammes.
- `specs/` — documents normatifs : profils, API, capture, MRS100, MSS110.
- `design/` — plans de lots, archives de conception et guides d’implémentation.
- `testing/` — stratégie, scénarios fonctionnels et matrice de traçabilité.
- `operations/` — build, publication et procédures d’exploitation.
- `guides/` — guides utilisateur : tuning, surcharge et exemples pas à pas.
- `history/` — historique transversal de la suite Meross Local.

Les documents de conception peuvent évoluer ; les fichiers de `specs/` font foi
pour les formats et les contrats.

## Index

### Architecture

- [Vue d’ensemble](architecture/OVERVIEW.md)
- [D0 — Architecture cible](architecture/D0-ARCHITECTURE.md)
- [Diagramme](architecture/arch.drawio)
- [ADR 002 — Modules de comportement](architecture/ADR-002-behavior-modules.md)

### Spécifications

- [Auteur de profils](specs/PROFILE-AUTHORING.md) · [English](specs/PROFILE-AUTHORING.en.md)
- [Contrats API](specs/API-CONTRACTS.md) · [English](specs/API-CONTRACTS.en.md)
- [Format de capture](specs/CAPTURE-FORMAT.md)
- [Volets MRS100](specs/MRS100.md)
- [Prise MSS110](specs/MSS110.md)
- [Contrat de module de comportement](specs/MODULE-BEHAVIOR-CONTRACT.md)

### Conception

- [D2 — Schéma et moteur](design/D2-PLAN.md)
- [Profils et modules de comportement — avant/après](design/PROFILE-BEHAVIOR-MODULES.md)
- [Profils, télémétrie, horloge et énergie](design/PROFILE-TELEMETRY.md)
- [D2.2 — Chemins, matching, compilation](design/D2.2-PLAN.md)
- [D2b — Parité du catalogue](design/D2b-PARITY.md)
- [MSS par familles et calibration électrique](design/MSS-FAMILIES-AND-ELECTRICITY.md)
- [D4 — Surcharges, capture, rechargement](design/D4-GUIDE.md)
- [Page de tuning des appareils — plan V1 → V2](design/TUNING-PAGE.md)
- [Broker autonome pour HA Container — plan](design/DOCKER-STANDALONE.md)
- [Archive du patch MRS100](design/MRS100_PATCH.md)

### Guides

- [Tuning des appareils](guides/DEVICE-TUNING.fr.md)
- [Ajouter une fonctionnalité sans coder — exemple MRS100](guides/OVERRIDE-MRS100-MOVEMENT.fr.md)
- [Broker sous Home Assistant Container (Docker)](guides/DOCKER.fr.md)
- [Contrôles avant push](guides/PREFLIGHT.md)

### Histoire

- [Historique de la suite Meross Local](history/PROJECT-HISTORY.md) · [English](history/PROJECT-HISTORY.en.md)

### Tests

- [Stratégie et exécution](testing/TESTING.md)
- [Scénarios fonctionnels F1–F8](testing/FUNCTIONAL-TESTS.md)
- [Matrice de traçabilité](testing/TRACEABILITY.md)
- [MSS capabilities — non-régression](testing/MSS-CAPABILITIES-REGRESSION.md)
- [Modules de comportement — plan de test](testing/BEHAVIOR-MODULES.md)
- [Environnement de test Docker (HA Container + broker)](../tests/docker/README.md)
- [Test E2E sous Supervisor réel](../tests/supervisor/README.md)

### Exploitation

- [Construction et publication](operations/BUILDING.md)

### Traductions

- [Politique de traduction](TRANSLATIONS.md)
- [Glossaire français / anglais](TRANSLATION-GLOSSARY.md)

Les documents techniques restent en français ; `PROFILE-AUTHORING`,
`API-CONTRACTS` et `PROJECT-HISTORY` disposent d’une traduction anglaise. Le README et le `DOCS.md`
de l’add-on sont publiés en anglais avec une version française en `*.fr.md`.
