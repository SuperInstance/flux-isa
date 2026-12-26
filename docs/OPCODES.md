# FLUX opcode numbers

Five programs call themselves FLUX. They number their instructions differently.
This page records what each one does today. It does not renumber anything.
Which table wins is the owner's decision.

| Short name | Repository |
|---|---|
| python | flux-isa (this one, `flux_isa.json`) |
| std | flux-isa-std |
| edge | flux-isa-edge |
| c | flux-isa-c |
| mini | flux-isa-mini |

The short version:

- No two versions agree on HALT. Python's HALT is NOP in C. So a list of
  Python opcode numbers, read with the C table, does not stop there.
- No number for HALT is safe in all five.
- Python has no ASSERT, CHECK, VALIDATE or REJECT at all.
- Renumbering alone would not be enough. Some shared names behave differently.

[Jump to the options](#options-for-unification).

A program can now say which version it is for: see [the envelope](ENVELOPE.md).
It renumbers nothing. It is option 1 below, with a length and a CRC added.
Bare programs still load where they did before; only `open` insists on the
envelope.

<!-- generated: begin (tools/gen_opcode_map.py) -->
## Dangerous collisions

### Each version's HALT, read by the others

| HALT of | means in python | means in std | means in edge | means in c | means in mini |
|---|---|---|---|---|---|
| python `0x70` | HALT | PRINT | SYNC | NOP | (unassigned) |
| std `0x43` | STOREB | HALT | CLAMP | PROMOTE | (unassigned) |
| edge `0x54` | RECEIVE | (unassigned) | HALT | (unassigned) | (unassigned) |
| c `0x24` | SHL | SHL | GT | HALT | (unassigned) |
| mini `0xF0` | CONTRACT | (unassigned) | (unassigned) | (unassigned) | HALT |

### One side is a stop or a safety check (17 numbers)

| Number | python | std | edge | c | mini |
|---|---|---|---|---|---|
| 0x10 | FADD | ADD | ADD | ASSERT | EQ |
| 0x11 | FSUB | SUB | SUB | CHECK | LT |
| 0x12 | FMUL | MUL | MUL | VALIDATE | GT |
| 0x13 | FDIV | DIV | DIV | REJECT | LE |
| 0x20 | AND | AND | EQ | JMP | ASSERT |
| 0x21 | OR | OR | NE | BRANCH | CHECK |
| 0x22 | XOR | NOT | LT | CALL | VALIDATE |
| 0x23 | NOT | XOR | LE | RET | REJECT |
| 0x24 | SHL | SHL | GT | HALT | - |
| 0x40 | LOAD | JMP | VALIDATE | SNAP | SNAP |
| 0x41 | STORE | CALL | ASSERT | QUANTIZE | QUANTIZE |
| 0x43 | STOREB | HALT | CLAMP | PROMOTE | - |
| 0x54 | RECEIVE | - | HALT | - | - |
| 0x60 | CLONE | ASSERT | INPUT | EQ | - |
| 0x61 | ROLLBACK | CHECK | OUTPUT | NE | - |
| 0x70 | HALT | PRINT | SYNC | NOP | - |
| 0xF0 | CONTRACT | - | - | - | HALT |

### One side is control flow or NOP (13 numbers)

| Number | python | std | edge | c | mini |
|---|---|---|---|---|---|
| 0x30 | JZ | EQ | AND | LOAD | LOAD |
| 0x31 | JNZ | NE | OR | STORE | PUSH |
| 0x32 | JEQ | LT | NOT | PUSH | POP |
| 0x33 | JNE | GT | - | POP | - |
| 0x34 | JLT | LE | - | SWAP | - |
| 0x35 | JGT | GE | - | - | - |
| 0x42 | LOADB | RET | TOLERANCE | CAST | - |
| 0x44 | LOADH | NOP | - | - | - |
| 0x50 | TELL | LOAD | JMP | AND | - |
| 0x51 | ASK | STORE | JUMP_IF | OR | - |
| 0x52 | DELEGATE | LOADCONST | CALL | NOT | - |
| 0x53 | BROADCAST | - | RET | XOR | - |
| 0xFF | FULL_INTELLIGENCE | - | - | - | NOP |

Another 18 numbers differ in less dangerous ways. All 48 are under `collisions` in [`opcode-map.json`](../opcode-map.json).

## How much any two versions agree

| Pair | Mnemonics in both | Same number |
|---|---|---|
| python and std | 13 | 3 |
| python and edge | 11 | 1 |
| python and c | 13 | 0 |
| python and mini | 3 | 0 |
| std and edge | 27 | 10 |
| std and c | 27 | 0 |
| std and mini | 17 | 0 |
| edge and c | 26 | 0 |
| edge and mini | 17 | 0 |
| c and mini | 21 | 8 |

## Formats

| Version | Opcodes | Header | Instruction | Bytes | Unknown opcode |
|---|---|---|---|---|---|
| python | 153 | none | `[opcode:u8][a:u8][b:u8][c:u8]` | 4 | decodes as UNK_xx; the reference VM skips it |
| std | 37 | bytes 'FLUX', version:u16 (=1), count:u32 | `[opcode:u8][n:u8][n x f64]` | 2 + 8n | decode error |
| edge | 34 | none | `[opcode:u8][has_operand:u8][f64 if has_operand]` | 2 or 10 | decode fails |
| c | 37 | bytes 'XULF' (u32 0x464C5558, little-endian), major:u16, minor:u16, count:u32 | `[opcode:u8][n:u8, max 4][flags:u8][reserved:u8][n x f64][label:32]` | 36 + 8n | execute returns -5 |
| mini | 21 | bytes 'FL', count:u16 | `[opcode:u8][pad:u8][f64][f64][reserved:4][flags:u16]` | 24 | not part of the instruction type |

## Mnemonics found in two or more versions (35)

| Mnemonic | python | std | edge | c | mini |
|---|---|---|---|---|---|
| ADD | - | 0x10 | 0x10 | 0x01 | 0x01 |
| AND | 0x20 | 0x20 | 0x30 | 0x50 | - |
| ASSERT | - | 0x60 | 0x41 | 0x10 | 0x20 |
| CALL | 0x3B | 0x41 | 0x52 | 0x22 | - |
| CHECK | - | 0x61 | - | 0x11 | 0x21 |
| DIV | - | 0x13 | 0x13 | 0x04 | 0x04 |
| DUP | - | 0x03 | 0x03 | - | - |
| EQ | - | 0x30 | 0x20 | 0x60 | 0x10 |
| GE | - | 0x35 | 0x25 | 0x65 (GTE) | 0x14 (GTE) |
| GT | - | 0x33 | 0x24 | 0x63 | 0x12 |
| HALT | 0x70 | 0x43 | 0x54 | 0x24 | 0xF0 |
| JMP | 0x3A | 0x40 | 0x50 (JUMP) | 0x20 (JUMP) | - |
| LE | - | 0x34 | 0x23 | 0x64 (LTE) | 0x13 (LTE) |
| LOAD | 0x40 | 0x50 | 0x05 | 0x30 | 0x30 |
| LT | - | 0x32 | 0x22 | 0x62 | 0x11 |
| MOD | - | 0x14 | 0x14 | 0x05 | 0x05 |
| MUL | - | 0x12 | 0x12 | 0x03 | 0x03 |
| NE | - | 0x31 | 0x21 | 0x61 (NEQ) | - |
| NEG | - | 0x15 (NEGATE) | 0x15 | - | - |
| NOP | 0x00 | 0x44 | 0x00 | 0x70 | 0xFF |
| NOT | 0x23 | 0x22 | 0x32 | 0x52 | - |
| OR | 0x21 | 0x21 | 0x31 | 0x51 | - |
| POP | - | 0x02 | 0x02 | 0x33 | 0x32 |
| PUSH | - | 0x01 | 0x01 | 0x32 | 0x31 |
| QUANTIZE | - | - | - | 0x41 | 0x41 |
| REJECT | - | - | - | 0x13 | 0x23 |
| RET | 0x3C | 0x42 | 0x53 | 0x23 (RETURN) | - |
| SHL | 0x24 | 0x24 | - | - | - |
| SNAP | - | - | - | 0x40 | 0x40 |
| STORE | 0x41 | 0x51 | 0x06 | 0x31 | - |
| SUB | - | 0x11 | 0x11 | 0x02 | 0x02 |
| SWAP | 0x06 | 0x04 | 0x04 | 0x34 | - |
| TRACE | 0x75 | - | - | 0x72 | - |
| VALIDATE | - | - | 0x40 | 0x12 | 0x22 |
| XOR | 0x22 | 0x23 | - | 0x53 | - |

## Mnemonics found in only one version (155)

| Mnemonic | python | std | edge | c | mini |
|---|---|---|---|---|---|
| ABORT | 0x64 | - | - | - | - |
| ABS | - | 0x16 | - | - | - |
| ADJOIN | 0xFC | - | - | - | - |
| AGENT_BIND | 0xA4 | - | - | - | - |
| AGENT_CAP | 0xA2 | - | - | - | - |
| AGENT_LIST | 0xA1 | - | - | - | - |
| AGENT_SELF | 0xA0 | - | - | - | - |
| AGENT_STATE | 0xA3 | - | - | - | - |
| AGENT_UNBIND | 0xA5 | - | - | - | - |
| ASK | 0x51 | - | - | - | - |
| BRANCH | - | - | - | 0x21 | - |
| BREAK | 0x74 | - | - | - | - |
| BROADCAST | 0x53 | - | - | - | - |
| CALLR | 0x3D | - | - | - | - |
| CAST | - | - | - | 0x42 | - |
| CEIL | 0x1A | - | - | - | - |
| CLAMP | - | - | 0x43 | - | - |
| CLONE | 0x60 | - | - | - | - |
| CLZ | 0x29 | - | - | - | - |
| CMP | 0x2D | - | - | - | - |
| CMPU | 0x2E | - | - | - | - |
| COMMIT | 0x63 | - | - | - | - |
| CONSENSUS | 0xFA | - | - | - | - |
| CONTRACT | 0xF0 | - | - | - | - |
| DEBUG | - | - | - | 0x71 | - |
| DEC | 0x0F | - | - | - | - |
| DELEGATE | 0x52 | - | - | - | - |
| DEPTH | - | 0x07 | - | - | - |
| DUMP | - | - | - | 0x73 | - |
| EMIT | - | 0x71 | - | - | - |
| FABS | 0x16 | - | - | - | - |
| FADD | 0x10 | - | - | - | - |
| FCMP | 0x2F | - | - | - | - |
| FDIV | 0x13 | - | - | - | - |
| FILTER | 0xF6 | - | - | - | - |
| FLOOR | 0x19 | - | - | - | - |
| FMAX | 0x18 | - | - | - | - |
| FMIN | 0x17 | - | - | - | - |
| FMOV | 0x04 | - | - | - | - |
| FMOVI | 0x05 | - | - | - | - |
| FMUL | 0x12 | - | - | - | - |
| FNEG | 0x14 | - | - | - | - |
| FORGET | 0xFE | - | - | - | - |
| FSQRT | 0x15 | - | - | - | - |
| FSUB | 0x11 | - | - | - | - |
| FTOI | 0x1D | - | - | - | - |
| FULL_INTELLIGENCE | 0xFF | - | - | - | - |
| GETPID | 0x84 | - | - | - | - |
| GETTIME | 0x85 | - | - | - | - |
| GPU_KERNEL | 0xE2 | - | - | - | - |
| GPU_LOAD | 0xE0 | - | - | - | - |
| GPU_STORE | 0xE1 | - | - | - | - |
| GPU_SYNC | 0xE3 | - | - | - | - |
| GRADIENT | 0xF2 | - | - | - | - |
| HASH | 0x87 | - | - | - | - |
| IADD | 0x08 | - | - | - | - |
| IDIV | 0x0B | - | - | - | - |
| IMOD | 0x0C | - | - | - | - |
| IMUL | 0x0A | - | - | - | - |
| INC | 0x0E | - | - | - | - |
| INEG | 0x0D | - | - | - | - |
| INPUT | - | - | 0x60 | - | - |
| ISUB | 0x09 | - | - | - | - |
| ITOF | 0x1C | - | - | - | - |
| JEQ | 0x32 | - | - | - | - |
| JGE | 0x37 | - | - | - | - |
| JGT | 0x35 | - | - | - | - |
| JGTU | 0x39 | - | - | - | - |
| JLE | 0x36 | - | - | - | - |
| JLT | 0x34 | - | - | - | - |
| JLTU | 0x38 | - | - | - | - |
| JNE | 0x33 | - | - | - | - |
| JNZ | 0x31 | - | - | - | - |
| JSON_PARSE | 0xC6 | - | - | - | - |
| JSON_STRINGIFY | 0xC7 | - | - | - | - |
| JUMP_IF | - | - | 0x51 | - | - |
| JZ | 0x30 | - | - | - | - |
| KILL | 0x57 | - | - | - | - |
| LOADB | 0x42 | - | - | - | - |
| LOADCONST | - | 0x52 | - | - | - |
| LOADH | 0x44 | - | - | - | - |
| LOADI | 0x46 | - | - | - | - |
| LOCK | 0x65 | - | - | - | - |
| MEMCPY | 0x47 | - | - | - | - |
| MEMSET | 0x48 | - | - | - | - |
| MOV | 0x01 | - | - | - | - |
| MOVI | 0x02, 0x2B | - | - | - | - |
| MOVI32 | 0x03, 0x2C | - | - | - | - |
| NN_CLASSIFY | 0xD4 | - | - | - | - |
| NN_EMBED | 0xD2 | - | - | - | - |
| NN_INFER | 0xD1 | - | - | - | - |
| NN_LOAD | 0xD0 | - | - | - | - |
| NN_SIMILARITY | 0xD3 | - | - | - | - |
| OUTPUT | - | - | 0x61 | - | - |
| OVER | - | 0x05 | - | - | - |
| PANIC | 0x76 | - | - | - | - |
| PEEK | 0x62 | - | - | - | - |
| PLATO_JOIN | 0xB3 | - | - | - | - |
| PLATO_LEAVE | 0xB4 | - | - | - | - |
| PLATO_READ | 0xB0 | - | - | - | - |
| PLATO_SEARCH | 0xB2 | - | - | - | - |
| PLATO_STATUS | 0xB5 | - | - | - | - |
| PLATO_WRITE | 0xB1 | - | - | - | - |
| POPCNT | 0x2A | - | - | - | - |
| PRINT | - | 0x70 | - | - | - |
| PROMOTE | - | - | - | 0x43 | - |
| RANDOM | 0x86 | - | - | - | - |
| RECALL | 0xF8 | - | - | - | - |
| RECEIVE | 0x54 | - | - | - | - |
| RECENCY_DOT | 0xF5 | - | - | - | - |
| RECONCILE | 0xFD | - | - | - | - |
| REPLY | 0x55 | - | - | - | - |
| ROL | 0x27 | - | - | - | - |
| ROLLBACK | 0x61 | - | - | - | - |
| ROR | 0x28 | - | - | - | - |
| ROT | - | 0x06 | - | - | - |
| ROUND | 0x1B | - | - | - | - |
| SAR | 0x26 | - | - | - | - |
| SHATTER | 0xF7 | - | - | - | - |
| SHR | 0x25 | - | - | - | - |
| SLEEP | 0x72 | - | - | - | - |
| SPAWN | 0x56 | - | - | - | - |
| SPLINE | 0xF1 | - | - | - | - |
| STOREB | 0x43 | - | - | - | - |
| STOREH | 0x45 | - | - | - | - |
| STR_CAT | 0xC2 | - | - | - | - |
| STR_CMP | 0xC1 | - | - | - | - |
| STR_FIND | 0xC4 | - | - | - | - |
| STR_LEN | 0xC0 | - | - | - | - |
| STR_SPLIT | 0xC5 | - | - | - | - |
| STR_SUB | 0xC3 | - | - | - | - |
| SYNC | - | - | 0x70 | - | - |
| SYSCALL | 0x80 | - | - | - | - |
| SYSCALL1 | 0x81 | - | - | - | - |
| SYSCALL2 | 0x82 | - | - | - | - |
| SYSCALL3 | 0x83 | - | - | - | - |
| TELEPHONE | 0xF9 | - | - | - | - |
| TELL | 0x50 | - | - | - | - |
| TOLERANCE | - | - | 0x42 | - | - |
| UNLOCK | 0x66 | - | - | - | - |
| VEC_ADD | 0x90 | - | - | - | - |
| VEC_DOT | 0x93 | - | - | - | - |
| VEC_LEN | 0x94 | - | - | - | - |
| VEC_LOAD | 0x97 | - | - | - | - |
| VEC_MUL | 0x92 | - | - | - | - |
| VEC_NORM | 0x95 | - | - | - | - |
| VEC_SCALE | 0x96 | - | - | - | - |
| VEC_STORE | 0x98 | - | - | - | - |
| VEC_SUB | 0x91 | - | - | - | - |
| WAIT | 0x73 | - | - | - | - |
| WCONTRACT | 0xF3 | - | - | - | - |
| WGRADIENT | 0xF4 | - | - | - | - |
| WITNESS | 0xFB | - | - | - | - |
| YIELD | 0x71 | - | - | - | - |
| ZERO | 0x07 | - | - | - | - |

## Sources

| Version | Repository | Commit |
|---|---|---|
| python | SuperInstance/flux-isa | this repository |
| std | SuperInstance/flux-isa-std | ec4c000e1a2f47b765cd006eb5c8dc96ff2d8c83 |
| edge | SuperInstance/flux-isa-edge | 4632de12f0b62fcddc5081aa5d81f65b7eeb1707 |
| c | SuperInstance/flux-isa-c | 5cd514dac6d2ca93c2208e6c1c8942a112ccdfac |
| mini | SuperInstance/flux-isa-mini | 76b0defa82d1e9d2234a4084102e9269214fae49 |
<!-- generated: end -->

## What can go wrong today

Whole files mostly do not cross over, because the containers differ. std, c and
mini each start with their own header. That protection is partly luck:

- **python and edge have no header.** Each reads raw bytes, so each will try to
  read the other's file. Python's HALT, `70 00 00 00`, reads in edge as SYNC
  then NOP. The program does not stop there.
- A std file starts with `FLUX`. mini only checks the first two bytes, `FL`. It
  then reads `UX` as a count of 22613 instructions. A short file is rejected for
  its length, not for being the wrong format.

The bigger risk is anything that carries opcode numbers without a header: a
hand-written table, a compiler with one VM's constants, a JSON instruction list.

The python reference VM makes this worse. It skips any opcode it does not run.
It runs only part of the table (`python_vm_runs_it` in the map). A foreign HALT
is skipped in silence.

The reading above comes from the source code. The five VMs were not run against
each other.

## Same name, different behaviour

Matching numbers would not make these agree.

| Name | std | edge | c | mini | python |
|---|---|---|---|---|---|
| ASSERT | pops; zero stops with an error | pops; zero stops with an error | looks; zero is recorded, run goes on | pops; zero stops with an error | none |
| CHECK | pops; zero stops with an error | none | looks; zero is recorded | looks; zero is recorded | none |
| VALIDATE | none | pops value, min, max; pushes 1 or 0 | looks; limits are in the instruction | pops value, min, max; pushes 1 or 0 | none |
| REJECT | none | none | looks; fails if the top is not zero | always marks the run failed | none |
| LOAD | address from the stack | address from the operand | register from the operand | pushes the operand itself | register machine, address in a register |
| SNAP | none | none | copies the top to the output | rounds the top | none |
| AND, OR | logical | logical | logical | none | bitwise |

Jump targets differ too. std, edge and c count instructions. python counts bytes
from the next instruction.

## Options for unification

### 1. Label programs: a dialect byte that every loader checks

One shared header in front of every program, for example
`'F' 'L' 'X' 'D'`, dialect (u8), format version (u8), two zero bytes. Each
loader refuses a program whose dialect is not its own.

- Good: no number changes. Small change in each of five loaders. A wrong file
  fails loudly instead of running wrongly.
- Bad: it does not make any program portable. It breaks existing files, or else
  loaders must still accept unlabelled ones, which keeps the hole open. It does
  nothing for numbers passed around outside a file.

### 2. Adopt one table

Every version renumbers to the same table.

- Good: the only option that ends the problem for good.
- Bad: every existing program and binary breaks once. Behaviour in the table
  above must be settled too.
- python is a register machine with 4-byte instructions. It has no ASSERT,
  CHECK, VALIDATE, REJECT or PUSH, so its table cannot serve the stack VMs as it
  is.
- Among the four stack VMs there is no obvious winner. The closest pair is std
  and edge, and they still disagree on most shared names. c and mini are the
  next closest. See the agreement table above.

### 3. A translator

A tool that rewrites a program from one dialect to another by name, and refuses
when the target has no matching instruction.

- Good: no VM changes. Old files stay usable.
- Bad: it must be told the source dialect, so it needs option 1 or an honest
  human. It must handle jump targets, operand layouts and the behaviour
  differences, not just numbers. Many programs will be refused. Twenty
  directions exist between five versions.

### Recommendation

1. Do option 1 now. Refuse unlabelled programs, with an explicit flag for old
   files.
2. Treat python as its own register-machine dialect.
3. For the four stack VMs, choose one table and one set of behaviours (option 2),
   one VM at a time, using the dialect byte to tell old from new.
4. Write a translator only if there turn out to be old files worth keeping.

Also: make the python VM stop with an error on an opcode it does not run.

## Could flux-isa-authority own the table?

It could hold the file. It should not be left to choose the numbers.

What it arbitrates today: conflicts between opcode tables that a caller registers
with it. Its text names `flux-runtime` (Python), a Go VM and a TypeScript VM, not
the five versions here. It reports three things: one number with two names, one
name with two numbers, and format differences. It keeps decisions in memory and
ships no table of its own.

Its engine was run on these five tables:

- It finds the collisions: 48 numbers with more than one name and 30 names with
  more than one number.
- Each name is settled on its own. With registration order python, std, edge, c,
  mini, two numbers end up with two names each (0x13 DIV and REJECT, 0x30 EQ and
  LOAD).
- HALT is a five-way tie. Registering in the reverse order moves HALT from 0x70
  to 0xF0.

So its output is not a usable table. To own the table it would need: the agreed
table checked in as a file, a rule that no number is used twice, and a CI check
in each VM repository against that file. Until a table is agreed, this map can
stay here.
