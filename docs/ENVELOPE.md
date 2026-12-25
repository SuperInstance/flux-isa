# FLUX envelope, version 1

Five FLUX versions use the same opcode numbers for different things. The envelope goes around a program's existing bytes and says which version they are for. It renumbers nothing.

| Offset | Size | What |
|---|---|---|
| 0 | 4 | `89 46 4C 58` (0x89, then "FLX") |
| 4 | 1 | envelope version: 1 |
| 5 | 1 | dialect: 1 python (flux-isa), 2 std, 3 edge, 4 c, 5 mini |
| 6 | 2 | zero |
| 8 | 4 | length of the payload, little-endian |
| 12 | 4 | CRC-32 (the zlib one: polynomial 0xEDB88320, start and final xor 0xFFFFFFFF) over bytes 4 to 11 and then the payload, little-endian |
| 16 | - | the payload: exactly what this version's `encode` gives |

Reading: refuse when the magic, version or zero bytes are wrong, when the dialect is not one's own (say which it is), when there are fewer or more bytes than the length says, and when the CRC is wrong. Then decode the payload as before.

The CRC finds accidents, not attackers. Someone who wants to deceive can compute it too.

Functions: `seal(program) -> bytes` and `open(bytes) -> program or error`. `encode` and `decode` stay as they are. `open` never falls back to the bare form.

## Notes

- A payload that is not a whole program is refused too: for python, one whose length is not a multiple of 4; elsewhere, one with bytes left over after the last instruction.
- Names: `seal` and `open_sealed` (python), `envelope::seal` and `envelope::open` (std, edge, mini), `flux_envelope_seal` and `flux_envelope_open` (c).
- Shared test vectors: `test-vectors/envelope.json`, the same file in all five repositories.
