# TECHNOVA ROADLINK 360

**Low-Cost Intelligent Vehicle-to-Road Safety Monitoring, Hazard Detection and Early Warning Network**

| | |
|---|---|
| Team | **Technova** |
| Team representative | **MD Abubakar** |
| Event | Road Safety Hackathon 2027 |
| Primary theme | Safer Speeds on Rural Roads and Highways |
| Secondary themes | Protecting Two-Wheeler Riders and Pedestrians; Emergency Care that Saves Crash Victims (later module) |
| Proposed first pilot | Jagtial district, Telangana, India |
| Status | Working software prototype and simulation; hardware designed, **not yet field-tested** |

---

## 1. The idea

A rural highway passes through a village. Motorcycles, tractors, cars, buses and pedestrians share the
same road, and a static speed-limit board cannot tell a driver that someone is about to cross.

RoadLink 360 is an affordable roadside unit that:

1. **Measures** the speed of approaching vehicles (Doppler radar).
2. **Detects** pedestrians and vehicles at a crossing (edge-AI camera).
3. **Warns** drivers with roadside LED signals, and can alert compatible connected devices.
4. **Records** speeding and hazard events in a dashboard for analysis.

It makes ordinary roads smarter **without** requiring every vehicle to carry connected-car technology.

**Offline-first:** the warning path runs entirely on the roadside unit. Internet is only used to
sync events to the dashboard when it happens to be available.

## 2. Why it is needed

Government of India figures for 2024 report 4,87,707 road accidents and 1,77,175 road fatalities,
with 3,45,024 over-speeding-related accidents across all road categories. NCRB's 2024 data records
59.7% of accidents at rural locations. On National Highways, two-wheelers were involved in 64,840
accidents and 29,191 deaths (MoRTH). Please verify against the official publications before citing.

## 3. What is in this repository

```
roadlink360/
├── README.md
├── LICENSE                     MIT
├── requirements.txt            optional extras; core uses the standard library only
├── roadlink/                   edge software (Python)
│   ├── risk.py                 ETA, stopping distance, warning levels
│   ├── detector.py, geometry.py  YOLO wrapper and crossing-zone test
│   ├── radar.py                serial radar input (pluggable parser)
│   ├── warning.py              console / in-memory / ESP32 serial outputs
│   ├── pipeline.py             warning hold, event cooldown, logging
│   ├── events.py               SQLite event store and CSV export
│   ├── sync.py, ingest.py      offline-first cloud sync and a small ingest server
│   ├── simulate.py             hardware-free simulation
│   └── main.py                 entry point (simulation or live unit)
├── firmware/esp32_warning_unit/  ESP32 lamp and buzzer controller with fail-safe
├── dashboard/app.py            Streamlit road safety dashboard
├── config/roadlink.json        thresholds and unit settings
├── hardware/                   bill of materials, wiring, mounting notes
├── docs/                       architecture, safety and scope, test plan, pitch deck, sample run
├── data/sample_events.csv      events from a synthetic simulation run
├── tests/                      31 unit tests
└── scripts/run_demo.sh         tests + simulation in one command
```

## 4. Quick start (no hardware, no internet)

Requires Python 3.9 or newer.

```bash
cd roadlink360
python3 -m unittest discover -s tests -t . -v          # run the tests
python3 -m roadlink.simulate --vehicles 200 --seed 7 --db data/demo.db
```

Optional dashboard:

```bash
pip install streamlit
streamlit run dashboard/app.py -- --db data/demo.db
```

Optional cloud-mode demo (two terminals):

```bash
python3 -m roadlink.ingest --db data/central.db --port 8080
# set "sync_url": "http://127.0.0.1:8080/ingest" in config/roadlink.json, then run a unit
```

## 5. Running on real hardware (prototype)

1. Wire the parts as described in `hardware/wiring.md`; flash `firmware/esp32_warning_unit` with the Arduino IDE.
2. On the Raspberry Pi: `pip install pyserial opencv-python ultralytics`.
3. Write the radar parser for your module (see `roadlink/radar.py`) and set the crossing polygon in `config/roadlink.json`.
4. Start the unit:

```bash
python3 -m roadlink.main --camera 0 --radar-port /dev/ttyUSB1 \
    --esp32-port /dev/ttyUSB0 --config config/roadlink.json
```

The live path needs the physical hardware and has **not** been validated in the field.

## 6. How the risk logic works

```
ETA = distance / speed
stopping distance = v * reaction_time + v^2 / (2 * deceleration)
```

- Pedestrian in the crossing zone and the vehicle cannot comfortably stop (or ETA is very short): **critical** warning.
- Pedestrian in the zone and the vehicle arrives within the warning time: **warning**.
- Speeding with no pedestrian: **advisory** ("SLOW DOWN").

Example: 40 m away at 36 km/h gives an ETA of 4 s. Details and assumptions are in `docs/architecture.md`.
All thresholds are prototype defaults; speed limits must come from the road authority.

## 7. What is verified and what is not

| Area | Status |
|---|---|
| Risk logic, event store, sync, geometry, config, simulation | Implemented and covered by 31 passing unit tests |
| Offline-then-online sync | Tested against the local ingest server |
| ESP32 firmware | Written; **not compiled or run on a board in this repository's test run** |
| Live camera, radar and YOLO path | Written; needs hardware and **has not been tested** |
| Detection accuracy on Indian traffic | **Not measured**; stock models may miss tractors, three-wheelers and crowded scenes |
| Field performance at Jagtial | **Not tested** |

The sample run in `docs/sample_run.txt` uses synthetic traffic with assumed speeds, and simulated
vehicles do not slow down for warnings. Treat those numbers as a demonstration of the pipeline, not as predictions.

## 8. Scope and safety

- Supplementary warnings only: **no control of traffic signals**.
- **No ambulance dispatch** in this version; emergency-service integration is a later module.
- Not an enforcement tool.
- Any roadside installation needs road-authority approval and a qualified installer.

See `docs/safety_and_scope.md` for responsible-use notes, privacy and limitations.

## 9. Roadmap

1. **Hackathon prototype:** model T-junction with speed monitoring, pedestrian detection and coordinated LED warnings.
2. **Jagtial field pilot:** verify site conditions, set zones from measurements, test on local consented footage.
3. **Scale and extend:** link nearby units, rank high-risk locations from event data, add emergency-service integration as a later module.

## 10. Cost

Estimated about ₹12,350 to ₹27,200 per demonstration unit (planning estimates, not supplier quotes);
see `hardware/bom.csv`.

## 11. Team

**Technova** - representative: **MD Abubakar**.

## 12. License

MIT, see `LICENSE`. Provided as a prototype without warranty; not certified for road use.
