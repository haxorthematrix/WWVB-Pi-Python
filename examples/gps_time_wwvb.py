"""Transmit WWVB synced to a serial NMEA GPS module on the Pi UART."""
from wwvb_pi.carriers import select_carrier
from wwvb_pi.encoders.wwvb import WWVBEncoder
from wwvb_pi.time_sources.gps import GPSTimeSource
from wwvb_pi.transmitter import Transmitter


def main():
    encoder = WWVBEncoder()
    carrier = select_carrier("auto", gpio_pin=4, frequency_hz=encoder.carrier_hz)
    ts = GPSTimeSource(port="/dev/ttyAMA0", baud=9600)
    Transmitter(encoder, carrier, ts).run()


if __name__ == "__main__":
    main()
