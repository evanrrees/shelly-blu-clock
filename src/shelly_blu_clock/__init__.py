"""Set a Shelly BLU H&T Display ZB's clock over Bluetooth, without the Shelly app or a Shelly account."""

import argparse
import asyncio
import struct
import sys
import time
from typing import TYPE_CHECKING

from bleak import BleakClient, BleakScanner

if TYPE_CHECKING:
    from collections.abc import Sequence

    from bleak.backends.device import BLEDevice
    from bleak.backends.scanner import AdvertisementData

__all__ = ["clock_is_set", "local_time_as_utc", "main", "parse_args"]

BTHOME = "0000fcd2-0000-1000-8000-00805f9b34fb"
# GATT characteristics, from https://shelly-api-docs.shelly.cloud/docs-ble/Devices/BLU_ZB/ht_display
UNIX_TIME = "d56a3410-115e-41d1-945b-3a7f189966a1"
UTC_OFFSET = "08b83239-6f5e-4412-892d-81e59224716e"
UNITS = "8645a7a9-6bb6-41fa-a120-4034629c2519"
CLOCK_MODE = "a9e33a3f-0396-41e5-a7c4-30511ffba2ad"
TIME_SYNC = "317c7868-5889-4572-b6ef-2c436ee5a92a"
RETRY_SECONDS = 180
# A fresh or reset sensor counts up from 0 (1970); anything past 2001 means someone set the clock before.
CLOCK_SET_AFTER = 1_000_000_000


def clock_is_set(unix_time: int) -> bool:
    """Whether a sensor's clock reading looks like a real date rather than seconds since power-up."""
    return unix_time > CLOCK_SET_AFTER


def local_time_as_utc(now: float, *, utc_offset_seconds: int) -> int:
    """The local wall-clock time encoded as a UTC timestamp.

    The firmware reads the UTC offset characteristic as unsigned, so a negative offset such as -300 min shows up as
    +7:16. Writing local time with an offset of 0 sidesteps that.
    """
    return int(now) + utc_offset_seconds


def system_utc_offset_seconds() -> int:
    """This machine's current offset from UTC, DST included."""
    return -(time.altzone if time.localtime().tm_isdst else time.timezone)


def is_ht(dev: BLEDevice, adv: AdvertisementData) -> bool:
    """Match an H&T by its advertised name, or by the name macOS gives it once bonded."""
    return (adv.local_name or "").startswith("SBHT") or "H&T" in (dev.name or "")


async def scan() -> None:
    """Print every H&T in range with its signal strength."""
    found = await BleakScanner.discover(timeout=12, return_adv=True)
    for addr, (dev, adv) in found.items():
        if is_ht(dev, adv) or BTHOME in adv.service_data:
            print(f"{addr}\t{adv.local_name or dev.name}\trssi={adv.rssi}")


async def read_all(client: BleakClient) -> None:
    """Print the clock-related settings."""
    for label, uuid, fmt in [
        ("unix_time", UNIX_TIME, "<I"),
        ("utc_offset_min", UTC_OFFSET, "<h"),
        ("units(0=C,1=F)", UNITS, "<B"),
        ("clock_mode", CLOCK_MODE, "<B"),
        ("time_sync", TIME_SYNC, "<B"),
    ]:
        try:
            raw = bytes(await client.read_gatt_char(uuid))
        except Exception as e:  # noqa: BLE001 - one unreadable characteristic shouldn't hide the others
            print(f"{label}: read failed: {e}")
            continue
        val = struct.unpack(fmt, raw)[0]
        extra = f" ({time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(val))})" if uuid == UNIX_TIME else ""
        print(f"{label}: raw={raw.hex()} value={val}{extra}")


async def apply(dev: BLEDevice, args: argparse.Namespace) -> bool:
    """Connect to one H&T and apply the command; False if `set` skipped it because its clock is already set."""
    async with BleakClient(dev, timeout=15) as client:
        await read_all(client)
        if args.command == "set":
            current = struct.unpack("<I", bytes(await client.read_gatt_char(UNIX_TIME)))[0]
            if clock_is_set(current):
                print("clock already set: skipping this one (use resync to overwrite)", flush=True)
                return False
        if args.command == "mode":
            await client.write_gatt_char(CLOCK_MODE, bytes([args.n]), response=True)
            print(f"wrote clock_mode={args.n}; reading back:")
        else:
            offset = system_utc_offset_seconds()
            await client.write_gatt_char(UTC_OFFSET, struct.pack("<h", 0), response=True)
            local_now = local_time_as_utc(time.time(), utc_offset_seconds=offset)
            await client.write_gatt_char(UNIX_TIME, struct.pack("<I", local_now), response=True)
            print(f"wrote utc_offset=0 and local time as UTC ({offset // 60:+d} min); reading back:")
        await read_all(client)
    return True


async def run(args: argparse.Namespace) -> int:
    """Scan, or retry connecting to the strongest H&T in range until the command succeeds."""
    if args.command == "scan":
        await scan()
        return 0
    deadline = time.monotonic() + RETRY_SECONDS
    print("retrying for 3 min; put the H&T in BLe pairing mode", flush=True)
    skipped: set[str] = set()
    while time.monotonic() < deadline:
        found = await BleakScanner.discover(timeout=5, return_adv=True)
        cands = [(adv.rssi, dev) for dev, adv in found.values() if is_ht(dev, adv) and dev.address not in skipped]
        if not cands:
            continue
        rssi, dev = max(cands, key=lambda c: c[0])
        print(f"connecting to {dev.address[:8]} rssi={rssi}", flush=True)
        try:
            done = await apply(dev, args)
        except Exception as e:  # noqa: BLE001 - BLE connects fail transiently; retry until the deadline
            print(f"connect/write failed: {type(e).__name__}: {e}", flush=True)
        else:
            if done:
                return 0
            skipped.add(dev.address)
    print("gave up", file=sys.stderr)
    return 1


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse the command line."""
    parser = argparse.ArgumentParser(prog="shelly-blu-clock", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("scan", help="list nearby H&Ts")
    sub.add_parser("set", help="write the local time to the strongest H&T in range whose clock is unset")
    sub.add_parser("resync", help="like set, but also overwrite a clock that is already set (DST, drift)")
    mode = sub.add_parser("mode", help="write the clock mode (docs: 0 = 24 h, 1 = 12 h; unverified)")
    mode.add_argument("n", type=int, choices=[0, 1])
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the `shelly-blu-clock` command."""
    return asyncio.run(run(parse_args(argv)))
