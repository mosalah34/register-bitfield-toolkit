"""Named bitfields inside integer registers.

A sensor register is an integer where every few bits mean something. This package
names those slices once, then decodes and encodes a whole register through the
names, with signed fields handled and overlapping fields refused at declaration
time.
"""

from .fields import BitField, RegisterMap

__all__ = ["BitField", "RegisterMap"]

__version__ = "0.1.0"
