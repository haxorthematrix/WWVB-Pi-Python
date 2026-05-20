"""MicroPython firmware for the Raspberry Pi Pico (RP2040).

Drop this on a Pico flashed with MicroPython 1.20+. It uses the PIO to
synthesize the 40 kHz / 60 kHz carrier on GP15 — much more precise than
software bit-banging and totally independent of the CPU.

Time source on the Pico is either:
  * manual (edit MANUAL_TIME below), or
  * an external GPS module on UART0 (GP0=TX, GP1=RX).

Wiring: see docs/wiring/pi-pico.md.
"""
import rp2
import machine
import utime

PROTOCOL = "wwvb"            # "wwvb" | "jjy40" | "jjy60"
CARRIER_PIN = 15
MANUAL_TIME = (2026, 5, 20, 13, 45, 0)   # year,mon,day,h,m,s — UTC for WWVB, JST for JJY
USE_GPS = False
GPS_UART_ID = 0
GPS_BAUD = 9600


@rp2.asm_pio(set_init=rp2.PIO.OUT_LOW)
def square_wave():
    set(pins, 1)
    set(pins, 0)


def start_carrier(pin_num, hz):
    sm = rp2.StateMachine(0, square_wave, freq=hz * 2, set_base=machine.Pin(pin_num))
    sm.active(1)
    return sm


def stop_carrier(sm, pin_num):
    sm.active(0)
    machine.Pin(pin_num, machine.Pin.OUT).value(0)


def _bcd(value, widths):
    digits = []
    remaining = value
    for w in reversed(widths):
        digits.append((remaining % 10, w))
        remaining //= 10
    digits.reverse()
    out = []
    for digit, w in digits:
        for i in range(w - 1, -1, -1):
            out.append((digit >> i) & 1)
    return out


def _yday(y, m, d):
    days = [31, 29 if ((y % 4 == 0 and y % 100 != 0) or y % 400 == 0) else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return sum(days[:m - 1]) + d


def wwvb_frame(y, mo, d, h, mi):
    s = [0] * 60
    s[0] = 'M'
    mb = _bcd(mi, (3, 4))
    s[1:4] = mb[0:3]; s[4] = 0; s[5:9] = mb[3:7]; s[9] = 'M'
    hb = _bcd(h, (2, 4))
    s[10] = 0; s[11] = 0; s[12:14] = hb[0:2]; s[14] = 0; s[15:19] = hb[2:6]; s[19] = 'M'
    doy = _yday(y, mo, d)
    db = _bcd(doy, (2, 4, 4))
    s[20:22] = db[0:2]; s[22] = 0; s[23:27] = db[2:6]; s[27] = 0; s[28:30] = db[6:8]
    s[29] = 'M'; s[30:34] = db[8:12] if len(db) >= 12 else [0]*4
    s[34:39] = [0]*5; s[39] = 'M'
    yb = _bcd(y % 100, (4, 4))
    s[40:44] = yb[0:4]; s[44] = 0; s[45:49] = yb[4:8]; s[49] = 'M'
    s[50:59] = [0]*9; s[59] = 'M'
    return s


def jjy_frame(y, mo, d, h, mi):
    s = [0] * 60
    s[0] = 'M'
    mb = _bcd(mi, (3, 4))
    s[1:4] = mb[0:3]; s[4] = 0; s[5:9] = mb[3:7]; s[9] = 'M'
    hb = _bcd(h, (2, 4))
    s[10] = 0; s[11] = 0; s[12:14] = hb[0:2]; s[14] = 0; s[15:19] = hb[2:6]; s[19] = 'M'
    doy = _yday(y, mo, d)
    db = _bcd(doy, (2, 4, 4))
    s[20] = 0; s[21] = 0; s[22:24] = db[0:2]; s[24] = 0; s[25:29] = db[2:6]
    s[29] = 'M'; s[30:34] = db[6:10]; s[34:36] = [0, 0]
    pa1 = sum(b for b in s[12:14] + s[15:19] if b == 1) % 2
    pa2 = sum(b for b in s[1:4] + s[5:9] if b == 1) % 2
    s[36] = pa1; s[37] = pa2; s[38] = 0; s[39] = 'M'
    s[40] = 0
    yb = _bcd(y % 100, (4, 4))
    s[41:45] = yb[0:4]; s[45:49] = yb[4:8]; s[49] = 'M'
    s[50:59] = [0]*9; s[59] = 'M'
    return s


def wwvb_low_duration(sym): return {0: 0.2, 1: 0.5, 'M': 0.8}[sym]
def jjy_high_duration(sym): return {0: 0.8, 1: 0.5, 'M': 0.2}[sym]


def now_tuple():
    if USE_GPS:
        return _gps_now()
    return MANUAL_TIME


def _gps_now():
    uart = machine.UART(GPS_UART_ID, baudrate=GPS_BAUD, tx=machine.Pin(0), rx=machine.Pin(1))
    while True:
        line = uart.readline()
        if not line:
            continue
        try:
            line = line.decode("ascii").strip()
        except Exception:
            continue
        if line.startswith("$GPRMC") or line.startswith("$GNRMC"):
            parts = line.split(",")
            if len(parts) >= 10 and parts[2] == "A":
                t = parts[1]; d = parts[9]
                return (2000 + int(d[4:6]), int(d[2:4]), int(d[0:2]),
                        int(t[0:2]), int(t[2:4]), int(t[4:6]))


def main():
    carrier_hz = 60_000 if PROTOCOL in ("wwvb", "jjy60") else 40_000
    is_wwvb = (PROTOCOL == "wwvb")
    sm = start_carrier(CARRIER_PIN, carrier_hz)
    try:
        while True:
            y, mo, d, h, mi, _ = now_tuple()
            frame = wwvb_frame(y, mo, d, h, mi) if is_wwvb else jjy_frame(y, mo, d, h, mi)
            t0 = utime.ticks_ms()
            for i, sym in enumerate(frame):
                if is_wwvb:
                    low_dur_ms = int(wwvb_low_duration(sym) * 1000)
                    sm.active(0)
                    utime.sleep_ms(low_dur_ms)
                    sm.active(1)
                    utime.sleep_ms(1000 - low_dur_ms)
                else:
                    high_dur_ms = int(jjy_high_duration(sym) * 1000)
                    sm.active(1)
                    utime.sleep_ms(high_dur_ms)
                    sm.active(0)
                    utime.sleep_ms(1000 - high_dur_ms)
            if not USE_GPS:
                mi += 1
                if mi >= 60: mi = 0; h += 1
                if h >= 24: h = 0; d += 1
                globals()["MANUAL_TIME"] = (y, mo, d, h, mi, 0)
    finally:
        stop_carrier(sm, CARRIER_PIN)


if __name__ == "__main__":
    main()
