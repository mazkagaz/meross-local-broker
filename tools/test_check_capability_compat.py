#!/usr/bin/env python3
"""Tests for capability contract compatibility checks."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_capability_compat as compat  # noqa: E402


def capability(version="1.0.0", fields=None, commands=None):
    return {
        "name": "meross.cap.onoff.togglex",
        "version": version,
        "kind": "capability",
        "provides": {
            "fields": fields if fields is not None else {
                "onoff": {"type": "integer", "values": [0, 1]},
            },
            "commands": commands if commands is not None else {
                "turn_on": {"namespace": "Appliance.Control.ToggleX"},
            },
        },
    }


class CapabilityCompatTest(unittest.TestCase):
    def test_additive_minor_is_compatible(self):
        base = capability()
        head = capability("1.1.0", fields={
            "onoff": {"type": "integer", "values": [0, 1]},
            "brightness": {"type": "integer"},
        })

        self.assertEqual(compat.diff_contract(base, head), [])

    def test_removal_requires_major(self):
        base = capability()
        head = capability("1.1.0", fields={})

        errors = compat.diff_contract(base, head)

        self.assertTrue(any("breaking change" in error for error in errors))

    def test_removal_with_major_is_compatible(self):
        base = capability()
        head = capability("2.0.0", fields={})

        self.assertEqual(compat.diff_contract(base, head), [])

    def test_type_change_requires_major(self):
        base = capability()
        head = capability("1.1.0", fields={
            "onoff": {"type": "boolean"},
        })

        errors = compat.diff_contract(base, head)

        self.assertTrue(any("fields.onoff changed" in error for error in errors))

    def test_parent_range_must_match_major(self):
        parent = {
            "composes": [{
                "group": "onoff",
                "candidates": [{
                    "name": "meross.cap.onoff.togglex",
                    "range": "^2",
                }],
            }],
        }

        errors = compat.check_parent(parent, capability())

        self.assertTrue(any("does not match major 1" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
