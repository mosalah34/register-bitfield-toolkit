import pytest

from bitfield import BitField, RegisterMap


def sensor_register():
    return RegisterMap(
        "CONFIG",
        [
            BitField("mode", 0, 3),
            BitField("rate", 4, 3),
            BitField("enable", 7, 1),
            BitField("offset", 8, 8, signed=True),
        ],
    )


def test_masks():
    field = BitField("mode", 0, 3)
    assert field.raw_mask == 0b111
    assert field.mask == 0b111
    upper = BitField("offset", 8, 8)
    assert upper.mask == 0xFF00


def test_extract_unsigned():
    field = BitField("rate", 4, 3)
    assert field.extract(0x0000) == 0
    assert field.extract(0x0030) == 3
    assert field.extract(0x0070) == 7
    assert field.extract(0x00FF) == 7


def test_extract_signed_extends_the_sign():
    field = BitField("offset", 8, 8, signed=True)
    assert field.extract(0x0000) == 0
    assert field.extract(0x7F00) == 127
    assert field.extract(0x8000) == -128
    assert field.extract(0xFF00) == -1


def test_insert_leaves_other_bits_alone():
    field = BitField("rate", 4, 3)
    register = 0xF080
    assert field.insert(register, 5) == 0xF0D0
    assert field.extract(field.insert(register, 5)) == 5


def test_insert_round_trips_through_extract():
    field = BitField("offset", 8, 8, signed=True)
    for value in (-128, -2, -1, 0, 1, 127):
        assert field.extract(field.insert(0, value)) == value


def test_insert_rejects_values_outside_the_field():
    unsigned = BitField("rate", 4, 3)
    with pytest.raises(ValueError):
        unsigned.insert(0, 8)
    with pytest.raises(ValueError):
        unsigned.insert(0, -1)
    signed = BitField("offset", 8, 8, signed=True)
    with pytest.raises(ValueError):
        signed.insert(0, 128)
    with pytest.raises(ValueError):
        signed.insert(0, -129)


def test_field_limits():
    assert BitField("a", 0, 1).min_value == 0
    assert BitField("a", 0, 1).max_value == 1
    assert BitField("a", 0, 8, signed=True).min_value == -128
    assert BitField("a", 0, 8, signed=True).max_value == 127


def test_field_declaration_errors():
    with pytest.raises(ValueError):
        BitField("", 0, 1)
    with pytest.raises(ValueError):
        BitField("a", -1, 1)
    with pytest.raises(ValueError):
        BitField("a", 0, 0)
    with pytest.raises(ValueError):
        BitField("a", 0, 33)
    with pytest.raises(ValueError):
        BitField("a", 0, 1, signed=True)


def test_decode_reads_every_field():
    register_map = sensor_register()
    values = register_map.decode(0x0A5A)
    assert values == {"mode": 2, "rate": 5, "enable": 0, "offset": 10}


def test_encode_builds_the_register():
    register_map = sensor_register()
    register = register_map.encode({"mode": 5, "rate": 3, "enable": 1, "offset": -2})
    assert register == 0xFEB5
    assert register_map.decode(register) == {
        "mode": 5,
        "rate": 3,
        "enable": 1,
        "offset": -2,
    }


def test_encode_leaves_unset_fields_at_zero():
    register_map = sensor_register()
    assert register_map.encode({"enable": 1}) == 0x0080


def test_encode_rejects_unknown_fields():
    with pytest.raises(KeyError) as info:
        sensor_register().encode({"turbo": 1})
    assert "turbo" in str(info.value)


def test_encode_rejects_out_of_range_values():
    with pytest.raises(ValueError):
        sensor_register().encode({"mode": 8})


def test_field_lookup():
    register_map = sensor_register()
    assert register_map.field("rate").width == 3
    with pytest.raises(KeyError) as info:
        register_map.field("nope")
    assert "rate" in str(info.value)


def test_overlapping_fields_are_refused():
    with pytest.raises(ValueError):
        RegisterMap("BAD", [BitField("a", 0, 4), BitField("b", 2, 4)])


def test_adjacent_fields_are_fine():
    register_map = RegisterMap("OK", [BitField("a", 0, 4), BitField("b", 4, 4)])
    assert register_map.encode({"a": 0xF, "b": 0x1}) == 0x1F


def test_register_declaration_errors():
    with pytest.raises(ValueError):
        RegisterMap("", [BitField("a", 0, 1)])
    with pytest.raises(ValueError):
        RegisterMap("EMPTY", [])
    with pytest.raises(ValueError):
        RegisterMap("DUP", [BitField("a", 0, 1), BitField("a", 1, 1)])
    with pytest.raises(TypeError):
        RegisterMap("BAD", ["a"])


def test_bits_and_describe():
    register_map = sensor_register()
    assert register_map.bits == 16
    text = register_map.describe()
    assert text.startswith("CONFIG (16 bits)")
    assert "offset" in text
    assert "signed" in text
