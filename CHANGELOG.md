# Changelog

## 1.1.0

- Add `seal` and `open_sealed`: an envelope that says which FLUX version a program is for. See `docs/ENVELOPE.md`. A sealed program for another version is refused.
- Add `test-vectors/envelope.json`, shared by the five versions.

## 1.0.1

- Add `opcode-map.json`, `docs/OPCODES.md` and the script that builds them.
- Fix: `ISADecoder()` now loads `flux_isa.json`. It used to report every opcode as unknown.
- Fix: the disassembler prints `Ra` and `Rb` operands as registers.
- Fix: disassembling `0x83` and `0xF0`-`0xFF` no longer fails.
- Fix: a word `LOAD` or `STORE` past the end of memory raises `IndexError`. A `STORE` there used to grow the memory.
- Fix: the `flux_isa` command now runs the demo. Its entry point did not exist.
- Add tests. CI now fails when they fail.
- README corrected to match the code.
