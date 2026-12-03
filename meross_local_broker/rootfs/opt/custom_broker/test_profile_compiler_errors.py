"""Error-path coverage for the vendored profile compiler."""

import unittest

import profile_engine
from profile_engine import ProfileMeta, compile_profile


def compile_data(**overrides):
    data = {
        "schema_version": 3,
        "profile": {"id": "test.errors", "version": "1"},
        "match": {"type": ["mss310"]},
        "payloads": {},
        "entities": [],
    }
    data.update(overrides)
    return compile_profile(ProfileMeta(
        id="test.errors", version="1", source="test", digest=None,
        requires_engine=None, data=data))


def payload(**raw):
    item = {"methods": ["GET", "GETACK"]}
    item.update(raw)
    return {"Appliance.Test": item}


def entity(**raw):
    item = {"key": "value", "platform": "sensor"}
    item.update(raw)
    return item


class NamespaceErrorTest(unittest.TestCase):
    def test_invalid_payloads_methods_content_and_fields(self):
        compiled = compile_data(payloads=[])
        self.assertTrue(any("payloads must be an object"
                            for error in compiled.errors))

        compiled = compile_data(payloads={
            "bad": "not-an-object",
            "missing-methods": {"content": "state"},
            "unknown-method": {"methods": ["NOPE"]},
            "unknown-content": {"methods": ["GET"], "content": "nope"},
            "bad-fields": {"methods": ["GET"], "fields": "bad"},
            "bad-digest": {"methods": ["GET"], "digest": 1},
            "invalid-digest": {"methods": ["GET"], "digest": "a[-1]"},
        })
        for fragment in ("malformed declaration", "methods must",
                         "unknown content", "fields must be an object",
                         "digest must be a path", "invalid digest"):
            self.assertTrue(any(fragment in error
                                for error in compiled.errors), fragment)

    def test_invalid_polling_values(self):
        compiled = compile_data(payloads={
            "Appliance.Test": {
                "methods": ["GET"],
                "polling": "bad",
            },
            "Appliance.Bad": {
                "methods": ["GET"],
                "polling": {
                    "strategy": "future",
                    "period_s": -1,
                    "push": "yes",
                    "response_size": -2,
                },
            },
        })
        for fragment in ("polling must be an object", "unknown polling strategy",
                         "invalid polling period_s", "polling push must be",
                         "invalid polling response_size"):
            self.assertTrue(any(fragment in error + "\n" +
                                "\n".join(compiled.warnings)
                                for error in compiled.errors), fragment)

    def test_invalid_root_quirks(self):
        compiled = compile_data(quirks="bad")
        self.assertTrue(any("quirks must be a list" in e
                            for e in compiled.errors))
        compiled = compile_data(quirks=[
            {"name": "unknown"},
            {"name": "config_persist"}, {"name": "config_persist"},
        ])
        self.assertTrue(any("unknown root quirk" in e
                            for e in compiled.errors))
        self.assertTrue(any("duplicate root quirk" in e
                            for e in compiled.errors))


