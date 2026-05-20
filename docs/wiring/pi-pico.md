# Wiring — Raspberry Pi Pico (RP2040)

> ℹ️ The Pi Pico is a **microcontroller**, not a Linux SBC. The CPython
> package in this repo can't drive it directly. Instead, flash the
> Pico with MicroPython and copy `pico/wwvb_pico.py` to it as `main.py`.
> (There is no Raspberry Pi product called "Pi Nano" — if you meant the
> Pico, this is the file. If you meant a separate non-Raspberry-Pi
> board, the GPIO toggling pattern in `wwvb_pico.py` will port to any
> board MicroPython supports — adjust the pin numbers.)

## Why the Pico is actually a great fit

The RP2040's **PIO** (programmable I/O) blocks let you spin up a square
wave on any GPIO with literally zero CPU load and crystal-locked
precision. That's a better carrier than the Pi 3/4's GPCLK output and
way better than any software-PWM on a Linux box.

## Pinout

```
                Raspberry Pi Pico
              ┌──────────────────────┐
    GP0 (1)  ─┤  ● UART0 TX          │   <── GPS module RX (if used)
    GP1 (2)  ─┤  ● UART0 RX          │   <── GPS module TX
    GND (3)  ─┤  ●                   │
    GP2 (4)   │  ●                   │
    ...                              │
   GP15 (20) ─┤  ●                   │   <── 40/60 kHz CARRIER OUT
    ...                              │
    3V3 (36) ─┤  ●                   │   --> GPS module VCC (if 3.3 V)
    GND (38) ─┤  ●                   │
              └──────────────────────┘
```

## Schematic

```
       GP15 ──┬──[220 Ω]──┐
              │           │
              │        ┌──┴──┐
              │        │ L1  │  ferrite-rod loop antenna
              │        └──┬──┘
              │           │
              └─GND───────┘

       Optional GPS module (e.g. NEO-6M):
       GPS VCC  ── 3V3      (pin 36)
       GPS GND  ── GND      (pin 38)
       GPS TX   ── GP1      (UART0 RX, pin 2)
       GPS RX   ── GP0      (UART0 TX, pin 1)
```

## Flashing the firmware

1. Install MicroPython on the Pico — hold BOOTSEL, plug in USB, drag
   the official `.uf2` to the RPI-RP2 drive.
2. Copy `pico/wwvb_pico.py` to the Pico as `main.py` (use Thonny, mpremote,
   or rshell).
3. Edit the constants at the top:
   * `PROTOCOL = "wwvb"` / `"jjy40"` / `"jjy60"`
   * `MANUAL_TIME = (year, month, day, h, m, s)` — UTC for WWVB, JST for JJY
   * `USE_GPS = True` if you wired up a GPS module on UART0
4. Reset. The Pico starts transmitting immediately and keeps its own
   minute counter from the manual start, or keeps re-syncing from the
   GPS fix when one is available.

## Why we don't reuse the CPython package on the Pico

MicroPython doesn't ship `RPi.GPIO`, `pigpio`, `pyserial`, or `pynmea2`.
The CPython package depends on at least one of those. The standalone
file is short enough that maintaining it as a parallel implementation
is the simplest option.
