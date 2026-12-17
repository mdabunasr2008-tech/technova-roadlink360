# Wiring overview (prototype)

> This is a **functional connection guide**, not a certified electrical design. Confirm the
> pinout, logic level (3.3 V or 5 V), supply voltage and current of every module against its
> datasheet before powering anything. Have a competent person check mains-adjacent or
> battery-charging circuits.

```
                    +-----------------------------+
 12 V battery ----> | Fuse -> DC-DC buck (5 V)    |--+--> Raspberry Pi 5 (use its rated supply)
 (or solar charge   +-----------------------------+  |
  controller)                                         +--> ESP32 (via USB from the Pi)
                                                      +--> Radar module (per datasheet)

 Radar ------ UART / USB-TTL ------> Raspberry Pi      (e.g. /dev/ttyUSB1)
 Camera ----- CSI / USB ----------> Raspberry Pi
 Raspberry Pi -- USB serial 115200 -> ESP32            (e.g. /dev/ttyUSB0, protocol in firmware header)

 ESP32 GPIO25 -> driver stage -> AMBER lamp / LED panel
 ESP32 GPIO26 -> driver stage -> RED lamp
 ESP32 GPIO27 -> driver stage -> buzzer (controlled tests only)
```

## Driver stage
- Logic-level N-channel MOSFET per output (or a relay module with a flyback diode).
- LED panels run from the battery rail, switched by the MOSFET; the ESP32 only drives the gate.
- Add a series resistor for any bare indicator LED used on the bench.

## Protection
- Fuse on the battery feed; reverse-polarity protection.
- Keep radar and camera power clean (separate regulator if you see noise).
- Weather-resistant enclosure with cable glands; vent or desiccant against condensation.

## Bench checklist
1. Power the ESP32 alone: lamp test runs for under a second.
2. Send `W,3,PED_CRITICAL` by serial terminal: amber and red alternate, buzzer pulses.
3. Stop sending: after 5 s the unit shows the slow amber caution blink (link-lost fail-safe).
4. Send `W,0,NONE`, then `H` once a second: lamps off, caution blink does not appear.
