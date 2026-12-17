# Test plan

## Done in this repository (software)
`python -m unittest discover -s tests -t . -v` runs 31 tests covering: stopping distance and ETA
maths (including the 40 m / 36 km/h blueprint example), warning levels, hold and cooldown logic,
event storage and de-duplication, offline-then-online sync against a local ingest server,
point-in-polygon and pedestrian-zone tests, radar line parsing, config validation and
repeatable simulation runs.

## Still to do (needs hardware and a site)
| Test | Method | Pass criterion (set before testing) |
|---|---|---|
| Radar speed accuracy | Compare against a reference speed (GPS or calibrated) at several speeds | Error within a limit chosen by the team |
| Detection quality | Label local footage; compute precision and recall for person and each vehicle class | Targets agreed per class, including night and crowded scenes |
| End-to-end latency | Time from detection to lamp change, measured with a timestamped trigger | Meets the reaction time the warning distance assumes |
| False alarms | Count unwanted warnings over long runs | Rate below a limit the team defines |
| Offline operation | Disconnect network; confirm warnings and logging continue, then sync on reconnect | No lost events |
| Fail-safe | Unplug the Pi; confirm the ESP32 shows the caution blink within 5 s | Behaviour as documented |
| Power | Run on battery through a night; log voltage | No brown-out resets |
| Environment | Dust, heat and rain checks on the enclosure | Ratings confirmed |

Record every result with date, site, conditions and software version. Report real numbers,
including failures.
