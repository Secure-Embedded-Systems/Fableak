#!/usr/bin/env python3
# Description: Rewrite the AES SDF into CVC-compatible cell arcs
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import argparse, json, re
from pathlib import Path

CELL_START_RE = re.compile(r"^  \(CELL\s*$")
INSTANCE_RE = re.compile(r"\(INSTANCE\s*([^\)]*)\)")
IOPATH_RE = re.compile(r"^(\s*)\(IOPATH\s+(\S+)\s+(\S+)\s+(.*)\)\s*$")

PORTS = {
    "BUFG": {"I", "O"}, "IBUF": {"I", "O"}, "OBUF": {"I", "O"}, "INV": {"I", "O"},
    "MUXF7": {"I0", "I1", "S", "O"}, "MUXF8": {"I0", "I1", "S", "O"},
    "FDRE": {"C", "CE", "D", "R", "Q"}, "FDSE": {"C", "CE", "D", "S", "Q"},
    "CARRY4": {"CI", "CYINIT", *{f"DI[{i}]" for i in range(4)}, *{f"S[{i}]" for i in range(4)},
               *{f"O[{i}]" for i in range(4)}, *{f"CO[{i}]" for i in range(4)}},
}
for n in range(1, 7):
    PORTS[f"LUT{n}"] = {"O", *{f"I{i}" for i in range(n)}}

PREFIX = "u_aes."


def sdf_unescape(name):
    return (name.replace(r"\$", "$").replace(r"\.", ".").replace(r"\:", ":")
            .replace(r"\[", "[").replace(r"\]", "]").replace(r"\\", "\\"))


def sdf_escape(name):
    out = []
    for ch in name:
        if ch in "$:[]":
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "".join(out)


def iter_cell_blocks(text):
    lines = text.splitlines()
    start = None
    for idx, line in enumerate(lines):
        if CELL_START_RE.match(line):
            if start is not None:
                yield lines[start:idx]
            start = idx
    if start is not None:
        yield lines[start:]


def module_cells(path, module):
    return json.loads(Path(path).read_text())["modules"][module]["cells"]


INST_RE = re.compile(r"^  ([A-Z][A-Za-z0-9_]*)(?: #\(.*?\))? +(\S+) \(", re.S | re.M)


def verilog_cells(path):
    txt = Path(path).read_text()
    out = {}
    for m in INST_RE.finditer(txt):
        typ, name = m.group(1), m.group(2)
        if name.startswith("\\"):
            name = name[1:]
        out[name] = typ
    return out


def mapped_port(attrs, port):
    return attrs.get(f"X_ORIG_PORT_{port}", port)


def convert_block(block, routed_cells, sim_cells, stats):
    text = "\n".join(block)
    inst_m = INSTANCE_RE.search(text)
    if not inst_m:
        return None
    sdf_inst = inst_m.group(1).strip()
    if not sdf_inst:
        return None
    json_inst = sdf_unescape(sdf_inst)
    if not json_inst.startswith(PREFIX):
        stats["wrapper_glue_skipped"] = stats.get("wrapper_glue_skipped", 0) + 1
        return None
    core_inst = json_inst[len(PREFIX):]
    routed = routed_cells.get(json_inst)
    sim_type = sim_cells.get(core_inst)
    if routed is None or sim_type is None:
        stats["not_in_both"] = stats.get("not_in_both", 0) + 1
        return None
    attrs = routed.get("attributes", {})
    if sim_type in {"FDRE", "FDSE"}:
        stats["sequential_skipped"] = stats.get("sequential_skipped", 0) + 1
        return None
    valid_ports = PORTS.get(sim_type)
    iopaths = []
    skipped_ports = 0
    for line in block:
        m = IOPATH_RE.match(line)
        if not m:
            continue
        src = mapped_port(attrs, m.group(2))
        dst = mapped_port(attrs, m.group(3))
        if valid_ports and (src not in valid_ports or dst not in valid_ports):
            skipped_ports += 1
            continue
        iopaths.append(f"        (IOPATH {src} {dst} {m.group(4)})")
    if not iopaths:
        stats["no_valid_iopath"] = stats.get("no_valid_iopath", 0) + 1
        return None
    out = [
        "  (CELL", f'    (CELLTYPE "{sim_type}")',
        f"    (INSTANCE {sdf_escape(core_inst)})",
        "    (DELAY", "      (ABSOLUTE", *iopaths, "      )", "    )", "  )",
    ]
    stats["kept"] = stats.get("kept", 0) + 1
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sdf", required=True)
    ap.add_argument("--routed-json", required=True)
    ap.add_argument("--sim-verilog", required=True)
    ap.add_argument("--sim-module", default="aes128")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    routed_cells = module_cells(args.routed_json, "top")
    sim_cells = verilog_cells(args.sim_verilog)
    text = Path(args.sdf).read_text()

    kept = []
    stats = {}
    for block in iter_cell_blocks(text):
        c = convert_block(block, routed_cells, sim_cells, stats)
        if c:
            kept.append(c)

    header = [
        "(DELAYFILE", '  (SDFVERSION "3.0")', f'  (DESIGN "{args.sim_module}")',
        '  (VENDOR "nextpnr-to-cvc")', '  (PROGRAM "sdf_glitch/make_cvc_sdf_aes.py")',
        "  (DIVIDER .)", "  (TIMESCALE 1ps)",
    ]
    Path(args.out).write_text("\n".join(header) + "\n" + "\n".join(kept) + "\n)\n")
    print(f"wrote {args.out}: kept {len(kept)} CELL blocks; " +
          ", ".join(f"{k}={v}" for k, v in sorted(stats.items())))


if __name__ == "__main__":
    main()
