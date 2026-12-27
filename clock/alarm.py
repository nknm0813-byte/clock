import re
from datetime import datetime, timedelta
from typing import Optional, Sequence

_DATE_ONLY_PATTERNS = (
    re.compile(r"^\d{4}[-/.]\d{1,2}[-/.]\d{1,2}$"),
    re.compile(r"^\d{1,2}[-/]\d{1,2}$"),
    re.compile(r"^(?:\d{4}\s*년\s*)?\d{1,2}\s*월\s*\d{1,2}\s*일$"),
)

_FULL_DATE_TIME_RE = re.compile(
    r"^(?P<year>\d{4})[-/.](?P<month>\d{1,2})[-/.](?P<day>\d{1,2})\s+"
    r"(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?$"
)

_MONTH_DAY_TIME_RE = re.compile(
    r"^(?P<month>\d{1,2})[-/](?P<day>\d{1,2})\s+"
    r"(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?$"
)

_KO_DATE_TIME_RE = re.compile(
    r"^(?:(?P<year>\d{4})\s*년\s*)?(?P<month>\d{1,2})\s*월\s*(?P<day>\d{1,2})\s*일\s+"
    r"(?:(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?"
    r"|(?P<ko_hour>\d{1,2})\s*시(?:\s*(?P<ko_minute>\d{1,2})\s*분)?)$"
)

_TIME_ONLY_RE = re.compile(
    r"^(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?$"
)

_KO_TIME_ONLY_RE = re.compile(
    r"^(?P<hour>\d{1,2})\s*시(?:\s*(?P<minute>\d{1,2})\s*분)?$"
)

_MINUTE_ONLY_RE = re.compile(r"^:(?P<minute>\d{2})$")
_KO_MINUTE_ONLY_RE = re.compile(r"^(?P<minute>\d{1,2})\s*분$")

_ALARM_HINT_RE = re.compile(r"[:/년월일시분]|^\d{4}[-.]\d{1,2}[-.]\d{1,2}|^\d{1,2}-\d{1,2}")


def is_alarm_input(args: Sequence[str]) -> bool:
    """Return True if CLI args look like a clock alarm rather than a timer duration."""
    if not args:
        return False
    if args[0].lower() == "alarm":
        return True
    text = " ".join(args).strip()
    return bool(_ALARM_HINT_RE.search(text))


def _validate_clock(hour: int, minute: int, second: int = 0) -> None:
    if not (0 <= hour <= 23):
        raise ValueError(f"Invalid hour: {hour}. Expected 0-23 (e.g. 08:30).")
    if not (0 <= minute <= 59):
        raise ValueError(f"Invalid minute: {minute}. Expected 0-59 (e.g. 08:30 or :45).")
    if not (0 <= second <= 59):
        raise ValueError(f"Invalid second: {second}. Expected 0-59.")


def _build_datetime(year: int, month: int, day: int, hour: int, minute: int, second: int, tzinfo) -> datetime:
    _validate_clock(hour, minute, second)
    try:
        return datetime(year, month, day, hour, minute, second, tzinfo=tzinfo)
    except ValueError as exc:
        raise ValueError(f"Invalid calendar date/time: {year:04d}-{month:02d}-{day:02d} ({exc}).") from exc


