# Wiring — Raspberry Pi Zero / Zero 2 W

Same 40-pin header pinout as the Pi 3/4. The Zero (BCM2835) and Zero 2 W
(BCM2710A1) both support hardware-clock output on GPIO 4 (GPCLK0).

The Zero family is a great fit for a permanent atomic-clock companion:
low power, small footprint, runs headless. The Zero 2 W's quad-core
ARM is more than enough overhead to keep the pigpio scheduler precise.

## Schematic

Identical to the Pi 3/4 wiring — see [pi3-pi4.md](pi3-pi4.md). The only
practical difference is mechanical:

```
                 Pi Zero / Zero 2 W header
              ┌──────────────────────┐
   3.3 V (1)  │  ●  ●  │   5 V  (2)  │
   ...                                │
 GPIO 4 (7)  ─┤  ●  ●  │   TXD0 (8)  │   <── carrier out
   GND   (9)  │  ●  ●  │   ...        │
              └──────────────────────┘
                  │
                  ├──[220 Ω]──┐
                  │           │
                  │        ┌──┴──┐
                  │        │ L1  │  ferrite-rod loop antenna
                  │        └──┬──┘
                  │           │
                  └─GND───────┘
```

## Notes specific to the Zero

* The Zero 1 (single-core) can suffer carrier jitter under load because
  pigpio's scheduler shares the only core with everything else. Keep
  the workload light — disable HDMI (`sudo /usr/bin/tvservice -o`),
  avoid running a desktop, and the carrier stays clean.
* The Zero 2 W has no such issue.
* GPIO header on the Zero is unpopulated — solder a 2x20 male header
  on or use a press-fit hammer header.

## Software setup

Same commands as the Pi 3/4. Pass `--pi-model pi-zero` (or `pi-zero2`)
to make the model explicit in logs; the backend selection is identical.
