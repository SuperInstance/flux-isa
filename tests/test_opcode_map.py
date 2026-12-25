"""The checked-in opcode map must match what the generator produces."""

import json
import subprocess
import sys
from pathlib import Path

from flux_isa import FluxVM, ISAEncoder

ROOT = Path(__file__).resolve().parent.parent


def test_map_and_doc_are_up_to_date():
    subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "gen_opcode_map.py"), "--check"], check=True)


def test_halt_numbers_and_the_c_nop():
    data = json.loads((ROOT / "opcode-map.json").read_text())
    rows = {r["mnemonic"]: r["numbers"] for r in data["mnemonics"]}
    assert rows["HALT"] == {"python": 0x70, "std": 0x43, "edge": 0x54, "c": 0x24, "mini": 0xF0}
    assert rows["NOP"]["c"] == 0x70


def test_vm_runs_it_flag_matches_the_stepper():
    data = json.loads((ROOT / "opcode-map.json").read_text())
    runs = {r["mnemonic"] for r in data["mnemonics"] if r.get("python_vm_runs_it")}
    assert {"HALT", "IADD", "JMP", "CMP"} <= runs
    assert not {"JEQ", "JLT", "FADD"} & runs
    vm = FluxVM()
    vm.load(ISAEncoder.encode(0x32, 0, 4, 0))  # JEQ is not implemented: no jump
    vm.run()
    assert vm.pc == 4
