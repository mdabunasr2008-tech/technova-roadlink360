# Mounting and site notes

These are planning notes for the pilot, not an approved installation plan. Any roadside
installation needs approval from the responsible road authority.

- **Radar:** aim along the approach lane at the angle the datasheet specifies. Measure the real
  detection range on site; do not rely on the nominal figure.
- **Camera:** mount so the crossing and its approach are in view, with a clear sightline at
  night. Define the crossing-zone polygon in `config/roadlink.json` from a real frame.
- **Warning display:** place it where approaching drivers see it **before** the crossing, with
  enough distance to react at the posted speed.
- **Detection zones (A-F):** vehicle approach, speed measurement, pedestrian crossing, conflict
  assessment, warning activation, event logging. Set their dimensions from the radar
  specification, road geometry, approach speed, visibility and field testing.
- **Power:** size the battery and panel for the worst weather month at the site; log power
  failures.
- **Verify, do not assume:** confirm on site what infrastructure already exists (signs,
  crossings, lighting, connectivity) before designing around it.
