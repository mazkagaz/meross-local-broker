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
- [ADR 003 — Capabilities partagées et modules d’entités](architecture/ADR-003-capability-modules.md)
- [ADR 004 — Schéma 4 et compatibilité de release](architecture/ADR-004-schema4-compatibility.md)

### Spécifications

- [Auteur de profils](specs/PROFILE-AUTHORING.md) · [English](specs/PROFILE-AUTHORING.en.md)
- [Schéma de profil 4](specs/PROFILE-SCHEMA-4.md) — normatif à partir du moteur 3.0
- [Contrat module / capability](specs/CAPABILITY-MODULE-CONTRACT.md) — schéma 4
- [Exceptions et quirks](specs/EXCEPTIONS-AND-QUIRKS.md)
- [Compatibilité de release](specs/RELEASE-COMPATIBILITY.md)
- [Matrice de couverture](specs/COVERAGE-MATRIX.md)
- [Contrats API](specs/API-CONTRACTS.md) · [English](specs/API-CONTRACTS.en.md)
- [Format de capture](specs/CAPTURE-FORMAT.md)
- [Volets MRS100](specs/MRS100.md)
- [Prise MSS110](specs/MSS110.md)
- [Contrat de module de comportement v1](specs/MODULE-BEHAVIOR-CONTRACT.md) — legacy

### Schémas JSON

- [Index des schémas](schemas/README.md)
- [Profil v4](schemas/profile-v4.schema.json)
- [Manifeste module](schemas/module-v1.schema.json)
- [Manifeste capability](schemas/capability-v1.schema.json)
- [Manifeste moteur](schemas/engine-manifest-v1.schema.json)
- [Rapport de couverture](schemas/coverage-v1.schema.json)
- [Profil v3 legacy](device-profiles.schema.json)

### Conception

- [D2 — Schéma et moteur](design/D2-PLAN.md)
- [Profils et modules de comportement — avant/après](design/PROFILE-BEHAVIOR-MODULES.md)
- [Journal des décisions schéma 4](design/SCHEMA4-DECISION-LOG.md)
- [Plan M0 — socle contractuel et outillage](design/M0-PLAN.md)
- [Plan M2 — activation pilote MSS et énergie](design/M2-PLAN.md)
- [Plan M3 — familles lumière, volet, thermostat, garage et hub](design/M3-PLAN.md)
- [Plan M3.2 — alignement strict sur la SPEC](design/M3.2-SPEC-ALIGNMENT.md)
- [Profils, télémétrie, horloge et énergie](design/PROFILE-TELEMETRY.md)
- [D2.2 — Chemins, matching, compilation](design/D2.2-PLAN.md)
- [D2b — Parité du catalogue](design/D2b-PARITY.md)
- [Revue du schéma générique v4 — PROF-2](design/PROFILE-GENERIC-V4-REVIEW.md)
- [MSS — calibration électrique et ratios](design/MSS-ELECTRICITY-CALIBRATION.md)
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
- [Compatibilité schéma 4](testing/SCHEMA4-COMPATIBILITY.md)
- [Fixtures et non-régression par appareil](testing/DEVICE-FIXTURES.md)
- [Parité de migration schéma 3 → 4](testing/SCHEMA4-MIGRATION-PARITY.md)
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
