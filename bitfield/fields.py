"""Bitfield extraction and insertion over integer registers.

A field is a name, a start bit and a width. Extraction shifts and masks;
insertion clears the field and writes the new value, leaving the rest of the
register untouched, which is what a read-modify-write to a device register has to
do.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List


@dataclass(frozen=True)
class BitField:
    """One named slice of a register."""

    name: str
    lsb: int
    width: int
    signed: bool = False

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("field name must not be empty")
        if self.lsb < 0:
            raise ValueError("lsb must be >= 0 for %s" % self.name)
        if not 1 <= self.width <= 32:
            raise ValueError("width must be 1..32 for %s" % self.name)
        if self.signed and self.width < 2:
            raise ValueError("a signed field needs at least 2 bits (%s)" % self.name)

    @property
    def raw_mask(self) -> int:
        return (1 << self.width) - 1

    @property
    def mask(self) -> int:
        """The field's bits, already shifted into place."""
        return self.raw_mask << self.lsb

    @property
    def min_value(self) -> int:
        if self.signed:
            return -(1 << (self.width - 1))
        return 0

    @property
    def max_value(self) -> int:
        if self.signed:
            return (1 << (self.width - 1)) - 1
        return self.raw_mask

    def extract(self, register: int) -> int:
        """Read the field out of a register, sign-extending when signed."""
        raw = (int(register) >> self.lsb) & self.raw_mask
        if self.signed and raw & (1 << (self.width - 1)):
            raw -= 1 << self.width
        return raw

    def insert(self, register: int, value: int) -> int:
        """Write ``value`` into the field, leaving every other bit alone."""
        value = int(value)
        if not self.min_value <= value <= self.max_value:
            raise ValueError(
                "%s is %d bits, value %d is outside %d..%d"
                % (self.name, self.width, value, self.min_value, self.max_value)
            )
        cleared = int(register) & ~self.mask
        return cleared | ((value & self.raw_mask) << self.lsb)


class RegisterMap:
    """A set of fields that together describe one register."""

    def __init__(self, name: str, fields: Iterable[BitField]) -> None:
        if not name:
            raise ValueError("register name must not be empty")
        self.name = name
        self._fields: List[BitField] = list(fields)
        if not self._fields:
            raise ValueError("a register needs at least one field")
        seen = set()
        for field in self._fields:
            if not isinstance(field, BitField):
                raise TypeError("register entries must be BitField instances")
            if field.name in seen:
                raise ValueError("duplicate field %r" % field.name)
            seen.add(field.name)
        self._check_overlaps()

    def _check_overlaps(self) -> None:
        used = 0
        for field in self._fields:
            if used & field.mask:
                raise ValueError(
                    "field %r overlaps an earlier field in %s" % (field.name, self.name)
                )
            used |= field.mask

    @property
    def fields(self) -> List[BitField]:
        return list(self._fields)

    @property
    def bits(self) -> int:
        """How many bits the register needs."""
        return max(field.lsb + field.width for field in self._fields)

    def field(self, name: str) -> BitField:
        for field in self._fields:
            if field.name == name:
                return field
        raise KeyError(
            "unknown field %r, known: %s"
            % (name, ", ".join(f.name for f in self._fields))
        )

    def decode(self, register: int) -> Dict[str, int]:
        """Every field's value, in declaration order."""
        return {field.name: field.extract(register) for field in self._fields}

    def encode(self, values: Dict[str, int]) -> int:
        """Build a register from named values. Unset fields are zero."""
        known = set(field.name for field in self._fields)
        for key in values:
            if key not in known:
                raise KeyError(
                    "unknown field %r, known: %s" % (key, ", ".join(sorted(known)))
                )
        register = 0
        for field in self._fields:
            if field.name in values:
                register = field.insert(register, values[field.name])
        return register

    def describe(self) -> str:
        lines = ["%s (%d bits)" % (self.name, self.bits)]
        for field in self._fields:
            kind = "signed" if field.signed else "unsigned"
            lines.append(
                "  %-10s bits %2d..%-2d  %-8s %d..%d"
                % (
                    field.name,
                    field.lsb,
                    field.lsb + field.width - 1,
                    kind,
                    field.min_value,
                    field.max_value,
                )
            )
        return "\n".join(lines)
