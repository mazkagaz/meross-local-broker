#!/usr/bin/env python3
"""Tests for the coverage report checker."""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_coverage as coverage  # noqa: E402

FIXTURE = (Path(__file__).resolve().parents[1] / "tests" / "fixtures" /
           "schema4" / "coverage-valid.json")


class CoverageTest(unittest.TestCase):
    def report(self):
        return json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_valid_report_passes(self):
        report = self.report()

        self.assertEqual(coverage.validate_schema(report), [])
        self.assertEqual(coverage.check_gates(report), [])

    def test_unknown_production_namespace_fails(self):
        report = self.report()
        report["statuses"][0]["status"] = "unknown"

        errors = coverage.check_gates(report)

        self.assertTrue(any("unknown used by a production profile" in error
                            for error in errors))

    def test_unsupported_requires_reason_and_evidence(self):
        report = self.report()
        entry = copy.deepcopy(report["statuses"][0])
        entry["status"] = "unsupported"
        entry.pop("profiles", None)
        report["statuses"] = [entry]

        errors = coverage.check_gates(report)

        self.assertTrue(any("without reason" in error for error in errors))
        self.assertTrue(any("without evidence" in error for error in errors))

    def test_markdown_is_generated(self):
        markdown = coverage.render_markdown(self.report())

        self.assertIn("Appliance.Control.ToggleX", markdown)
        self.assertIn("## Summary", markdown)


if __name__ == "__main__":
    unittest.main()
