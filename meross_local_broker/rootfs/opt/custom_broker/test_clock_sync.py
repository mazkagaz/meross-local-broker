"""Tests for generic device clock tracking and sync policy."""

import unittest

from clock_sync import (
    ClockObserver,
    ClockPolicy,
    parse_header_timestamp,
)

NOW = 1_700_000_000.0
DEVICE = "clock-test-device"


class ClockPolicyTest(unittest.TestCase):
    def test_defaults_are_enabled_with_two_and_five_seconds(self):
        policy = ClockPolicy.from_profile({})

        self.assertTrue(policy.enabled)
        self.assertEqual(policy.warn_after_s, 2)
        self.assertEqual(policy.sync_after_s, 5)
        self.assertEqual(policy.tolerance_samples, 3)

    def test_profile_values_are_used(self):
        policy = ClockPolicy.from_profile({
            "clock": {
                "enabled": False,
                "warn_after_s": 1.5,
                "sync_after_s": 8,
                "tolerance_samples": 5,
            },
        })

        self.assertFalse(policy.enabled)
        self.assertEqual(policy.warn_after_s, 1.5)
        self.assertEqual(policy.sync_after_s, 8)
        self.assertEqual(policy.tolerance_samples, 5)

    def test_invalid_values_fall_back_and_sync_cannot_precede_warning(self):
        policy = ClockPolicy.from_profile({
            "clock": {
                "enabled": "no",
                "warn_after_s": 9,
                "sync_after_s": 3,
                "tolerance_samples": 0,
            },
        })

        self.assertTrue(policy.enabled)
        self.assertEqual(policy.warn_after_s, 9)
        self.assertEqual(policy.sync_after_s, 9)
        self.assertEqual(policy.tolerance_samples, 3)


class TimestampTest(unittest.TestCase):
    def test_seconds_and_milliseconds_are_combined(self):
        self.assertEqual(
            parse_header_timestamp(
                {"timestamp": int(NOW), "timestampMs": 250}),
            NOW + 0.25,
        )

    def test_missing_or_invalid_timestamp_is_ignored(self):
        for header in (None, {}, {"timestamp": 0},
                       {"timestamp": 5},
                       {"timestamp": "1700000000"},
                       {"timestamp": True}):
            with self.subTest(header=header):
                self.assertIsNone(parse_header_timestamp(header))

    def test_invalid_milliseconds_fall_back_to_seconds(self):
        self.assertEqual(
            parse_header_timestamp({"timestamp": int(NOW), "timestampMs": 1000}),
            NOW,
        )


class ClockObserverTest(unittest.TestCase):
    def test_boot_relative_timestamp_does_not_create_an_offset(self):
        observer = ClockObserver()

        self.assertFalse(observer.observe(
            DEVICE, {"timestamp": 5}, NOW, ClockPolicy(), lambda *args: None))
        self.assertIsNone(observer.offset(DEVICE))

    def test_warning_is_emitted_once_for_the_episode(self):
        observer = ClockObserver()

        with self.assertLogs("clock_sync", level="WARNING") as logs:
            for _ in range(3):
                observer.observe(
                    DEVICE, {"timestamp": int(NOW + 3)}, NOW,
                    ClockPolicy(), lambda *args: None)

        self.assertEqual(len(logs.output), 1)
        self.assertIn("Clock drift", logs.output[0])

    def test_invalid_timestamp_does_not_sync(self):
        synced = []
        observer = ClockObserver()

        observer.observe(
            DEVICE, {"timestamp": 5}, NOW, ClockPolicy(),
            lambda uuid, when: synced.append((uuid, when)))

        self.assertEqual(synced, [])

    def test_sync_requires_sustained_drift_and_respects_cooldown(self):
        synced = []
        observer = ClockObserver()
        policy = ClockPolicy(tolerance_samples=3)

        def on_sync(uuid, when):
            synced.append((uuid, when))

        for _ in range(3):
            observer.observe(
                DEVICE, {"timestamp": int(NOW + 10)}, NOW, policy, on_sync)
        self.assertEqual(synced, [(DEVICE, int(NOW))])

        for _ in range(5):
            observer.observe(
                DEVICE, {"timestamp": int(NOW + 10)}, NOW, policy, on_sync)
        self.assertEqual(len(synced), 1)

    def test_drift_below_sync_resets_the_sample_count(self):
        synced = []
        observer = ClockObserver(alpha=1.0)
        policy = ClockPolicy(tolerance_samples=3)

        observer.observe(
            DEVICE, {"timestamp": int(NOW + 10)}, NOW, policy,
            lambda *args: synced.append(args))
        for _ in range(10):
            observer.observe(
                DEVICE, {"timestamp": int(NOW)}, NOW, policy,
                lambda *args: synced.append(args))
        for _ in range(2):
            observer.observe(
                DEVICE, {"timestamp": int(NOW + 10)}, NOW, policy,
                lambda *args: synced.append(args))

        self.assertEqual(synced, [])

    def test_disabled_policy_ignores_even_valid_timestamps(self):
        observer = ClockObserver()
        synced = []

        self.assertFalse(observer.observe(
            DEVICE, {"timestamp": int(NOW + 10)}, NOW,
            ClockPolicy(enabled=False), lambda *args: synced.append(args)))
        self.assertEqual(synced, [])

    def test_forget_removes_the_device_state(self):
        observer = ClockObserver()
        observer.observe(
            DEVICE, {"timestamp": int(NOW + 3)}, NOW,
            ClockPolicy(), lambda *args: None)

        observer.forget(DEVICE)

        self.assertIsNone(observer.offset(DEVICE))


if __name__ == "__main__":
    unittest.main()
