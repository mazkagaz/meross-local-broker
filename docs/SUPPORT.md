# Supported devices

**Last verified:** 2026-12-02

The project supports the families with a shipped broker profile. The MRS100 is
the reference device, not the only supported one.

| Family                   | Status                                                                                                     |
| ------------------------ | ---------------------------------------------------------------------------------------------------------- |
| MRS100 (roller shutters) | Supported — reference, validated                                                                           |
| MSS110 (plugs)           | Supported — validated on firmware 2.2.4 ([#31](https://github.com/mazkagaz/meross-local-cloud/issues/31))  |
| MSL610 (light)           | Supported — validated                                                                                      |
| MSS310 (plugs)           | Integration in progress ([#45](https://github.com/mazkagaz/meross-local-cloud/issues/45))                  |
| MSS305 (plugs)           | Supported — validated on firmware 8.3.15 ([#52](https://github.com/mazkagaz/meross-local-cloud/issues/52)) |
| Other catalog families   | Supported by profile; hardware validation tracked in the issues                                            |

**Supported**: broker profile and integration entities/commands are shipped and
covered by automated tests. **Validated**: confirmed on real hardware.
**Integration in progress**: support is being worked on; follow the linked
issue.

For families without a "validated" or "integration in progress" status,
hardware validation is tracked in the issues. Open one with the model and
firmware; expectations will be refined as reports come in.

The list of shipped profiles is in
[`device_profiles/`](../meross_local_broker/rootfs/opt/custom_broker/device_profiles).
