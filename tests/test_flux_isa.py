"""Tests for the reference encoder, decoder and stepper."""

import json
import struct
from pathlib import Path

import pytest

import flux_isa
from flux_isa import FluxVM, ISADecoder, ISAEncoder

ROOT = Path(__file__).resolve().parent.parent
SPEC = json.loads((ROOT / "flux_isa.json").read_text())["opcodes"]
E = ISAEncoder


def run(*instructions, max_steps=1000):
    vm = FluxVM()
    vm.load(b"".join(instructions))
    steps = vm.run(max_steps=max_steps)
    return vm, steps


# -- encoder / decoder ------------------------------------------------------

@pytest.mark.parametrize("opcode", range(256))
def test_round_trip_every_opcode(opcode):
    raw = E.encode(opcode, 1, 2, 3)
    assert raw == bytes([opcode, 1, 2, 3])
    ins = ISADecoder().decode(raw)
    assert (ins.opcode, ins.operand_a, ins.operand_b, ins.operand_c) == (opcode, 1, 2, 3)
    assert E.encode(ins.opcode, ins.operand_a, ins.operand_b, ins.operand_c) == raw


@pytest.mark.parametrize("opcode", range(256))
def test_default_decoder_knows_the_spec(opcode):
    ins = ISADecoder().decode(E.encode(opcode))
    assert ins.mnemonic == SPEC[f"0x{opcode:02X}"]["mnemonic"]


@pytest.mark.parametrize("opcode", range(256))
def test_disassemble_every_opcode(opcode):
    (line,) = ISADecoder().disassemble(E.encode(opcode, 1, 2, 3))
    assert SPEC[f"0x{opcode:02X}"]["mnemonic"] in line


@pytest.mark.parametrize("size", [0, 1, 3, 5])
def test_decode_rejects_wrong_size(size):
    with pytest.raises(ValueError):
        ISADecoder().decode(bytes(size))


@pytest.mark.parametrize("offset", [-32768, -8, -4, 0, 4, 32767])
def test_jump_offset_round_trip(offset):
    ins = ISADecoder().decode(E.jmp(offset))
    assert struct.unpack("<h", bytes([ins.operand_b, ins.operand_c]))[0] == offset


def test_helpers_match_spec_numbers():
    numbers = {}
    for key, entry in SPEC.items():
        numbers.setdefault(entry["mnemonic"], int(key, 16))
    assert E.movi(0, 0)[0] == numbers["MOVI"]
    assert E.iadd(0, 0, 0)[0] == numbers["IADD"]
    assert E.isub(0, 0, 0)[0] == numbers["ISUB"]
    assert E.jmp(0)[0] == numbers["JMP"]
    assert E.halt()[0] == numbers["HALT"]
    assert E.tell(0, 0)[0] == numbers["TELL"]
    assert E.plato_write(0, 0)[0] == numbers["PLATO_WRITE"]


def test_package_entry_point_exists():
    assert callable(flux_isa.main)


# -- stepper ----------------------------------------------------------------

def test_halt_stops():
    vm = FluxVM()
    vm.load(E.halt() + E.movi(0, 7))
    assert vm.step() is True
    assert vm.registers[0] == 0
    assert vm.pc == 4


def test_run_stops_at_halt():
    vm, steps = run(E.movi(0, 1), E.halt(), E.movi(0, 2))
    assert (vm.registers[0], steps) == (1, 1)


def test_endless_loop_is_cut_by_max_steps():
    _, steps = run(E.jmp(-4), max_steps=50)
    assert steps == 50


def test_end_of_program_stops():
    _, steps = run(E.encode(0x00))
    assert steps == 1


def test_jmp_forward_skips():
    vm, _ = run(E.jmp(4), E.movi(0, 1), E.movi(1, 2), E.halt())
    assert vm.registers[:2] == [0, 2]


def test_jnz_loop_counts_down():
    vm, _ = run(E.movi(0, 5),
                E.encode(0x0E, 1),            # INC R1
                E.encode(0x0F, 0),            # DEC R0
                E.encode(0x31, 0, 0xF4, 0xFF),  # JNZ R0, -12
                E.halt())
    assert vm.registers[:2] == [0, 5]


@pytest.mark.parametrize("value,skipped", [(0, True), (1, False)])
def test_jz(value, skipped):
    vm, _ = run(E.movi(0, value), E.encode(0x30, 0, 4, 0), E.movi(1, 9), E.halt())
    assert vm.registers[1] == (0 if skipped else 9)


def test_call_and_ret():
    vm, _ = run(E.encode(0x3B, 0, 8, 0), E.halt(), E.movi(0, 3), E.encode(0x3C))
    assert vm.registers[0] == 3
    assert vm.pc == 8


@pytest.mark.parametrize("a,b,z,n", [(5, 5, True, False), (4, 5, False, True), (6, 5, False, False)])
def test_cmp_flags(a, b, z, n):
    vm, _ = run(E.movi(0, a), E.movi(1, b), E.encode(0x2D, 0, 1), E.halt())
    assert (vm.flags["z"], vm.flags["n"]) == (z, n)


def test_arithmetic_wraps_to_32_bits():
    vm, _ = run(E.movi(1, 1), E.isub(0, 2, 1), E.halt())
    assert vm.registers[0] == 0xFFFFFFFF
    assert vm.flags["n"] and not vm.flags["z"]


def test_store_load_at_last_word():
    vm, _ = run(E.movi(1, 0xFFFC), E.movi(0, 0xBEEF),
                E.encode(0x41, 0, 1, 0), E.encode(0x40, 2, 1, 0), E.halt())
    assert vm.registers[2] == 0xBEEF
    assert len(vm.memory) == 65536


@pytest.mark.parametrize("opcode", [0x40, 0x41])
@pytest.mark.parametrize("address", [0xFFFD, 0xFFFE, 0xFFFF])
def test_memory_access_past_the_end_is_rejected(opcode, address):
    vm = FluxVM()
    vm.load(E.movi(1, address) + E.encode(opcode, 0, 1, 0))
    with pytest.raises(IndexError):
        vm.run()
    assert len(vm.memory) == 65536


def test_register_out_of_range_is_rejected():
    with pytest.raises(IndexError):
        run(E.movi(16, 1))


def test_truncated_instruction_is_rejected():
    vm = FluxVM()
    vm.load(b"\x00\x00")
    with pytest.raises(ValueError):
        vm.run()


def test_disassembler_names_source_registers():
    (line,) = ISADecoder().disassemble(E.iadd(1, 2, 3))
    assert line.endswith("R1, R2, R3")
