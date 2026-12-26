"""The envelope (docs/ENVELOPE.md), against the vectors shared by the five FLUX versions."""

import json
import random
import zlib
from pathlib import Path

import pytest

from flux_isa import EnvelopeError, FluxVM, ISAEncoder, open_sealed, seal

ROOT = Path(__file__).resolve().parent.parent
VECTORS = json.loads((ROOT / "test-vectors" / "envelope.json").read_text())
SEALED = {p["reader"]: bytes.fromhex(p["hex"]) for p in VECTORS["programs"]}

# Push two numbers, add, halt.
PROGRAM = (ISAEncoder.movi(0, 2) + ISAEncoder.movi(1, 3)
           + ISAEncoder.iadd(2, 0, 1) + ISAEncoder.halt())


def test_seals_to_exactly_the_vector_and_opens_again():
    assert seal(PROGRAM) == SEALED["python"]
    assert open_sealed(SEALED["python"]) == PROGRAM
    vm = FluxVM()
    vm.load(open_sealed(SEALED["python"]))
    vm.run()
    assert vm.registers[2] == 5


@pytest.mark.parametrize("name, number", [("std", 2), ("edge", 3), ("c", 4), ("mini", 5)])
def test_refuses_another_version_and_says_which(name, number):
    with pytest.raises(EnvelopeError, match=rf"dialect {number} \({name}\)"):
        open_sealed(SEALED[name])


WHY = {"magic": "not a FLUX envelope", "version": "version 2", "dialect": "dialect",
       "reserved": "zero", "too_short": "length", "too_long": "length", "crc": "CRC"}


def test_refuses_every_damaged_vector():
    for d in VECTORS["damaged"]:
        with pytest.raises(EnvelopeError) as err:
            open_sealed(bytes.fromhex(d["hex"]))
        if d["reader"] == "python":
            assert WHY[d["why"]] in str(err.value), d["why"]


def test_refuses_every_single_bit_flip():
    good = SEALED["python"]
    for bit in range(len(good) * 8):
        bad = bytearray(good)
        bad[bit // 8] ^= 1 << (bit % 8)
        with pytest.raises(EnvelopeError):
            open_sealed(bytes(bad))


def test_refuses_every_shorter_prefix_and_never_the_bare_form():
    good = SEALED["python"]
    for n in range(len(good)):
        with pytest.raises(EnvelopeError):
            open_sealed(good[:n])
    with pytest.raises(EnvelopeError):
        open_sealed(PROGRAM)


def test_random_bytes_only_ever_raise_envelope_error():
    rng = random.Random(1)
    head = SEALED["python"][:8]
    for i in range(20_000):
        junk = bytes(rng.getrandbits(8) for _ in range(rng.randrange(48)))
        if i % 2:
            junk = head[:rng.randrange(9)] + junk
        with pytest.raises(EnvelopeError):
            open_sealed(junk)


def test_random_programs_round_trip():
    rng = random.Random(2)
    for _ in range(2000):
        program = bytes(rng.getrandbits(8) for _ in range(4 * rng.randrange(20)))
        assert open_sealed(seal(program)) == program


def test_a_partial_instruction_is_not_a_program():
    with pytest.raises(ValueError):
        seal(PROGRAM[:-1])
    # The same, sealed correctly by someone else.
    mid = bytes([1, 1, 0, 0]) + (3).to_bytes(4, "little")
    sealed = b"\x89FLX" + mid + zlib.crc32(mid + b"abc").to_bytes(4, "little") + b"abc"
    with pytest.raises(EnvelopeError, match="4-byte"):
        open_sealed(sealed)
