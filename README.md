# flux-isa

**FLUX Instruction Set Architecture** — a Python package providing a 256-slot opcode table with encoder, decoder, disassembler, and reference VM. Part of the [Cocapn Fleet](https://github.com/SuperInstance) constraint enforcement stack.

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

---

## Overview

`flux-isa` defines a FLUX instruction set: a fixed 4-byte register machine. The table in `flux_isa.json` has 256 slots. 153 are assigned, the rest are reserved.

**Other FLUX versions number their instructions differently.** Read [docs/OPCODES.md](docs/OPCODES.md) before moving a program between them.

The package is one module with three layers:

| Layer | Description |
|---|---|
| **`ISAEncoder`** | Packs an opcode and three operand bytes |
| **`ISADecoder`** | Parses and disassembles raw bytecode |
| **`FluxVM`** | Reference VM. It runs part of the table and silently skips the rest |

---

## Installation

From source (the package is not on PyPI):

```bash
git clone https://github.com/SuperInstance/flux-isa.git
cd flux-isa
pip install -e .
```

**Requirements:** Python 3.10+. The code uses only the standard library.

---

## Quick Start

```python
from flux_isa import ISADecoder, ISAEncoder, FluxVM

program = ISAEncoder.movi(0, 40) + ISAEncoder.movi(1, 2) \
    + ISAEncoder.iadd(0, 0, 1) + ISAEncoder.halt()

vm = FluxVM()
vm.load(program)
vm.run()
print(vm.registers[0])  # 42

for line in ISADecoder().disassemble(program):
    print(line)
```

---

## Instruction Set

| Category | Numbers | Examples |
|---|---|---|
| control | `0x00` to `0x76` | `NOP`, `HALT`, `YIELD`, `SLEEP`, `WAIT` |
| data | `0x01` to `0x2C` | `MOV`, `MOVI`, `MOVI32`, `SWAP`, `ZERO` |
| float | `0x04` to `0x1B` | `FMOV`, `FMOVI`, `FADD`, `FSUB`, `FMUL` |
| arithmetic | `0x08` to `0x0F` | `IADD`, `ISUB`, `IMUL`, `IDIV`, `IMOD` |
| convert | `0x1C` to `0x1D` | `ITOF`, `FTOI` |
| bitwise | `0x20` to `0x2A` | `AND`, `OR`, `XOR`, `NOT`, `SHL` |
| compare | `0x2D` to `0x2F` | `CMP`, `CMPU`, `FCMP` |
| branch | `0x30` to `0x3D` | `JZ`, `JNZ`, `JEQ`, `JNE`, `JLT` |
| memory | `0x40` to `0xFE` | `LOAD`, `STORE`, `LOADB`, `STOREB`, `LOADH` |
| a2a | `0x50` to `0x57` | `TELL`, `ASK`, `DELEGATE`, `BROADCAST`, `RECEIVE` |
| speculative | `0x60` to `0x66` | `CLONE`, `ROLLBACK`, `PEEK`, `COMMIT`, `ABORT` |
| system | `0x80` to `0x87` | `SYSCALL`, `SYSCALL1`, `SYSCALL2`, `SYSCALL3`, `GETPID` |
| vector | `0x90` to `0x98` | `VEC_ADD`, `VEC_SUB`, `VEC_MUL`, `VEC_DOT`, `VEC_LEN` |
| agent | `0xA0` to `0xA5` | `AGENT_SELF`, `AGENT_LIST`, `AGENT_CAP`, `AGENT_STATE`, `AGENT_BIND` |
| plato | `0xB0` to `0xB5` | `PLATO_READ`, `PLATO_WRITE`, `PLATO_SEARCH`, `PLATO_JOIN`, `PLATO_LEAVE` |
| string | `0xC0` to `0xC7` | `STR_LEN`, `STR_CMP`, `STR_CAT`, `STR_SUB`, `STR_FIND` |
| ml | `0xD0` to `0xD4` | `NN_LOAD`, `NN_INFER`, `NN_EMBED`, `NN_SIMILARITY`, `NN_CLASSIFY` |
| gpu | `0xE0` to `0xE3` | `GPU_LOAD`, `GPU_STORE`, `GPU_KERNEL`, `GPU_SYNC` |
| compute | `0xF0` to `0xF6` | `CONTRACT`, `SPLINE`, `GRADIENT`, `FILTER` |
| temporal | `0xF3` to `0xF5` | `WCONTRACT`, `WGRADIENT`, `RECENCY_DOT` |
| cooperation | `0xFA` to `0xFD` | `CONSENSUS`, `WITNESS`, `RECONCILE` |
| theory | `0xFC` to `0xFF` | `ADJOIN`, `FULL_INTELLIGENCE` |

The full list is in `flux_isa.json`.

---

## Encoding Format

Every instruction is 4 bytes. A bare program has no file header.

```
[opcode:1][operand_A:1][operand_B:1][operand_C:1]
```

16-bit values use B (low) and C (high). Jump offsets are signed and count bytes from the next instruction. `MOVI32` is listed in the table, but the VM does not run it.

### Envelope

The five FLUX versions use the same numbers for different things. An envelope says which version a program is for:

```python
from flux_isa import seal, open_sealed

open_sealed(seal(program)) == program
```

`open_sealed` raises `EnvelopeError` for another version's program, or a damaged one. It does not take bare programs. Its CRC finds accidents, not attackers. See [docs/ENVELOPE.md](docs/ENVELOPE.md).

---

## Reference VM

The reference VM is deliberately minimal — its purpose is specification, not performance. It has 16 registers, 64 KB of memory and a step limit (`run(max_steps=10000)`).

It does not implement the flag jumps (`JEQ` to `JGTU`), the float, vector or string groups, and most others. An opcode it does not run does nothing. There is no constraint checking.

---

## Role in the Cocapn Fleet

`flux-isa` sits at the foundation of the Cocapn Fleet's enforcement stack:

```
┌─────────────────────────────────┐
│         Fleet Agents            │
├─────────────────────────────────┤
│      Constraint Enforcer        │
├─────────────────────────────────┤
│      PLATO Knowledge Plane      │  ← bridged via PLATO_* ops
├─────────────────────────────────┤
│         flux-isa (this)         │  ← one ISA + reference VM
└─────────────────────────────────┘
```

The other FLUX versions do not yet use this table. See [docs/OPCODES.md](docs/OPCODES.md).

---

## Development

```bash
pip install -e . pytest
pytest
python3 flux_isa.py                  # small demo
python3 tools/gen_opcode_map.py      # rebuild opcode-map.json and docs/OPCODES.md
```

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/my-change`
3. Ensure `pytest` passes and new opcodes include encoder + decoder + VM handler
4. Open a pull request against `main`

New opcode proposals must include: mnemonic, encoding width, semantics prose, and a reference VM implementation.

---

## License

MIT — see [LICENSE](LICENSE).
