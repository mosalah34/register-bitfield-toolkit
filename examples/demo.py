"""Decode, encode and modify a made-up 16-bit sensor register.

The register layout is invented for the example; the mechanics are what a real
sensor datasheet describes.

Run with:  python examples/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bitfield import BitField, RegisterMap

CONFIG = RegisterMap(
    "CONFIG",
    [
        BitField("mode", 0, 3),
        BitField("rate", 4, 3),
        BitField("enable", 7, 1),
        BitField("offset", 8, 8, signed=True),
    ],
)

RAW_VALUES = [0x0000, 0x0081, 0x63A6, 0xFFFE]


def show(values):
    return "{" + ", ".join("%s: %d" % (k, values[k]) for k in sorted(values)) + "}"


def main():
    print(CONFIG.describe())
    print()

    print("Decoding raw registers")
    print("      raw     hex   mode  rate  enable  offset")
    for raw in RAW_VALUES:
        values = CONFIG.decode(raw)
        print(
            "  %7d  0x%04X  %5d %5d %7d %7d"
            % (
                raw,
                raw,
                values["mode"],
                values["rate"],
                values["enable"],
                values["offset"],
            )
        )
    print()

    print("Encoding from named values")
    wanted = {"mode": 5, "rate": 3, "enable": 1, "offset": -2}
    register = CONFIG.encode(wanted)
    print("  values:   %s" % show(wanted))
    print("  register: 0x%04X (%d)" % (register, register))
    print("  decoded:  %s" % show(CONFIG.decode(register)))
    print()

    print("Read-modify-write: change only the enable bit")
    read_back = 0x1234
    updated = CONFIG.field("enable").insert(read_back, 1)
    before = CONFIG.decode(read_back)
    after = CONFIG.decode(updated)
    print("  read from device: 0x%04X  %s" % (read_back, show(before)))
    print("  after setting enable: 0x%04X  %s" % (updated, show(after)))
    unchanged = [name for name in before if name != "enable" and before[name] == after[name]]
    print("  unchanged fields: %s" % ", ".join(sorted(unchanged)))


if __name__ == "__main__":
    main()