def parse_alarm(args: Sequence[str], now: Optional[datetime] = None) -> datetime:
    """Parse an alarm specification into a timezone-aware datetime in local time.

    Supported formats:
      - Full date + time: '2026-12-28 08:00', '12-28 08:00', '12/28 8:30',
                          '12월 28일 08:30', '2026년 12월 28일 8시 30분'
      - Time only (rolls to tomorrow if passed): '08:30', '14:00', '8시 30분'
      - Minute only (rolls to next hour if passed): ':45', '45분'

    Raises ValueError on date-only input, invalid dates/times, or past explicit dates.
    """
    if now is None:
        now = datetime.now().astimezone()
    elif now.tzinfo is None:
        now = now.astimezone()

    text = " ".join(args).strip()
    if not text:
        raise ValueError("Missing alarm time. Examples: 08:30, :45, 2026-12-28 08:00, 12월 28일 08:30")

    tz = now.tzinfo

    # Reject date-only inputs clearly
    for pattern in _DATE_ONLY_PATTERNS:
        if pattern.match(text):
            raise ValueError(
                f"Date-only alarm '{text}' is missing a time. "
                "Please include a time (e.g. '2026-12-28 08:00' or '12월 28일 08:30')."
            )

    # Full YYYY-MM-DD HH:MM[:SS]
    m = _FULL_DATE_TIME_RE.match(text)
    if m:
        target = _build_datetime(
            int(m.group("year")),
            int(m.group("month")),
            int(m.group("day")),
            int(m.group("hour")),
            int(m.group("minute")),
            int(m.group("second") or 0),
            tz,
        )
        if target <= now:
            raise ValueError(
                f"Alarm time '{target.strftime('%Y-%m-%d %H:%M:%S %Z')}' is in the past."
            )
        return target

    # Month-Day HH:MM[:SS] (roll to next year if already passed)
    m = _MONTH_DAY_TIME_RE.match(text)
    if m:
        month, day = int(m.group("month")), int(m.group("day"))
        hour, minute = int(m.group("hour")), int(m.group("minute"))
        second = int(m.group("second") or 0)
        target = _build_datetime(now.year, month, day, hour, minute, second, tz)
        if target <= now:
            target = _build_datetime(now.year + 1, month, day, hour, minute, second, tz)
        return target

    # Korean date + time (12월 28일 08:30, 2026년 12월 28일 8시 30분)
    m = _KO_DATE_TIME_RE.match(text)
    if m:
        year_str = m.group("year")
        month, day = int(m.group("month")), int(m.group("day"))
        if m.group("hour") is not None:
            hour = int(m.group("hour"))
            minute = int(m.group("minute"))
            second = int(m.group("second") or 0)
        else:
            hour = int(m.group("ko_hour"))
            minute = int(m.group("ko_minute") or 0)
            second = 0

        if year_str is not None:
            target = _build_datetime(int(year_str), month, day, hour, minute, second, tz)
            if target <= now:
                raise ValueError(
                    f"Alarm time '{target.strftime('%Y-%m-%d %H:%M:%S %Z')}' is in the past."
                )
            return target

        target = _build_datetime(now.year, month, day, hour, minute, second, tz)
        if target <= now:
            target = _build_datetime(now.year + 1, month, day, hour, minute, second, tz)
        return target

    # Time only HH:MM[:SS] (roll to tomorrow if already passed)
    m = _TIME_ONLY_RE.match(text)
    if m:
        hour = int(m.group("hour"))
        minute = int(m.group("minute"))
        second = int(m.group("second") or 0)
        _validate_clock(hour, minute, second)
        target = now.replace(hour=hour, minute=minute, second=second, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        return target

    # Korean time only HH시 [MM분]
    m = _KO_TIME_ONLY_RE.match(text)
    if m:
        hour = int(m.group("hour"))
        minute = int(m.group("minute") or 0)
        _validate_clock(hour, minute, 0)
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        return target

    # Minute only :MM or MM분 (roll to next hour if already passed)
    m = _MINUTE_ONLY_RE.match(text) or _KO_MINUTE_ONLY_RE.match(text)
    if m:
        minute = int(m.group("minute"))
        _validate_clock(0, minute, 0)
        target = now.replace(minute=minute, second=0, microsecond=0)
        if target <= now:
            target += timedelta(hours=1)
        return target

    raise ValueError(
        f"Invalid alarm format '{text}'. "
        "Examples: 08:30, :45, 45분, 2026-12-28 08:00, 12-28 08:00, 12/28 8:30, 12월 28일 08:30"
    )
