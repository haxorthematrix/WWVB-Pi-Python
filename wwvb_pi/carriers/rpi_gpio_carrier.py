"""RPi.GPIO software-PWM fallback. Use only if pigpio is unavailable.

Software PWM at 40/60 kHz on a Pi is jittery — the kernel will preempt
the user-space thread and you'll get audible/visible glitches on the
carrier. Prefer pigpio. This backend exists so the package can still load
on bare-bones systems for testing.
"""
from __future__ import annotations

from .base import Carrier


class RPiGPIOCarrier(Carrier):
    name = "RPi.GPIO-pwm"

    def __init__(self, gpio_pin: int = 4, frequency_hz: int = 60_000) -> None:
        try:
            import RPi.GPIO as GPIO  # type: ignore
        except ImportError as e:
            raise ImportError(
                "RPiGPIOCarrier needs the `RPi.GPIO` package. Install: pip install RPi.GPIO"
            ) from e
        self._GPIO = GPIO
        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(gpio_pin, GPIO.OUT)
        self.gpio_pin = gpio_pin
        self.frequency_hz = frequency_hz
        self._pwm = GPIO.PWM(gpio_pin, frequency_hz)
        self._running = False

    def start(self) -> None:
        self._pwm.start(50)
        self._running = True

    def set_high(self) -> None:
        if not self._running:
            self.start()
        else:
            self._pwm.ChangeDutyCycle(50)

    def set_low(self) -> None:
        if self._running:
            self._pwm.ChangeDutyCycle(0)

    def stop(self) -> None:
        try:
            self._pwm.stop()
        finally:
            self._GPIO.cleanup(self.gpio_pin)
            self._running = False
