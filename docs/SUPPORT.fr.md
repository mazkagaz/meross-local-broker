# Appareils supportés

**Dernière vérification :** 2026-12-05

Le projet prend en charge les familles pour lesquelles un profil broker est
livré. Le MRS100 est la référence de test, pas le seul appareil supporté.

<!-- BEGIN DEVICE TABLE -->

| Famille                      | Statut                                                                                                 |
| ---------------------------- | ------------------------------------------------------------------------------------------------------ |
| MRS100 (volets)              | Supporté — référence validée                                                                           |
| MSS110 (prises)              | Supporté — validé en firmware 2.2.4 ([#31](https://github.com/mazkagaz/meross-local-cloud/issues/31))  |
| MSL610 (lumière)             | Supporté — validé                                                                                      |
| MSS310 (prises)              | En cours d'intégration ([#45](https://github.com/mazkagaz/meross-local-cloud/issues/45))               |
| MSS305 (prises)              | Supporté — validé en firmware 8.3.15 ([#52](https://github.com/mazkagaz/meross-local-cloud/issues/52)) |
| MSS510X (prises)             | Supporté — signalé fonctionnel par un utilisateur (2026-12-04)                                         |
| MSG100 (portes de garage)    | Supporté — signalé fonctionnel par un utilisateur (2026-12-04)                                         |
| Autres familles du catalogue | Supportées par profil ; validation matérielle suivie dans les issues                                   |

<!-- END DEVICE TABLE -->

**Supporté** : profil broker et entités/commandes d'intégration livrés, couverts
par les tests automatisés. **Validé** : confirmé sur matériel réel. **Signalé
fonctionnel** : retour communautaire sur matériel réel, pas encore reproduit
en interne. **En cours d'intégration** : le support est en cours ; suivre
l'issue liée.

Pour les familles sans statut « validé » ou « en cours d'intégration », la
validation matérielle est suivie dans les issues. Ouvrez un
[rapport d'appareil](https://github.com/mazkagaz/meross-local-cloud/issues/new?template=device-report.yml)
avec le modèle et le firmware ; les attentes seront précisées au fil des retours.

La liste des profils livrés se trouve dans
[`device_profiles/`](../meross_local_broker/rootfs/opt/custom_broker/device_profiles).