class EntityErrorTest(unittest.TestCase):
    def test_invalid_entities_keys_and_platforms(self):
        compiled = compile_data(entities="bad")
        self.assertTrue(any("entities must be a list" in e
                            for e in compiled.errors))

        compiled = compile_data(entities=[
            "bad",
            entity(key="bad key"),
            entity(), entity(),
            entity(key="unknown-platform", platform="future"),
        ])
        for fragment in ("malformed entity", "invalid entity key",
                         "duplicate entity key", "unknown platform"):
            self.assertTrue(any(fragment in e + "\n" +
                                "\n".join(compiled.warnings)
                                for e in compiled.errors), fragment)

    def test_invalid_entity_channels_devices_and_options(self):
        compiled = compile_data(entities=[
            entity(channel=-1, device="bad", name=1, unit=2,
                   legacy_classifiers="bad", capabilities=[]),
            entity(key="mode", platform="sensor", mode="slider"),
            entity(key="bad-mode", platform="number", mode="bad"),
            entity(key="climate", platform="climate"),
        ])
        for fragment in ("channel must be", "invalid device",
                         "invalid mode", "requires capabilities"):
            self.assertTrue(any(fragment in e
                                for e in compiled.errors), fragment)

    def test_invalid_state_paths_and_select(self):
        compiled = compile_data(
            payloads={"Appliance.Test": {"methods": ["GET"]}},
            entities=[
                entity(state="bad"),
                entity(key="unknown", state={"namespace": "Missing",
                                             "fields": {"value": "x"}}),
                entity(key="fields", state={"namespace": "Appliance.Test",
                                            "fields": {}}),
                entity(key="bad-field", state={
                    "namespace": "Appliance.Test",
                    "fields": {"value": {"path": "x", "scale": "bad",
                                         "offset": "bad",
                                         "on_values": []}}}),
                entity(key="bad-channel", state={
                    "namespace": "Appliance.Test", "channel": -1,
                    "fields": {"value": "x"}}),
                entity(key="bad-digest", state={
                    "namespace": "Appliance.Test", "digest": 1,
                    "fields": {"value": "x"}}),
                entity(key="bad-scale", state={
                    "namespace": "Appliance.Test", "scale": "bad",
                    "fields": {"value": "x"}}),
                entity(key="bad-select", state={
                    "namespace": "Appliance.Test", "select": "bad",
                    "fields": {"value": "x"}}),
                entity(key="bad-select-key", channel=0, state={
                    "namespace": "Appliance.Test",
                    "select": {"path": "items", "key": "Bad"},
                    "fields": {"value": "x"}}),
            ])
        for fragment in ("state must be an object", "unknown state namespace",
                         "state.fields must be", "invalid scale",
                         "invalid offset", "invalid on_values",
                         "state channel must be", "state.digest must be",
                         "state.scale must be", "state.select must be",
                         "state.select.key must be"):
            self.assertTrue(any(fragment in e for e in compiled.errors),
                            fragment)

    def test_invalid_commands_and_entity_quirks(self):
        compiled = compile_data(
            payloads={"Appliance.Test": {"methods": ["GET"]}},
            entities=[entity(commands="bad")])
        self.assertTrue(any("commands must be an object" in e
                            for e in compiled.errors))

        compiled = compile_data(
            payloads={"Appliance.Test": {"methods": ["GET"]}},
            entities=[entity(commands={
                "bad": "not-a-command",
                "unknown": {"namespace": "Missing", "payload": {}},
                "payload": {"namespace": "Appliance.Test", "payload": []},
                "channel": {"namespace": "Appliance.Test",
                            "payload": {"value": "$channel"}},
                "id": {"namespace": "Appliance.Test",
                       "payload": {"value": "$id"}},
                "brightness": {"namespace": "Appliance.Test",
                               "payload": {"value": "$brightness"}},
                "value": {"namespace": "Appliance.Test",
                          "payload": {"value": 1}, "value_scale": "bad"},
            }, quirks="bad")])
        for fragment in ("malformed command",
                         "unknown namespace", "payload must be an object",
                         "$channel used without", "$id is only valid",
                         "$brightness is only valid", "value_scale must be",
                         "quirks must be a list"):
            self.assertTrue(any(fragment in e for e in compiled.errors),
                            fragment)


class EnergyAndSubdeviceErrorTest(unittest.TestCase):
    def test_invalid_energy_blocks(self):
        compiled = compile_data(energy=[])
        self.assertTrue(any("energy: must be an object" in e
                            for e in compiled.errors))

        compiled = compile_data(energy={"source": "missing"})
        self.assertTrue(any("source must name" in e
                            for e in compiled.errors))

        compiled = compile_data(
            entities=[entity()],
            energy={"source": "value", "total": [], "today": {},
                    "hour": {}})
        self.assertTrue(any("must be an object" in e
                            for e in compiled.errors))

    def test_invalid_subdevice_structures(self):
        compiled = compile_data(subdevices="bad")
        self.assertTrue(any("subdevices must be a list" in e
                            for e in compiled.errors))
        compiled = compile_data(subdevices=[
            "bad",
            {"match": {}},
            {"match": {"type": ["ms100"]}, "name": 1},
        ])
        for fragment in ("malformed template", "match.type must be",
                         "name must be a string"):
            self.assertTrue(any(fragment in e for e in compiled.errors),
                            fragment)


if __name__ == "__main__":
    unittest.main()
