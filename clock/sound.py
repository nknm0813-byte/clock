import math
import os
import shutil
import struct
import sys
import wave
from pathlib import Path
from typing import Optional

PACKAGE_DIR = Path(__file__).resolve().parent
PACKAGED_DEFAULT_WAV = PACKAGE_DIR / "default_alarm.wav"


def get_config_dir() -> Path:
    """Return the per-user config directory for clock."""
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "clock"
    else:
        xdg = os.environ.get("XDG_CONFIG_HOME")
        if xdg:
            return Path(xdg) / "clock"
    return Path.home() / ".config" / "clock"


def get_config_file() -> Path:
    return get_config_dir() / "sound_config.txt"


def get_default_wav_path() -> Path:
    return get_config_dir() / "default_alarm.wav"


def generate_default_sound(target_path: Optional[Path] = None) -> Path:
    """Synthesize a gentle E4/C4 two-tone alarm WAV using only the stdlib."""
    wav_path = Path(target_path) if target_path is not None else get_default_wav_path()
    if wav_path.exists():
        return wav_path

    wav_path.parent.mkdir(parents=True, exist_ok=True)

    sample_rate = 44100
    freq_e = 329.63  # E4
    freq_c = 261.63  # C4
    duration = 0.1

    frames = bytearray()
    for _ in range(5):
        for freq in (freq_e, freq_c):
            num_samples = int(sample_rate * duration)
            for i in range(num_samples):
                t = i / sample_rate
                envelope = math.sin(math.pi * (i / num_samples))
                val = int(32767 * 0.4 * envelope * math.sin(2 * math.pi * freq * t))
                frames.extend(struct.pack("<h", val))

    # 1 second of silence between repeats
    frames.extend(b"\x00\x00" * sample_rate)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(frames)

    return wav_path


def get_current_sound() -> str:
    """Return the path to the active alarm audio file."""
    config_file = get_config_file()
    if config_file.exists():
        custom_path = config_file.read_text(encoding="utf-8").strip()
        if custom_path and Path(custom_path).exists():
            return custom_path

    if PACKAGED_DEFAULT_WAV.exists():
        return str(PACKAGED_DEFAULT_WAV)

    return str(generate_default_sound())


def set_custom_sound(filepath: str) -> bool:
    """Persist a custom alarm sound path in the user config directory."""
    config_dir = get_config_dir()
    config_file = get_config_file()

    if filepath.strip().lower() in ("general sound", "default"):
        if config_file.exists():
            config_file.unlink()
        print("Sound restored to default.")
        return True

    source = Path(filepath).expanduser()
    if not source.is_file():
        print(f"error: file not found - {filepath}", file=sys.stderr)
        return False

    config_dir.mkdir(parents=True, exist_ok=True)
    target_path = config_dir / f"custom_alarm{source.suffix}"
    shutil.copy2(source, target_path)
    config_file.write_text(str(target_path), encoding="utf-8")
    print("Sound successfully changed.")
    return True
