import re
import shutil
import subprocess
import sys
import threading
import time
import readchar
from .sound import get_current_sound

_TOKEN_RE = re.compile(r"(\d+(?:\.\d+)?)([dhmsDHMS])")
_UNIT_SECONDS = {
    "s": 1,
    "m": 60,
    "h": 3600,
    "d": 86400,
}


def parse_time(args):
    """Parse duration arguments like ['1m30s'], ['2m', '5s'], ['90s'], ['0.5s']."""
    if not args:
        return None

    combined = "".join(args).strip()
    if not combined:
        return None

    total_seconds = 0.0
    pos = 0
    for match in _TOKEN_RE.finditer(combined):
        if match.start() != pos:
            return None
        val = float(match.group(1))
        unit = match.group(2).lower()
        total_seconds += val * _UNIT_SECONDS[unit]
        pos = match.end()

    if pos != len(combined) or total_seconds <= 0:
        return None

    return total_seconds


def format_time(seconds):
    if 0 < seconds < 1:
        return f"{seconds:.1f}s"

    sec = int(seconds)
    d = sec // 86400
    h = (sec % 86400) // 3600
    m = (sec % 3600) // 60
    s = sec % 60

    parts = []
    if d > 0:
        parts.append(f"{d}d")
    if h > 0:
        parts.append(f"{h}h")
    if m > 0:
        parts.append(f"{m}m")
    if s > 0 or not parts:
        parts.append(f"{s}s")
    return " ".join(parts)


def format_elapsed(seconds):
    sec = int(seconds)
    d = sec // 86400
    h = (sec % 86400) // 3600
    m = (sec % 3600) // 60
    s = sec % 60

    parts = []
    if d > 0:
        parts.append(f"{d}d")
    if h > 0:
        parts.append(f"{h}h")
    if m > 0:
        parts.append(f"{m}m")
    parts.append(f"{s}s")
    return " ".join(parts) + " ago"


def show_help(stream=None):
    out = stream if stream is not None else sys.stdout
    print("Usage:", file=out)
    print("  clock <duration>                   Timer (e.g. 90s, 1m30s, 2m 5s, 0.5s)", file=out)
    print("  clock <alarm-time>                 Alarm (e.g. 08:30, :45, 45분, 2026-12-28 08:00, 12월 28일 08:30)", file=out)
    print("  clock alarm <alarm-time>           Explicit alarm command", file=out)
    print("  clock -sound=\"/path/to/sound.wav\"  Set custom alarm sound", file=out)
    print("  clock -sound=\"default\"             Restore default alarm sound", file=out)
    print("  clock -h | --help                  Show this help message", file=out)
    print("  clock -v | --version               Show version", file=out)
    print("Timer units: d = days, h = hours, m = minutes, s = seconds", file=out)
    print("Keys (interactive terminal): Space = pause/resume, q / Ctrl+C = stop", file=out)


def _stop_process(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=1.0)


def play_alarm_loop(stop_event):
    sound_path = get_current_sound()
    try:
        if sys.platform == "win32":
            import winsound

            winsound.PlaySound(
                sound_path,
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP,
            )
            while not stop_event.is_set():
                time.sleep(0.05)
            winsound.PlaySound(None, winsound.SND_PURGE)
            return

        if sys.platform == "darwin" and shutil.which("afplay"):
            cmd = ["afplay", sound_path]
        elif shutil.which("aplay") and sound_path.lower().endswith(".wav"):
            cmd = ["aplay", "-q", sound_path]
        elif shutil.which("paplay"):
            cmd = ["paplay", sound_path]
        elif shutil.which("ffplay"):
            cmd = ["ffplay", "-nodisp", "-autoexit", "-loop", "0", sound_path]
        else:
            cmd = None

        if cmd is None:
            while not stop_event.is_set():
                time.sleep(0.05)
            return

        while not stop_event.is_set():
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            while proc.poll() is None:
                if stop_event.is_set():
                    _stop_process(proc)
                    return
                time.sleep(0.05)
    except Exception:
        while not stop_event.is_set():
            time.sleep(0.05)


class Timer:
    def __init__(self, seconds):
        self.seconds = float(seconds)
        self.remaining = float(seconds)
        self.is_paused = False
        self.is_running = True
        self._stopped_printed = False

    def _update_status(self, text):
        sys.stdout.write(f"\r\033[K{text}")
        sys.stdout.flush()

    def start(self):
        print("clock: timer started.")

        if sys.stdin.isatty():
            key_thread = threading.Thread(target=self._listen_keys, daemon=True)
            key_thread.start()

        try:
            while self.remaining > 0 and self.is_running:
                if not self.is_paused:
                    self._update_status(format_time(self.remaining))
                    step = min(1.0, self.remaining)
                    time.sleep(step)
                    self.remaining = max(0.0, self.remaining - step)
                else:
                    time.sleep(0.1)

            if self.is_running and self.remaining <= 0:
                self._trigger_alarm()

        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def _listen_keys(self):
        while self.is_running:
            try:
                key = readchar.readkey()
                if key == " ":
                    self.is_paused = not self.is_paused
                    if self.is_paused:
                        self._update_status("clock: timer stopped.")
                    else:
                        self._update_status("clock: timer started.")
                elif key.lower() == "q" or key == readchar.key.CTRL_C:
                    self.is_running = False
                    break
            except Exception:
                # Non-interactive or closed stdin should not abort a running timer
                break

    def _trigger_alarm(self):
        stop_alarm = threading.Event()
        alarm_thread = threading.Thread(
            target=play_alarm_loop,
            args=(stop_alarm,),
            daemon=True,
        )
        alarm_thread.start()

        over_time = 0
        try:
            while self.is_running:
                self._update_status(format_elapsed(over_time))
                time.sleep(1.0)
                over_time += 1
        finally:
            stop_alarm.set()
            alarm_thread.join(timeout=1.5)

    def stop(self):
        self.is_running = False
        if not self._stopped_printed:
            self._stopped_printed = True
            sys.stdout.write("\r\033[Kclock: timer stopped.\n")
            sys.stdout.flush()
