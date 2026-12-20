# Supported devices

**Last verified:** 2026-12-19

The project supports the families with a shipped broker profile. The MRS100 is
the reference device, not the only supported one.

> **Schema 4 migration:** the broker serves profile engine `3.4.0`. Schema 4
> profiles use `v4` (full fallback) and `v4s` (slim, engine `>=3.3`); the generic
> `meross.mss.v4s` profile requires engine `>=3.4.0`. Schema 3 remains supported
> through the integration `4.1.7` line. The hardware matrix below is unchanged by
> this migration.

<!-- BEGIN DEVICE TABLE -->

| Family                   | Category               | Profile + tests | Real hardware                 | Notes                                                             |
| ------------------------ | ---------------------- | --------------- | ----------------------------- | ----------------------------------------------------------------- |
| MRS100 (roller shutters) | Roller shutters        | Yes             | Reference — validated         | —                                                                 |
| MSS110 (plugs)           | Plugs                  | Yes             | Validated (firmware 2.2.4)    | [#31](https://github.com/mazkagaz/meross-local-cloud/issues/31)   |
| MSL610 (light)           | Lighting               | Yes             | Validated                     | —                                                                 |
| MSS310 (plugs)           | Plugs                  | Yes             | In progress                   | [#199](https://github.com/mazkagaz/meross-local-cloud/issues/199) |
| MSXH0 (diffuser)         | Diffusers              | Yes             | Validated (firmware 3.1.5)    | —                                                                 |
| MSS305 (plugs)           | Plugs                  | Yes             | Validated (firmware 8.3.15)   | [#52](https://github.com/mazkagaz/meross-local-cloud/issues/52)   |
| MSS425f (power strip)    | Power strips           | Yes             | Validated (firmware 4.2.3)    | [#187](https://github.com/mazkagaz/meross-local-cloud/issues/187) |
| MSS510X (plugs)          | Plugs                  | Yes             | Reported working (2026-12-04) | —                                                                 |
| MSG100 (garage doors)    | Garage doors           | Yes             | Reported working (2026-12-04) | —                                                                 |
| Other catalog families   | Other catalog families | Yes             | Not validated                 | —                                                                 |

<!-- END DEVICE TABLE -->

**Profile + tests**: the broker ships a profile and the integration entities
and commands are covered by automated tests. **Real hardware**: `Validated`
means confirmed on real hardware; `Reported working` is community feedback not
yet reproduced internally; `In progress` means support is being worked on;
`Not validated` means the profile is shipped but hardware is not confirmed.

## Shipped profile catalog

The broker ships profiles for the families below. A profile covers entities and
commands, not a hardware validation claim; the matrix above and the linked
issues track real-device status.

Schema 4 slim (`v4s`) profiles are shipped for the families with a validated
slim contract: garage, MSH300, MRS100, MSL610, MSS110, MSS305, MSS310, MTS200
and MTS300. The other catalog families remain on schema 3 or the full `v4`
fallback. The generic family profile `meross.mss.v4s` is shipped for MSS
types without an exact profile; the other generic family profiles (MSL, MRS,
EM, diffusers) are not shipped yet and are tracked in
[#290](https://github.com/mazkagaz/meross-local-broker/issues/290). The
schema 3 family-prefix profiles (`meross.mss`, `meross.mss.optional`) remain
shipped as fallback. That review is tracked as `PROF-1`..`PROF-4` in the
roadmap.

<!-- BEGIN PROFILE TABLE -->

| Profile             | Model types                              |
| ------------------- | ---------------------------------------- |
| meross.em           | em, em06                                 |
| meross.garage       | msg, rsg                                 |
| meross.garage.v4    | msg, rsg                                 |
| meross.garage.v4s   | msg, rsg                                 |
| meross.hp110        | hp110                                    |
| meross.map100       | map                                      |
| meross.mfc          | mfc                                      |
| meross.mod          | mod                                      |
| meross.mrs          | mrs                                      |
| meross.mrs100       | mrs100                                   |
| meross.mrs100.v4    | mrs100                                   |
| meross.mrs100.v4s   | mrs100                                   |
| meross.ms600        | ms600                                    |
| meross.msh300       | msh                                      |
| meross.msh300.v4    | msh                                      |
| meross.msh300.v4s   | msh                                      |
| meross.msl          | msl, msl100, msl320, msl320cp            |
| meross.msl120       | msl120                                   |
| meross.msl610       | msl610                                   |
| meross.msl610.v4    | msl610                                   |
| meross.msl610.v4s   | msl610                                   |
| meross.mss          | mss, mss2, mss3, mop, p11, r10, r11, r21 |
| meross.mss110.v4    | mss110                                   |
| meross.mss110.v4s   | mss110                                   |
| meross.mss305       | mss305                                   |
| meross.mss305.v4    | mss305                                   |
| meross.mss305.v4s   | mss305                                   |
| meross.mss310       | mss310                                   |
| meross.mss310.v4    | mss310                                   |
| meross.mss310.v4s   | mss310                                   |
| meross.mss425       | mss425, msp844                           |
| meross.mss425f      | mss425f                                  |
| meross.mss5         | mss5                                     |
| meross.mss.optional | mss, mss2, mss3, mop, p11, r10, r11, r21 |
| meross.mss.v4s      | mss, mss2, mss3                          |
| meross.msxh0        | msxh0                                    |
| meross.mts200       | mts2                                     |
| meross.mts200.v4    | mts2                                     |
| meross.mts200.v4s   | mts2                                     |
| meross.mts300       | mts3, mts9                               |
| meross.mts300.v4    | mts3, mts9                               |
| meross.mts300.v4s   | mts3, mts9                               |

<!-- END PROFILE TABLE -->

For families without a hardware status, open a
[device report](https://github.com/mazkagaz/meross-local-cloud/issues/new?template=device-report.yml)
with the model and firmware; expectations will be refined as reports come in.
The profile files are in
[`device_profiles/`](../meross_local_broker/rootfs/opt/custom_broker/device_profiles).
