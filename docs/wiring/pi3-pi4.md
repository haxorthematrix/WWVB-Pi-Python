# Wiring — Raspberry Pi 3 / Pi 4

Both Pi 3 and Pi 4 have the same 40-pin GPIO header layout for this
purpose. We drive **GPIO 4 (BCM) — physical pin 7 — GPCLK0** with
pigpio's hardware clock, which is generated directly from the PLLD
clock with MASH dithering. Sub-Hz error at 40 kHz and 60 kHz.

## Minimal "transmitter" — loop antenna directly off GPCLK0

```
                 Pi 3/4 GPIO header
              ┌──────────────────────┐
   3.3 V (1)  │  ●  ●  │   5 V  (2)  │
   SDA   (3)  │  ●  ●  │   5 V  (4)  │
   SCL   (5)  │  ●  ●  │   GND  (6)  │
 GPIO 4 (7)  ─┤  ●  ●  │   TXD0 (8)  │   <── GPIO 4 = GPCLK0  (carrier)
   GND   (9)  │  ●  ●  │   RXD0 (10) │
              │   ...                │
              └──────────────────────┘
                       │
                       │  220 Ω
                       ├──[R1]──┐
                       │        │
                       │     ┌──┴──┐
                       │     │     │  ferrite-rod or air-loop antenna
                       │     │  L1 │  (60–200 turns of 30 AWG magnet wire,
                       │     │     │   ~5 cm rod, near the target clock)
                       │     └──┬──┘
                       │        │
                       └─GND────┘
```

`R1 = 220 Ω` limits current from the 3.3 V GPIO and is good enough for
the near-field (a few feet) you'll be transmitting into. The loop is
the only thing that needs care: more turns = stronger field; tune by
moving the antenna closer to the clock if reception is weak.

Do **not** add a long wire antenna and expect to reach across a building.
You will (a) not get further than a meter or so and (b) be operating
unlicensed on the 60 kHz band — keep the field strength tiny.

## Pi-specific software setup

```bash
sudo apt update
sudo apt install -y pigpio python3-pigpio
sudo systemctl enable --now pigpiod
python3 -m pip install --user wwvb-pi-python   # or: pip install -e .
```

Run:

```bash
sudo -E python3 -m wwvb_pi --protocol wwvb --pi-model pi4 --gpio 4 -v
```

(`sudo` is only needed if pigpiod's socket requires it on your distro;
on Raspberry Pi OS the default install allows non-root.)

## Pi 4 caveat — clock source

On the Pi 4 (BCM2711) the PLLD source frequency is 750 MHz vs. 500 MHz on
the Pi 3 — pigpio handles this automatically. Both produce a clean 40 /
60 kHz square wave on GPIO 4 with effectively zero frequency error.
