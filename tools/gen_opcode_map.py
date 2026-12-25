#!/usr/bin/env python3
"""Build opcode-map.json and the tables in docs/OPCODES.md from the five sources.

    python3 tools/gen_opcode_map.py          # rewrite both files
    python3 tools/gen_opcode_map.py --check  # exit 1 if either is out of date

The Python table is read from flux_isa.json in this repository. The other four
are read from snapshots in tools/opcode_sources/, pinned by MANIFEST.json.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "tools" / "opcode_sources"
VERSIONS = ["python", "std", "edge", "c", "mini"]

# Spelling differences only. Names that merely do similar work (IADD and ADD,
# MOVI and PUSH) stay on separate rows.
SPELLINGS = {
    "JUMP": "JMP",
    "RETURN": "RET",
    "NEQ": "NE",
    "LTE": "LE",
    "GTE": "GE",
    "NEGATE": "NEG",
}

STOPS_AND_CHECKS = {"HALT", "ASSERT", "CHECK", "VALIDATE", "REJECT"}
CONTROL = {"JMP", "JUMPIF", "JUMP_IF", "BRANCH", "CALL", "CALLR", "RET", "NOP",
           "JZ", "JNZ", "JEQ", "JNE", "JLT", "JGT", "JLE", "JGE", "JLTU", "JGTU"}

FORMATS = {
    "python": {
        "header": "none",
        "instruction": "[opcode:u8][a:u8][b:u8][c:u8]",
        "size_bytes": "4",
        "unknown_opcode": "decodes as UNK_xx; the reference VM skips it",
    },
    "std": {
        "header": "bytes 'FLUX', version:u16 (=1), count:u32",
        "instruction": "[opcode:u8][n:u8][n x f64]",
        "size_bytes": "2 + 8n",
        "unknown_opcode": "decode error",
    },
    "edge": {
        "header": "none",
        "instruction": "[opcode:u8][has_operand:u8][f64 if has_operand]",
        "size_bytes": "2 or 10",
        "unknown_opcode": "decode fails",
    },
    "c": {
        "header": "bytes 'XULF' (u32 0x464C5558, little-endian), major:u16, minor:u16, count:u32",
        "instruction": "[opcode:u8][n:u8, max 4][flags:u8][reserved:u8][n x f64][label:32]",
        "size_bytes": "36 + 8n",
        "unknown_opcode": "execute returns -5",
    },
    "mini": {
        "header": "bytes 'FL', count:u16",
        "instruction": "[opcode:u8][pad:u8][f64][f64][reserved:4][flags:u16]",
        "size_bytes": "24",
        "unknown_opcode": "not part of the instruction type",
    },
}

# If a snapshot is refreshed and one of these lines is gone, FORMATS is stale.
FORMAT_EVIDENCE = {
    ("std", "src/bytecode.rs"): [r"\[0x46, 0x4C, 0x55, 0x58\]", r"FLUX_VERSION: u16 = 1"],
    ("std", "src/instruction.rs"): [r"vec!\[self\.opcode\.to_byte\(\), self\.operands\.len\(\) as u8\]"],
    ("edge", "src/instruction.rs"): [r"let mut out = vec!\[self\.opcode\.byte\(\)\];", r"out\.push\(1\);"],
    ("c", "src/bytecode.c"): [r"FLUX_MAGIC\s+0x464C5558u", r"write_u8\(&p, end, 0\); /\* reserved \*/"],
    ("c", "include/flux.h"): [r"FLUX_MAX_OPERANDS\s+4", r"FLUX_LABEL_SIZE\s+32"],
    ("mini", "src/instruction.rs"): [r"FLUX_INSTRUCTION_SIZE: usize = 24"],
    ("mini", "src/encode.rs"): [r"\[0x46, 0x4C\]"],
}


def read_snapshots():
    manifest = json.loads((SOURCES / "MANIFEST.json").read_text())
    texts = {}
    for version, info in manifest.items():
        for name, digest in info["files"].items():
            data = (SOURCES / version / name).read_bytes()
            if hashlib.sha256(data).hexdigest() != digest:
                sys.exit(f"{version}/{name} does not match MANIFEST.json")
            texts[version, name] = data.decode("utf-8")
    for key, patterns in FORMAT_EVIDENCE.items():
        for pattern in patterns:
            if not re.search(pattern, texts[key]):
                sys.exit(f"{key}: format evidence {pattern!r} not found")
    return manifest, texts


def pairs(pattern, text):
    return re.findall(pattern, text, re.MULTILINE)


def rust_match_table(text, prefix):
    """Tables written as `0x01 => Some(X::Push)` plus `X::Push => write!(f, "PUSH")`."""
    numbers = pairs(rf"(0x[0-9A-F]{{2}}) => Some\({prefix}::(\w+)\)", text)
    names = dict(pairs(rf'{prefix}::(\w+)\s+=> (?:write!\(f, )?"(\w+)"', text))
    return [(int(n, 16), names[variant]) for n, variant in numbers]


def read_tables(texts):
    spec = json.loads((ROOT / "flux_isa.json").read_text(encoding="utf-8"))["opcodes"]
    tables = {
        "python": [(int(k, 16), v["mnemonic"]) for k, v in spec.items()
                   if v.get("category") != "reserved"],
        "std": rust_match_table(texts["std", "src/opcode.rs"], "Self"),
        "edge": rust_match_table(texts["edge", "src/opcode.rs"], "OpCode"),
        "c": [(int(n, 16), name) for name, n in
              pairs(r"^\s*FLUX_(\w+)\s*=\s*(0x[0-9A-F]{2})", texts["c", "include/flux.h"])],
        "mini": [(int(n, 16), name.upper()) for name, n in
                 pairs(r"^\s*(\w+)\s*=\s*(0x[0-9A-F]{2}),", texts["mini", "src/opcode.rs"])],
    }
    for version, table in tables.items():
        if not table or len({n for n, _ in table}) != len(table):
            sys.exit(f"{version}: table is empty or repeats a number")
    return tables, spec


def build():
    manifest, texts = read_snapshots()
    tables, spec = read_tables(texts)
    vm_source = (ROOT / "flux_isa.py").read_text(encoding="utf-8")
    python_runs = {int(n, 16) for n in pairs(r"op == (0x[0-9A-F]{2}):", vm_source)}

    rows = {}
    by_number = {}
    for version in VERSIONS:
        for number, original in sorted(tables[version]):
            name = SPELLINGS.get(original, original)
            row = rows.setdefault(name, {
                "mnemonic": name,
                "numbers": dict.fromkeys(VERSIONS),
                "spellings": {},
                "other_numbers": {},
            })
            if row["numbers"][version] is None:
                row["numbers"][version] = number
            else:
                row["other_numbers"].setdefault(version, []).append(number)
            if original != name:
                row["spellings"][version] = original
            by_number.setdefault(number, {})[version] = name

    for row in rows.values():
        number = row["numbers"]["python"]
        if number is not None:
            row["python_operands"] = spec[f"0x{number:02X}"]["operands"]
            row["python_vm_runs_it"] = number in python_runs

    collisions = []
    for number, meanings in sorted(by_number.items()):
        names = set(meanings.values())
        if len(names) < 2:
            continue
        if names & STOPS_AND_CHECKS:
            severity = "critical"
        elif names & CONTROL:
            severity = "high"
        else:
            severity = "other"
        collisions.append({
            "number": number,
            "hex": f"0x{number:02X}",
            "severity": severity,
            "meanings": {v: meanings.get(v) for v in VERSIONS},
        })

    versions = {}
    for version in VERSIONS:
        if version == "python":
            data = (ROOT / "flux_isa.json").read_bytes()
            source = {"repository": "SuperInstance/flux-isa",
                      "files": {"flux_isa.json": hashlib.sha256(data).hexdigest()}}
        else:
            source = manifest[version]
        versions[version] = {"source": source, "opcode_count": len(tables[version]),
                             **FORMATS[version]}

    agreement = []
    for i, a in enumerate(VERSIONS):
        for b in VERSIONS[i + 1:]:
            shared = [r["numbers"] for r in rows.values()
                      if r["numbers"][a] is not None and r["numbers"][b] is not None]
            agreement.append({"pair": [a, b], "shared_mnemonics": len(shared),
                              "same_number": sum(n[a] == n[b] for n in shared)})

    return {
        "note": "Generated by tools/gen_opcode_map.py. Do not edit. "
                "This records what each version does; it does not choose a winner.",
        "versions": versions,
        "mnemonics": [rows[name] for name in sorted(rows)],
        "collisions": collisions,
        "agreement": agreement,
    }


def cell(number):
    return "-" if number is None else f"0x{number:02X}"


def table(header, lines):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(line) + " |" for line in lines]
    return "\n".join(out)


def render_tables(data):
    rows = {r["mnemonic"]: r for r in data["mnemonics"]}
    meaning = {(v, n): name for name, r in rows.items() for v, n in r["numbers"].items()
               if n is not None}
    out = []

    out.append("## Dangerous collisions\n")
    out.append("### Each version's HALT, read by the others\n")
    lines = []
    for version in VERSIONS:
        number = rows["HALT"]["numbers"][version]
        lines.append([f"{version} `{cell(number)}`"] + [
            meaning.get((other, number), "(unassigned)") for other in VERSIONS])
    out.append(table(["HALT of"] + [f"means in {v}" for v in VERSIONS], lines))

    for severity, title in [
        ("critical", "One side is a stop or a safety check"),
        ("high", "One side is control flow or NOP"),
    ]:
        chosen = [c for c in data["collisions"] if c["severity"] == severity]
        out.append(f"\n### {title} ({len(chosen)} numbers)\n")
        out.append(table(["Number"] + VERSIONS,
                         [[c["hex"]] + [c["meanings"][v] or "-" for v in VERSIONS]
                          for c in chosen]))

    rest = sum(c["severity"] == "other" for c in data["collisions"])
    out.append(f"\nAnother {rest} numbers differ in less dangerous ways. All "
               f"{len(data['collisions'])} are under `collisions` in "
               "[`opcode-map.json`](../opcode-map.json).\n")

    out.append("## How much any two versions agree\n")
    out.append(table(["Pair", "Mnemonics in both", "Same number"], [
        [" and ".join(a["pair"]), str(a["shared_mnemonics"]), str(a["same_number"])]
        for a in data["agreement"]]))
    out.append("\n## Formats\n")
    out.append(table(["Version", "Opcodes", "Header", "Instruction", "Bytes", "Unknown opcode"], [
        [v, str(f["opcode_count"]), f["header"], f"`{f['instruction']}`",
         f["size_bytes"], f["unknown_opcode"]] for v, f in data["versions"].items()]))

    shared = [r for r in data["mnemonics"]
              if sum(n is not None for n in r["numbers"].values()) > 1]
    single = [r for r in data["mnemonics"] if r not in shared]
    for title, group in [("Mnemonics found in two or more versions", shared),
                         ("Mnemonics found in only one version", single)]:
        out.append(f"\n## {title} ({len(group)})\n")
        out.append(table(["Mnemonic"] + VERSIONS, [
            [r["mnemonic"]] + [
                cell(r["numbers"][v])
                + "".join(f", {cell(n)}" for n in r["other_numbers"].get(v, []))
                + (f" ({r['spellings'][v]})" if v in r["spellings"] else "")
                for v in VERSIONS] for r in group]))

    out.append("\n## Sources\n")
    out.append(table(["Version", "Repository", "Commit"], [
        [v, f["source"]["repository"], f["source"].get("commit", "this repository")]
        for v, f in data["versions"].items()]))
    return "\n".join(out) + "\n"


BEGIN = "<!-- generated: begin (tools/gen_opcode_map.py) -->\n"
END = "<!-- generated: end -->\n"


def outputs():
    data = build()
    doc_path = ROOT / "docs" / "OPCODES.md"
    doc = doc_path.read_text(encoding="utf-8")
    head, rest = doc.split(BEGIN)
    _, tail = rest.split(END)
    return {
        ROOT / "opcode-map.json": json.dumps(data, indent=1) + "\n",
        doc_path: head + BEGIN + render_tables(data) + END + tail,
    }


def main():
    stale = []
    for path, text in outputs().items():
        if "--check" in sys.argv:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(text, encoding="utf-8")
    if stale:
        sys.exit("out of date: " + ", ".join(stale))


if __name__ == "__main__":
    main()
