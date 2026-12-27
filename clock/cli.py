import sys
from datetime import datetime
from . import __version__
from .alarm import is_alarm_input, parse_alarm
from .core import Timer, format_time, parse_time, show_help
from .sound import set_custom_sound


def main():
    args = sys.argv[1:]

    if not args:
        print("error: missing duration or alarm time.", file=sys.stderr)
        show_help(stream=sys.stderr)
        sys.exit(1)

    if args[0] in ("-h", "--help", "help"):
        show_help()
        return

    if args[0] in ("-v", "--version"):
        print(f"clock {__version__}")
        return

    if args[0].startswith("-sound="):
        sound_path = args[0].split("=", 1)[1].strip("\"'")
        ok = set_custom_sound(sound_path)
        if not ok:
            sys.exit(1)
        return

    if is_alarm_input(args):
        alarm_args = args[1:] if args[0].lower() == "alarm" else args
        now = datetime.now().astimezone()
        try:
            target = parse_alarm(alarm_args, now=now)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            show_help(stream=sys.stderr)
            sys.exit(1)

        wait_seconds = (target - now).total_seconds()
        tz_label = target.strftime("%Z") or "local"
        print(
            f"clock: alarm set for {target.strftime('%Y-%m-%d %H:%M:%S')} {tz_label} "
            f"(in {format_time(wait_seconds)})."
        )
        timer = Timer(wait_seconds)
        timer.start()
        return

    seconds = parse_time(args)
    if seconds is None:
        print(f"error: invalid duration or alarm '{' '.join(args)}'.", file=sys.stderr)
        show_help(stream=sys.stderr)
        sys.exit(1)

    timer = Timer(seconds)
    timer.start()


if __name__ == "__main__":
    main()
