# CI durations — 2026-12-05

Mesures ponctuelles utilisées par **CI-1** avant de paralléliser les tests.
Les durées de tests viennent des rapports JUnit ; les durées de jobs viennent
des runs GitHub Actions.

## Job durations

| Dépôt  | Job   |     Durée | Contexte                                          |
| ------ | ----- | --------: | ------------------------------------------------- |
| Broker | Tests | **442 s** | 427 tests, couverture, puis deux reruns de fuseau |
| Broker | Lint  |      20 s | profil + add-on lint                              |
| Cloud  | Tests |  **62 s** | 649 tests, harness HA 2026.12                     |
| Pairer | Build | **172 s** | tests unitaires + lint + APK debug/release        |

## Test execution time

| Dépôt  | Tests | Somme des tests | Observation                                                     |
| ------ | ----: | --------------: | --------------------------------------------------------------- |
| Broker |   427 |    **217,83 s** | les deux reruns de fuseau ajoutent environ 201 s                |
| Cloud  |   649 |      **8,87 s** | le job est surtout dominé par l’installation et les fixtures HA |
| Pairer |    84 |      **5,33 s** | le job Build est dominé par Gradle, lint et assemblage APK      |

## Broker — 20 tests les plus lents

- `23.22s` — `test_tuning_api.TuningApiTest::test_export_and_import`
- `21.28s` — `test_tuning.TuningStoreTest::test_delete_and_restore_backup`
- `20.11s` — `test_tuning_api.TuningApiTest::test_override_roundtrip_conflict_and_delete`
- `12.07s` — `test_tuning.TuningStoreTest::test_export_and_import`
- `11.84s` — `test_tuning.TuningStoreTest::test_save_override_is_atomic_backed_up_and_audited`
- `11.48s` — `test_tuning.TuningStoreTest::test_validate_diff_tracks_bundled_then_override`
- `9.84s` — `test_tuning_api.TuningApiTest::test_audit_and_backups_endpoints`
- `7.94s` — `test_tuning.TuningStoreTest::test_export_source_names`
- `7.90s` — `test_tuning.TuningStoreTest::test_failed_write_keeps_previous_override`
- `6.03s` — `test_tuning.TuningStoreTest::test_simulate_rejects_bad_requests`
- `5.69s` — `test_tuning_api.TuningApiTest::test_inventory_and_profile_detail`
- `5.35s` — `test_tuning.TuningStoreTest::test_conflict_does_not_write`
- `4.99s` — `test_tuning_api.TuningApiTest::test_zip_import_ignores_entry_paths`
- `4.72s` — `test_tuning.TuningStoreTest::test_command_validates_target_and_values`
- `4.13s` — `test_tuning_api.TuningApiTest::test_validate_endpoint_reports_errors`
- `3.72s` — `test_tuning_api.TuningApiTest::test_command_endpoint_degrades`
- `2.75s` — `test_tuning.TuningStoreTest::test_read_device_uses_profile_namespace_and_rate_limits`
- `2.62s` — `test_tuning_api.TuningApiTest::test_preview_endpoint`
- `1.92s` — `test_tuning_api.TuningApiTest::test_read_endpoint_and_rate_limit`
- `1.89s` — `test_tuning_api.TuningApiTest::test_command_endpoints_confirm_once`

## Cloud — 20 tests les plus lents

- `1.03s` — `tests.functional.test_mqtt_bus_functional::test_mss310_over_the_bus`
- `0.27s` — `tests.functional.test_ca_change::test_ca_change_is_non_blocking_and_creates_a_repair`
- `0.16s` — `tests.test_config_flow::test_host_accepts_pasted_url`
- `0.14s` — `tests.test_setup_tls::test_prepare_tls_reports_a_changed_ca`
- `0.12s` — `tests.test_tls::test_ca_and_hostname_helpers`
- `0.08s` — `tests.test_d5_auth::test_stored_domain_is_aligned_with_the_endpoint`
- `0.08s` — `tests.test_config_flow::test_port_2003_is_reserved`
- `0.08s` — `tests.test_diagnostics::test_diagnostics_reports_the_profile_backend`
- `0.08s` — `tests.test_diagnostics::test_diagnostics_redacts_the_real_stored_credentials`
- `0.08s` — `tests.test_d5_auth::test_broker_outage_retries_setup`
- `0.07s` — `tests.test_config_flow::test_manual_settings_create_entry_when_discovery_fails`
- `0.07s` — `tests.test_d5_auth::test_http_client_uses_the_http_ssl_context`
- `0.07s` — `tests.test_setup_tls::test_prepare_tls_evaluates_sans`
- `0.07s` — `tests.test_runtime_store::test_restore_handles_subdevices_and_bad_payloads`
- `0.07s` — `tests.test_config_flow::test_discovery_prefills_form_and_creates_entry`
- `0.06s` — `tests.test_broker_profiles_adapter::test_unchanged_catalog_does_not_reload`
- `0.06s` — `tests.test_profile_scheduler::test_periodic_namespaces_are_batched`
- `0.06s` — `tests.test_config_flow::test_initial_flow_survives_discovery_exception`
- `0.06s` — `tests.test_broker_reconnect::test_reconnect_refreshes_devices_cache_and_schedulers`
- `0.06s` — `tests.test_broker_reconnect::test_one_failed_refresh_does_not_stop_the_burst`

