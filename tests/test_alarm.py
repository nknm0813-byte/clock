import unittest
from datetime import datetime, timedelta, timezone
from clock.alarm import is_alarm_input, parse_alarm


class TestAlarmParsing(unittest.TestCase):
    def setUp(self):
        self.kst = timezone(timedelta(hours=9), name="KST")
        self.now_kst = datetime(2026, 12, 27, 12, 30, 0, tzinfo=self.kst)

    def test_full_date_and_time_formats(self):
        self.assertEqual(
            parse_alarm(["2026-12-28", "08:00"], now=self.now_kst),
            datetime(2026, 12, 28, 8, 0, 0, tzinfo=self.kst),
        )
        self.assertEqual(
            parse_alarm(["12-28", "08:00"], now=self.now_kst),
            datetime(2026, 12, 28, 8, 0, 0, tzinfo=self.kst),
        )
        self.assertEqual(
            parse_alarm(["12/28", "8:30"], now=self.now_kst),
            datetime(2026, 12, 28, 8, 30, 0, tzinfo=self.kst),
        )
        self.assertEqual(
            parse_alarm(["12월", "28일", "08:30"], now=self.now_kst),
            datetime(2026, 12, 28, 8, 30, 0, tzinfo=self.kst),
        )

    def test_month_day_rolls_to_next_year_when_passed(self):
        target = parse_alarm(["12-27", "08:00"], now=self.now_kst)
        self.assertEqual(target, datetime(2027, 12, 27, 8, 0, 0, tzinfo=self.kst))

    def test_time_only_today_or_tomorrow_rollover(self):
        # Future today
        self.assertEqual(
            parse_alarm(["14:00"], now=self.now_kst),
            datetime(2026, 12, 27, 14, 0, 0, tzinfo=self.kst),
        )
        # Already passed today -> tomorrow
        self.assertEqual(
            parse_alarm(["08:30"], now=self.now_kst),
            datetime(2026, 12, 28, 8, 30, 0, tzinfo=self.kst),
        )

    def test_minute_only_this_hour_or_next_hour_rollover(self):
        # Future this hour
        self.assertEqual(
            parse_alarm([":45"], now=self.now_kst),
            datetime(2026, 12, 27, 12, 45, 0, tzinfo=self.kst),
        )
        self.assertEqual(
            parse_alarm(["45분"], now=self.now_kst),
            datetime(2026, 12, 27, 12, 45, 0, tzinfo=self.kst),
        )
        # Already passed this hour -> next hour
        self.assertEqual(
            parse_alarm([":15"], now=self.now_kst),
            datetime(2026, 12, 27, 13, 15, 0, tzinfo=self.kst),
        )
        self.assertEqual(
            parse_alarm(["30분"], now=self.now_kst),
            datetime(2026, 12, 27, 13, 30, 0, tzinfo=self.kst),
        )

    def test_timezone_awareness_preserved(self):
        utc_now = datetime(2026, 12, 27, 12, 30, 0, tzinfo=timezone.utc)
        target_utc = parse_alarm(["14:00"], now=utc_now)
        self.assertEqual(target_utc.tzinfo, timezone.utc)

        target_kst = parse_alarm(["14:00"], now=self.now_kst)
        self.assertEqual(target_kst.tzinfo, self.kst)

        # Default now uses local system timezone
        default_target = parse_alarm([":59"])
        self.assertIsNotNone(default_target.tzinfo)

    def test_date_only_raises_clear_error(self):
        for bad in (["2026-12-28"], ["12-28"], ["12월", "28일"]):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "missing a time"):
                    parse_alarm(bad, now=self.now_kst)

    def test_invalid_dates_and_times_raise_error(self):
        cases = (
            ["2월", "30일", "09:00"],
            ["2026-02-30", "09:00"],
            ["25:00"],
            ["12:99"],
            [":60"],
            ["60분"],
            ["garbage"],
            ["2020-01-01", "08:00"],
        )
        for bad in cases:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_alarm(bad, now=self.now_kst)

    def test_is_alarm_input_does_not_steal_timer_durations(self):
        self.assertFalse(is_alarm_input(["90s"]))
        self.assertFalse(is_alarm_input(["1m30s"]))
        self.assertFalse(is_alarm_input(["2m", "5s"]))
        self.assertFalse(is_alarm_input(["0.5s"]))
        self.assertTrue(is_alarm_input(["08:30"]))
        self.assertTrue(is_alarm_input([":45"]))
        self.assertTrue(is_alarm_input(["45분"]))
        self.assertTrue(is_alarm_input(["12월", "28일", "08:30"]))
        self.assertTrue(is_alarm_input(["alarm", "08:30"]))


if __name__ == "__main__":
    unittest.main()
