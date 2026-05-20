# Antenna notes

At 60 kHz (and 40 kHz) a resonant antenna is impractically large — the
wavelength is 5 km. Every consumer "atomic" clock uses a small **ferrite
rod loopstick** tuned by a parallel capacitor; the rod concentrates the
local magnetic field. To couple a signal *into* a clock from a few
meters away you do the same thing in reverse: build a small loop and
drive it from a GPIO.

## Two practical options

### Option 1 — air-core loop

* 60–200 turns of 28–32 AWG enamelled magnet wire
* Form: a 5 cm-diameter circle (a pill bottle, film canister, or 3D
  printed bobbin works)
* Connect one end to the GPIO via a 220 Ω current-limiting resistor;
  other end to GND
* No tuning capacitor needed for short-range hops (a few centimeters
  to a meter)

### Option 2 — ferrite-rod loopstick

* Salvage a ferrite rod from a junk AM radio (the long black rod with
  two coils on it)
* Wind 30–60 turns of magnet wire over the rod
* Place the rod *parallel* to the target clock's own ferrite rod, a
  few centimeters away

## Range expectations

You will get **a few centimeters to a couple of meters** out of either
antenna with 3.3 V GPIO drive. Pushing further requires either a real
amplifier (out of scope for this project) or a much larger antenna,
which is regulated by your local radio authority — keep it small.

## Verifying without a clock

If you don't have an atomic clock handy, you can probe the carrier with:

* an **SDR dongle** capable of receiving down to 40/60 kHz (most aren't —
  you need an upconverter)
* a **scope with a probe** held next to the loop
* a **second loop antenna into a sound-card line input** (sample at 192
  kHz, FFT, look for a spike at 60 kHz)

For a quick smoke test the package's `NullCarrier` will log timing
events without touching GPIO; combine with `--dry-run -vv`.
