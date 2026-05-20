from .base import Carrier
from .pigpio_carrier import PigpioCarrier
from .rpi_gpio_carrier import RPiGPIOCarrier
from .null_carrier import NullCarrier

__all__ = ["Carrier", "PigpioCarrier", "RPiGPIOCarrier", "NullCarrier", "select_carrier"]


def select_carrier(pi_model: str, gpio_pin: int, frequency_hz: int) -> Carrier:
    """Pick the best carrier backend for a Pi model.

    pi_model: one of "pi3", "pi4", "pi-zero", "pi-zero2", "pico", "auto"
    """
    model = pi_model.lower()
    if model == "pico":
        raise RuntimeError(
            "The Raspberry Pi Pico is a microcontroller and is not driven from "
            "this CPython package. Flash `pico/wwvb_pico.py` to the Pico with "
            "MicroPython instead — see docs/wiring/pi-pico.md."
        )
    if model in ("pi3", "pi4", "pi-zero", "pi-zero2", "auto"):
        try:
            return PigpioCarrier(gpio_pin=gpio_pin, frequency_hz=frequency_hz)
        except Exception:
            return RPiGPIOCarrier(gpio_pin=gpio_pin, frequency_hz=frequency_hz)
    raise ValueError(f"unknown Pi model: {pi_model}")