## Pairer — 20 tests les plus lents

- `2.12s` — `org.localpairer.AllowedWifiNetworksTest::keepsSeveralAccessPointsForTheSameSsid`
- `1.36s` — `org.localpairer.AppLaunchTest::splashActivityInflatesItsLayout`
- `0.85s` — `org.localpairer.AppLaunchTest::mainActivityInflatesItsLayout`
- `0.21s` — `org.localpairer.PairActivityTest::pairActivityStartsAndStops`
- `0.19s` — `org.localpairer.PairActivityTest::blePairActivityStartsAndStops`
- `0.05s` — `org.localpairer.PairingLogTest::copiedLogIsBounded`
- `0.03s` — `org.localpairer.AllowedWifiNetworksTest::bssidScopedEntryDoesNotFailOpenWithoutBssid`
- `0.03s` — `org.localpairer.AndroidPreferencesManagerTest::replacingAnExistingMqttConfigurationDoesNotThrow`
- `0.02s` — `org.localpairer.UiLifecycleTest::callbackIsRejectedAfterDestroy`
- `0.02s` — `org.localpairer.SecureStoreTest::malformedStoredSecretIsIgnored`
- `0.02s` — `org.localpairer.AndroidPreferencesManagerTest::booleanAndEndpointPreferencesRoundTrip`
- `0.01s` — `org.localpairer.PairingLogTest::tokenHandlesNullAndEmptyValues`
- `0.01s` — `org.localpairer.AllowedWifiNetworksTest::duplicateEntryIsIgnored`
- `0.01s` — `org.localpairer.PairingLogTest::payloadSummaryHandlesArraysScalarsAndNulls`
- `0.01s` — `org.localpairer.PairingLogTest::copiedLogKeepsHarmlessContext`
- `0.01s` — `org.localpairer.AndroidPreferencesManagerTest::lastDeviceWifiRoundTrips`
- `0.01s` — `org.localpairer.AllowedWifiNetworksTest::ssidOnlyEntryStillAllowsTheNetwork`
- `0.01s` — `org.localpairer.AllowedWifiNetworksTest::removeOnlyDeletesTheMatchingAccessPoint`
- `0.01s` — `org.localpairer.PairingLogTest::payloadSummaryKeepsDiagnosticFieldsWithoutRawValues`
- `0.01s` — `org.localpairer.PairingLogTest::exceptionDetailsAreSanitizedOutsideTheDevVariant`

## Constats

- Le broker passe de 77 s en local à 442 s en CI ; l’installation et la machine expliquent une partie de l’écart.
- Le job Tests broker exécute **trois fois** la suite complète : une fois avec
  couverture, puis deux fois pour les fuseaux. Les reruns représentent environ
  45 % de la durée des tests.
- Les tests de tuning dominent la suite broker ; ils combinent I/O fichier,
  OpenSSL et validation.
- Le cloud a des tests très rapides ; le coût est dans le démarrage du harness
  HA, l’installation et les fixtures.
- Le pairer a peu de temps de tests ; le coût est dans Gradle, le lint et la
  construction des APK.

Ces mesures orientent **CI-2** (familles broker), **CI-3** (cloud) et **CI-4**
(stateful/E2E) ; elles n’imposent pas encore de découpage.

## Après CI-10 — cache de catalogue dans les tests de tuning

Mesure locale après mise en cache du catalogue par fixture :

- suite complète : **39,80 s** (contre 77,5 s avant) ;
- fichiers tuning : environ **29 s** ;
- test le plus lent : **2,25 s** (`test_delete_and_restore_backup`), contre
  23,22 s avant.

La mesure CI sera confirmée après fusion ; les reruns de fuseau restent
parallèles et les temps du job principal doivent baisser en conséquence.

## Décision CI-3 — pas de sharding cloud

Le job cloud le plus récent mesure environ **116 s** :

- installation des dépendances : **80 s** ;
- suite pytest avec couverture : **17 s** ;
- setup Python : 4 s ;
- post-setup/cache : 7 s.

Découper les 649 tests cloud multiplierait le checkout, le setup Python et
l’installation des dépendances pour gagner seulement quelques secondes de
tests. CI-3 est donc **différé** ; le coût est renvoyé vers CI-5 (caches et
préparation).

## Après CI-4 — séparation vérification/packaging pairer

- Build (tests + JaCoCo + lint) : **88 s** contre 172 s auparavant ;
- Package (APK debug/release, R8) : **104 s**, exécuté en parallèle ;
- Android smoke : **205 s**, désormais le job le plus long du workflow pairer ;
- Quality agrège Build et Package.
