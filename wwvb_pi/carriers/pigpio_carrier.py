"""pigpio-based hardware-clock carrier.

Uses pigpio's `hardware_clock()` on GPCLK-capable pins to synthesize the
carrier directly from the PLLD with MASH dithering. This gives a much
cleaner waveform than software PWM and works on the Pi Zero, Zero 2, 3,
and 4.

Hardware-clock capable pins (BCM numbering):
    GPCLK0 -> GPIO 4   (physical pin 7)    <- the default
    GPCLK1 -> GPIO 5, 6, 21, 42, 44
    GPCLK2 -> GPIO 32, 43

Pi 4 supports up to ~125 MHz; 60 kHz and 40 kHz are well within range and
divider error at MASH=1 is sub-Hz.
"""
from __future__ import annotations

from .base import Carrier


class PigpioCarrier(Carrier):
    name = "pigpio"

    def __init__(self, gpio_pin: int = 4, frequency_hz: int = 60_000) -> None:
        try:
            import pigpio  # type: ignore
        except ImportError as e:
            raise ImportError(
                "PigpioCarrier needs the `pigpio` Python package and the "
                "pigpiod daemon. Install: `sudo apt install pigpio python3-pigpio` "
                "then `sudo systemctl start pigpiod`."
            ) from e
        self._pigpio = pigpio
        self._pi = pigpio.pi()
        if not self._pi.connected:
            raise RuntimeError(
                "Could not connect to pigpiod. Start it with: sudo systemctl start pigpiod"
            )
        self.gpio_pin = gpio_pin
        self.frequency_hz = frequency_hz
        self._running = False

    def start(self) -> None:
        rc = self._pi.hardware_clock(self.gpio_pin, self.frequency_hz)
        if rc < 0:
            raise RuntimeError(
                f"pigpio hardware_clock(gpio={self.gpio_pin}, hz={self.frequency_hz}) "
                f"failed with code {rc}. GPIO must be one of 4, 5, 6, 20, 21, 32, 34, 42, 43, 44."
            )
        self._running = True

    def set_high(self) -> None:
        if not self._running:
            self.start()

    def set_low(self) -> None:
        self._pi.hardware_clock(self.gpio_pin, 0)
        self._running = False

    def stop(self) -> None:
        try:
            self._pi.hardware_clock(self.gpio_pin, 0)
            self._pi.set_mode(self.gpio_pin, self._pigpio.INPUT)
        finally:
            self._pi.stop()
            self._running = False
