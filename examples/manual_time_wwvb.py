"""Transmit WWVB using a manually-set start time.

Run on the Pi:
    sudo systemctl start pigpiod
    python -m wwvb_pi --protocol wwvb --time-source manual \
        --manual-time 2026-05-20T13:45:00Z --duration 5
"""
from datetime import datetime, timezone

from wwvb_pi.carriers import select_carrier
from wwvb_pi.encoders.wwvb import WWVBEncoder
from wwvb_pi.time_sources.manual import ManualTimeSource
from wwvb_pi.transmitter import Transmitter


def main():
    encoder = WWVBEncoder(dst_in_effect=False)
    carrier = select_carrier("auto", gpio_pin=4, frequency_hz=encoder.carrier_hz)
    ts = ManualTimeSource(datetime(2026, 5, 20, 13, 45, 0, tzinfo=timezone.utc))
    Transmitter(encoder, carrier, ts).run(duration_minutes=5)


if __name__ == "__main__":
    main()
