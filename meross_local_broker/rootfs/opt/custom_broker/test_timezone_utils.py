"""Unit tests for timezone_utils (pure functions, no broker needed).

Run with: python3 -m unittest test_timezone_utils
"""
import time
import unittest

from timezone_utils import build_time_rules, build_time_payload, needs_time_sync

# Independent oracle (not computed with the code under test):
# Europe/Rome switches to CEST on 2026-03-29 01:00 UTC and back to CET on 2026-10-25 01:00 UTC.
ROME_2025_DST_END = 1761440400
ROME_2026_DST_START = 1774746000
ROME_2026_DST_END = 1792890000
JAN_1_2026 = 1767225600  # 2026-01-01 00:00 UTC


class BuildTimeRulesTest(unittest.TestCase):
    def test_first_rule_is_the_active_standard_time_rule(self):
        rules = build_time_rules("Europe/Rome", start_ts=JAN_1_2026, years=1)
        self.assertEqual(rules[0], [ROME_2025_DST_END, 3600, 0])

    def test_active_rule_is_never_after_start(self):
        rules = build_time_rules("Europe/Rome", start_ts=JAN_1_2026, years=1)
        self.assertLessEqual(rules[0][0], JAN_1_2026)

    def test_second_rule_is_next_dst_start_with_offset_and_dst_flag(self):
        rules = build_time_rules("Europe/Rome", start_ts=JAN_1_2026, years=1)
        self.assertEqual(rules[1], [ROME_2026_DST_START, 7200, 1])

    def test_horizon_has_one_active_rule_and_two_transitions_per_year(self):
        rules = build_time_rules("Europe/Rome", start_ts=JAN_1_2026, years=3)
        self.assertEqual(len(rules), 7)
        self.assertEqual(rules, sorted(rules))

    def test_start_after_dst_start_uses_the_active_dst_rule(self):
        after_dst_start = ROME_2026_DST_START + 3600
        rules = build_time_rules("Europe/Rome", start_ts=after_dst_start, years=1)
        self.assertEqual(rules[0], [ROME_2026_DST_START, 7200, 1])
        self.assertEqual(rules[1], [ROME_2026_DST_END, 3600, 0])

    def test_timezone_without_dst_has_a_current_rule(self):
        self.assertEqual(
            build_time_rules("UTC", start_ts=JAN_1_2026, years=3),
            [[JAN_1_2026, 0, 0]])

    def test_unknown_timezone_raises_value_error(self):
        with self.assertRaises(ValueError):
            build_time_rules("Mars/Olympus_Mons", start_ts=JAN_1_2026, years=1)


class BuildTimePayloadTest(unittest.TestCase):
    def test_payload_matches_appliance_system_time_format(self):
        payload = build_time_payload("Europe/Rome", now_ts=JAN_1_2026, years=1)
        self.assertEqual(payload["time"]["timestamp"], JAN_1_2026)
        self.assertEqual(payload["time"]["timezone"], "Europe/Rome")
        self.assertEqual(payload["time"]["timeRule"][0], [ROME_2025_DST_END, 3600, 0])


class NeedsTimeSyncTest(unittest.TestCase):
    def setUp(self):
        self.now = int(time.time())
        self.rules = build_time_rules("Europe/Rome", self.now, years=1)

    def test_empty_timezone_needs_sync(self):
        self.assertTrue(needs_time_sync(
            {"timestamp": 1, "timezone": "", "timeRule": []},
            "Europe/Rome", now_ts=self.now))

    def test_missing_time_section_needs_sync(self):
        self.assertTrue(needs_time_sync(None, "Europe/Rome"))

    def test_matching_timezone_with_valid_rules_does_not_need_sync(self):
        self.assertFalse(needs_time_sync(
            {"timezone": "Europe/Rome", "timeRule": self.rules},
            "Europe/Rome", now_ts=self.now))

    def test_future_only_rules_need_sync(self):
        self.assertTrue(needs_time_sync(
            {"timezone": "Europe/Rome", "timeRule": self.rules[1:]},
            "Europe/Rome", now_ts=self.now))

    def test_mss305_future_only_capture_needs_sync(self):
        # Issue #52: the device reported Europe/Paris with rules starting in 2027.
        captured = [[1806195600, 7200, 1], [1824944400, 3600, 0]]
        self.assertTrue(needs_time_sync(
            {"timezone": "Europe/Paris", "timeRule": captured},
            "Europe/Paris", now_ts=1796369715))

    def test_mss305_corrected_capture_does_not_need_sync(self):
        now = 1796369715
        self.assertFalse(needs_time_sync(
            {"timezone": "Europe/Paris",
             "timeRule": build_time_rules("Europe/Paris", now, years=1)},
            "Europe/Paris", now_ts=now))

    def test_empty_rules_need_sync(self):
        self.assertTrue(needs_time_sync(
            {"timezone": "Europe/Rome", "timeRule": []},
            "Europe/Rome", now_ts=self.now))

    def test_rules_without_a_future_transition_need_sync(self):
        self.assertTrue(needs_time_sync(
            {"timezone": "Europe/Rome", "timeRule": [self.rules[0]]},
            "Europe/Rome", now_ts=self.now))

    def test_wrong_active_rule_needs_sync(self):
        wrong = [self.rules[0][:1] + [7200, 1], *self.rules[1:]]
        self.assertTrue(needs_time_sync(
            {"timezone": "Europe/Rome", "timeRule": wrong},
            "Europe/Rome", now_ts=self.now))

    def test_wrong_next_transition_needs_sync(self):
        wrong = [self.rules[0], [self.rules[1][0] + 86400, *self.rules[1][1:]]]
        self.assertTrue(needs_time_sync(
            {"timezone": "Europe/Rome", "timeRule": wrong},
            "Europe/Rome", now_ts=self.now))

    def test_unsorted_rules_need_sync(self):
        self.assertTrue(needs_time_sync(
            {"timezone": "Europe/Rome", "timeRule": list(reversed(self.rules))},
            "Europe/Rome", now_ts=self.now))

    def test_malformed_rules_need_sync(self):
        for rules in ([[]], [[1, 2]], [["1", 2, 3]], "not-a-list"):
            with self.subTest(rules=rules):
                self.assertTrue(needs_time_sync(
                    {"timezone": "Europe/Rome", "timeRule": rules},
                    "Europe/Rome", now_ts=self.now))

    def test_different_timezone_needs_sync(self):
        self.assertTrue(needs_time_sync(
            {"timezone": "Europe/Zurich", "timeRule": self.rules},
            "Europe/Rome", now_ts=self.now))

    def test_no_configured_timezone_never_syncs(self):
        self.assertFalse(needs_time_sync(
            {"timezone": "", "timeRule": []}, None))
        self.assertFalse(needs_time_sync(
            {"timezone": "", "timeRule": []}, ""))

    def test_static_timezone_with_current_rule_does_not_need_sync(self):
        self.assertFalse(needs_time_sync(
            {"timezone": "UTC", "timeRule": [[self.now - 86400, 0, 0]]},
            "UTC", now_ts=self.now))

    def test_static_timezone_with_future_only_rule_needs_sync(self):
        self.assertTrue(needs_time_sync(
            {"timezone": "UTC", "timeRule": [[self.now + 86400, 0, 0]]},
            "UTC", now_ts=self.now))


if __name__ == "__main__":
    unittest.main()
