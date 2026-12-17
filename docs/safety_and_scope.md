# Safety, scope and responsible use

## What RoadLink 360 is
A supplementary roadside warning and monitoring aid for selected rural junctions and crossings.

## What it is not (in this version)
- It does **not** control traffic signals. Authorised traffic control stays separate.
- It does **not** dispatch ambulances or integrate with emergency services. That is a later module.
- It is **not** an enforcement or ticketing system. Do not use its readings to penalise drivers.
- It has **not** been validated on a public road. Results in this repository come from
  simulation and unit tests only.

## Before any field installation
1. Written approval from the responsible road authority; installation by qualified people.
2. Confirm on site what infrastructure already exists. Do not assume absence.
3. Check current Indian radio regulations before using any wireless module (Wi-Fi, LoRa, cellular).
4. Electrical review of power, battery and enclosure; use rated parts and protection.
5. Test first on a closed or controlled area with consenting participants.

## Privacy
- The default pipeline stores **events** (time, speed, class, warning), not video or images.
- Do not record or publish footage of people without consent and a lawful basis.
- Camera data used to test or fine-tune models should be locally collected with consent, or
  from public sample footage.

## Known limitations
- Stock COCO detectors may miss or mislabel Indian motorcycles, three-wheelers, tractors,
  unusual loads and crowded crossings. Validate locally and fine-tune if needed.
- The risk model assumes constant vehicle speed and standard reaction and braking values.
  Real drivers and road surfaces vary; calibrate and test.
- The simulator assumes vehicles do not react to warnings, so simulated counts are not
  predictions of real-world outcomes.
- Radar protocol parsing is module-specific and must be written from the chosen module's datasheet.
- The ingest server has no authentication or TLS. Do not expose it publicly as is.
