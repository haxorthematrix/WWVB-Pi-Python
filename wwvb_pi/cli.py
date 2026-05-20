"""Command-line interface."""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timezone

from .carriers import select_carrier
from .carriers.null_carrier import NullCarrier
from .encoders.jjy import JJYEncoder
from .encoders.wwvb import WWVBEncoder
from .time_sources.manual import ManualTimeSource
from .time_sources.system import SystemTimeSource
from .transmitter import Transmitter


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="wwvb-pi",
        description="Raspberry Pi WWVB / JJY low-frequency time-code transmitter.",
    )
    p.add_argument(
        "--protocol", choices=["wwvb", "jjy40", "jjy60"], default="wwvb",
        help="WWVB (60 kHz, US), JJY40 (40 kHz, JP East), or JJY60 (60 kHz, JP West).",
    )
    p.add_argument(
        "--pi-model", choices=["pi3", "pi4", "pi-zero", "pi-zero2", "pico", "auto"],
        default="auto",
        help="Pi model selects the carrier backend. 'pico' is informational — "
             "the Pico has its own firmware in pico/wwvb_pico.py.",
    )
    p.add_argument(
        "--gpio", type=int, default=4,
        help="BCM GPIO pin for carrier output (default 4 = GPCLK0). "
             "Must be hardware-clock capable when using pigpio: 4, 5, 6, 20, 21, 32, 42, 43, 44.",
    )
    t = p.add_mutually_exclusive_group()
    t.add_argument("--time-source", choices=["system", "manual", "gps"], default="system",
                   help="Where to read 'now' from (default: system clock).")
    p.add_argument("--manual-time",
                   help="ISO-8601 UTC time for --time-source manual (e.g. 2026-05-20T13:45:00Z).")
    p.add_argument("--gps-port", default="/dev/ttyAMA0",
                   help="Serial device for the GPS module (--time-source gps).")
    p.add_argument("--gps-baud", type=int, default=9600)
    p.add_argument("--dst", action="store_true", help="WWVB: DST is currently in effect.")
    p.add_argument("--duration", type=float, default=None,
                   help="Stop after this many minutes (default: run forever).")
    p.add_argument("--dry-run", action="store_true",
                   help="Use a NullCarrier — encode + log timing without touching GPIO.")
    p.add_argument("-v", "--verbose", action="count", default=0,
                   help="Repeat for more logging (-v info, -vv debug).")
    return p


def _make_encoder(args):
    if args.protocol == "wwvb":
        return WWVBEncoder(dst_in_effect=args.dst)
    band = "40" if args.protocol == "jjy40" else "60"
    return JJYEncoder(band=band)


def _make_time_source(args):
    if args.time_source == "system":
        return SystemTimeSource()
    if args.time_source == "manual":
        if not args.manual_time:
            print("--time-source manual requires --manual-time ISO-8601", file=sys.stderr)
            sys.exit(2)
        return ManualTimeSource.from_string(args.manual_time)
    if args.time_source == "gps":
        from .time_sources.gps import GPSTimeSource
        return GPSTimeSource(port=args.gps_port, baud=args.gps_baud)
    raise ValueError(args.time_source)


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    level = logging.WARNING - 10 * min(args.verbose, 2)
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    encoder = _make_encoder(args)
    if args.dry_run:
        carrier = NullCarrier(gpio_pin=args.gpio, frequency_hz=encoder.carrier_hz)
    else:
        carrier = select_carrier(args.pi_model, args.gpio, encoder.carrier_hz)
    time_source = _make_time_source(args)

    tx = Transmitter(encoder=encoder, carrier=carrier, time_source=time_source)
    try:
        tx.run(duration_minutes=args.duration)
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
