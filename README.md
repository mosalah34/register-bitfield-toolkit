# register-bitfield-toolkit

Named bitfields inside integer registers, in pure Python.

A sensor register is one integer where every few bits mean something: a mode
here, a rate there, a signed offset in the top byte. Datasheets describe those
slices in a table, and firmware usually re-implements the table as shifts and
masks scattered through the driver. This package names the slices once, then
decodes and encodes the whole register through the names, and refuses a layout
where two fields overlap.

No dependencies, Python 3.8+.

## What is in the box

| Module | Purpose |
| --- | --- |
| `bitfield/fields.py` | `BitField` (extract, insert, masks, limits) and `RegisterMap` (decode, encode, describe) |

## Quick start

```python
from bitfield import BitField, RegisterMap

config = RegisterMap("CONFIG", [
    BitField("mode", 0, 3),
    BitField("rate", 4, 3),
    BitField("enable", 7, 1),
    BitField("offset", 8, 8, signed=True),
])

print(config.decode(0x63A6))
# {'mode': 6, 'rate': 2, 'enable': 1, 'offset': 99}

print(hex(config.encode({"mode": 5, "rate": 3, "enable": 1, "offset": -2})))
# 0xfeb5

print(hex(config.field("enable").insert(0x1234, 1)))
# 0x12b4, only bit 7 changed
```

## What it handles

- **Signed fields.** A field declared `signed=True` sign-extends on extract and
  accepts negative values on insert, so an 8-bit offset of `-2` reads back as
  `-2` and not as `254`.
- **Read-modify-write.** `insert` clears only the field's bits and writes the new
  value, so the rest of the register survives, which is what a device register
  needs.
- **Range checks.** Inserting a value the field cannot hold raises instead of
  silently truncating, and `min_value` / `max_value` say what the field can hold.
- **Overlap checks.** A `RegisterMap` refuses two fields that share a bit, at
  declaration time rather than at 3 a.m. on a device.
- **Whole-register decode and encode.** `decode` returns every field by name;
  `encode` builds a register from named values and rejects unknown names.

## Example output

`python examples/demo.py`:

```
CONFIG (16 bits)
  mode       bits  0..2   unsigned 0..7
  rate       bits  4..6   unsigned 0..7
  enable     bits  7..7   unsigned 0..1
  offset     bits  8..15  signed   -128..127

Decoding raw registers
      raw     hex   mode  rate  enable  offset
        0  0x0000      0     0       0       0
      129  0x0081      1     0       1       0
    25510  0x63A6      6     2       1      99
    65534  0xFFFE      6     7       1      -1

Encoding from named values
  values:   {enable: 1, mode: 5, offset: -2, rate: 3}
  register: 0xFEB5 (65205)
  decoded:  {enable: 1, mode: 5, offset: -2, rate: 3}

Read-modify-write: change only the enable bit
  read from device: 0x1234  {enable: 0, mode: 4, offset: 18, rate: 3}
  after setting enable: 0x12B4  {enable: 1, mode: 4, offset: 18, rate: 3}
  unchanged fields: mode, offset, rate
```

The register layout is invented for the example. The run is deterministic: fixed
values, no clock, no randomness.

## Tests

```
python -m pytest -q
```

The suite covers masks, unsigned and signed extraction including the sign bit,
insert preserving other bits, round trips, range rejection on insert, field and
register limits, whole-register decode and encode, unknown field names, overlap
and adjacency checks, and the declaration errors.

## Notes and limits

- Registers are Python ints. A 32-bit field is the widest supported, and there is
  no byte-order handling: if the device sends a register as two bytes, assembling
  them is the caller's job.
- No floating-point fields, no enumerations for field values, no bitfield arrays.
  A `mode` of 6 prints as `6`, not as a name.
- No validation against a device's reset value or reserved bits; a field declared
  over a reserved bit will happily accept a value.
- Reading and writing the register over I2C or SPI is out of scope. This package
  only turns integers into names and back.
- Nothing here has been run on hardware, and no claims are made about code size or
  timing on a device.

## Layout

```
bitfield/            package
tests/               pytest suite
examples/demo.py     the run above
```
