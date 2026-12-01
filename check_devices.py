"""Utility script to verify ADB binary discovery and connected Android devices."""

from __future__ import annotations

from core.device import _find_adb, _list_adb_devices


def main() -> int:
    adb = _find_adb()
    if not adb:
        print("ADB not found in PATH or common Android SDK locations.")
        return 1

    print(f"Found ADB: {adb}")
    devices = _list_adb_devices(adb)
    if not devices:
        print("No online ADB devices detected. Connect a phone or start an emulator.")
        return 1

    print(f"Online devices ({len(devices)}):")
    for serial in devices:
        print(f"  - {serial}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
