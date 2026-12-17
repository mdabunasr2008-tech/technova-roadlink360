# Architecture

## Layers

```
 SENSE                 THINK (edge)                  WARN                      RECORD
 -----                 ------------                  ----                      ------
 Doppler radar  --->   Raspberry Pi 5                ESP32 warning unit  --->  SQLite event log (local)
  speed, direction     - YOLO detection (camera)      - amber / red lamps            |
 Camera         --->   - crossing-zone check          - buzzer (tests)               | when internet exists
                       - risk assessment (risk.py)   Connected alert (demo app)      v
                       - hold / cooldown logic                                  Ingest server -> Dashboard
```

## Operating modes (offline-first)

| Mode | What works | Depends on |
|---|---|---|
| Local | Sensing, risk assessment, lamp warnings, local event log | Roadside unit only |
| Local network | Units exchange alerts with neighbours | Local wireless link |
| Cloud | Events sync to the central dashboard | Internet, when available |

The safety-critical warning path (radar -> risk -> ESP32) never waits for the network.
Cloud sync is a background, best-effort task. Unsent events stay queued (`synced = 0`) and are
delivered later; the central store ignores duplicate deliveries.

## Risk logic (`roadlink/risk.py`)

```
speed_ms        = speed_kmh / 3.6
eta             = distance / speed_ms
stopping_dist   = speed_ms * reaction_time + speed_ms^2 / (2 * deceleration)

Pedestrian in crossing zone:
    distance <= stopping_dist * margin   OR   eta <= critical_eta   -> CRITICAL
    eta <= warn_eta                                                 -> WARNING
Speeding (speed > limit) and distance <= advisory_range             -> ADVISORY
otherwise                                                           -> NONE
```

Worked example from the blueprint: a vehicle 40 m away at 36 km/h (10 m/s) has an ETA of 4 s
(assuming constant speed). The default stopping distance with a 1.2 margin is about 35.6 m, so
the result is a WARNING; at 30 m it becomes CRITICAL.

Distance: Doppler speed radars do not always report range. If the sensor gives speed only,
the unit uses `assumed_distance_m`, the fixed distance from the measurement point to the
crossing. A radar with range output, or camera ground-plane calibration, can supply it instead.

All thresholds are **prototype defaults** in `config/roadlink.json`. The speed limit for a zone
must come from the road authority.

## Components

| Path | Role |
|---|---|
| `roadlink/risk.py` | Conflict and speeding assessment |
| `roadlink/detector.py`, `geometry.py` | YOLO wrapper, crossing-zone test |
| `roadlink/radar.py` | Serial radar input with pluggable parser |
| `roadlink/warning.py` | Console, in-memory and ESP32 serial outputs |
| `roadlink/pipeline.py` | Warning hold, event cooldown, logging |
| `roadlink/events.py` | SQLite event store, CSV export |
| `roadlink/sync.py`, `ingest.py` | Cloud-mode sync and a small ingest server |
| `roadlink/simulate.py` | Hardware-free simulation |
| `firmware/esp32_warning_unit/` | Lamp and buzzer controller with fail-safe |
| `dashboard/app.py` | Streamlit dashboard |

## Protocol: edge computer to ESP32

One ASCII line per message over USB serial at 115200 baud:
`W,<level 0-3>,<CODE>` sets the warning state; `H` is a heartbeat. The edge unit re-sends the
active state with each heartbeat; the ESP32 clears warnings that are not refreshed within
15 s and shows an amber caution blink if heartbeats stop for 5 s.
