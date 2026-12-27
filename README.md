# clock

A smooth, interactive terminal & Python library timer/alarm package created by Kang Tae-yoon (MIT License).

## Installation

```bash
pip install .
```

Or use the interactive helper script (checks if an older version is already installed and asks before overwriting):

```bash
./install.sh
```

## Usage

### Timers

```bash
clock 90s
clock 1m30s
clock 2m 5s
clock 0.5s
clock 1h 30m
```

### Alarms (uses local system timezone automatically)

```bash
clock 08:30              # Today at 08:30 (or tomorrow if passed)
clock :45                # Minute 45 of this hour (or next hour if passed)
clock 45분               # Same as :45
clock 2026-12-28 08:00   # Full date + time
clock 12-28 08:00        # Month-day + time
clock 12/28 8:30         # Slash format
clock 12월 28일 08:30    # Korean date + time
clock alarm 08:30        # Explicit alarm subcommand
```

### Sound & Help

```bash
clock -sound="/path/to/sound.wav"
clock -sound="default"
clock --help
clock --version
```

### Keyboard Controls (interactive terminals)

- `Space` — pause / resume
- `q` or `Ctrl+C` — stop and exit

User alarm preferences are stored in `~/.config/clock` (`$XDG_CONFIG_HOME/clock` on Linux/macOS or `%APPDATA%\clock` on Windows). If no packaged `default_alarm.wav` is present, a default two-tone alarm WAV is synthesized automatically using the Python standard library.

### Python API

```python
from clock import Timer, parse_alarm

timer = Timer(10)
timer.start()

target = parse_alarm(["08:30"])
```
