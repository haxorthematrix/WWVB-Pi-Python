"""Transmit JJY (40 kHz, eastern Japan)."""
from wwvb_pi.carriers import select_carrier
from wwvb_pi.encoders.jjy import JJYEncoder
from wwvb_pi.time_sources.system import SystemTimeSource
from wwvb_pi.transmitter import Transmitter


def main():
    encoder = JJYEncoder(band="40")
    carrier = select_carrier("auto", gpio_pin=4, frequency_hz=encoder.carrier_hz)
    Transmitter(encoder, carrier, SystemTimeSource()).run()


if __name__ == "__main__":
    main()
