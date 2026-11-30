#!/usr/bin/env python3
# Description: Filtered SAIF from a PRINCE VCD
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import argparse, hashlib, re, sys

GLITCH_PS = 5000

WINDOWS = [("load", 2_350_000, 2_370_000), ("ark", 2_370_000, 2_390_000),
           ("r9", 2_550_000, 2_570_000), ("ct", 2_570_000, 2_590_000)]
FINE_BIN = 100
FINE_WINDOWS = [("ct", 2_570_000, 2_590_000), ("ark", 2_370_000, 2_390_000)]
NFINE = 200

SITE_RE = re.compile(r'(SLICE_X\d+Y\d+_.+)$')


def write_saif(path, timescale, duration, rows):
    with open(path, 'w') as o:
        o.write('(SAIFILE\n(SAIFVERSION "2.0")\n(DIRECTION "backward")\n')
        o.write(f'(PROGRAM_NAME "vcd2saif_filtered.py")\n(TIMESCALE {timescale})\n'
                f'(DURATION {duration})\n')
        o.write('(INSTANCE top\n (NET\n')
        for full, w, bits in rows:
            for i in range(w):
                b = bits[i]
                nm = full if w == 1 else f'{full}[{w-1-i}]'
                o.write(f'  ({nm} (T0 {b["T0"]}) (T1 {b["T1"]}) (TX {b["TX"]}) '
                        f'(TC {b["TC"]}) (IG {b["IG"]}))\n')
        o.write(' )\n)\n)\n')


def main_unfiltered(vcd, saif, tmax=None, want_saif=True):
    ids = {}          # code -> (fullname, width)
    scope = []
    st = {}           # code -> list over bits of dict(...)
    t = 0
    timescale = "1 ps"

    def init_bits(code, width):
        st[code] = [dict(v='x', prev='x', last=0, tedge=0, T0=0, T1=0, TX=0, TC=0, IG=0)
                    for _ in range(width)]

    with open(vcd, 'r', errors='replace') as f:
        for line in f:
            line = line.strip()
            if line.startswith('$timescale'):
                m = line.replace('$timescale', '').replace('$end', '').strip()
                timescale = m or timescale
            elif line.startswith('$scope'):
                scope.append(line.split()[2])
            elif line.startswith('$upscope'):
                if scope:
                    scope.pop()
            elif line.startswith('$var'):
                p = line.split()
                width = int(p[2]); code = p[3]; name = p[4]
                full = '/'.join(scope + [name])
                ids[code] = (full, width); init_bits(code, width)
            elif line.startswith('$enddefinitions'):
                break

        def flush(code, newbits):
            bits = st[code]
            w = len(bits)
            nb = newbits.rjust(w, '0') if len(newbits) < w else newbits[-w:]
            for i in range(w):
                b = bits[i]; nv = nb[i]
                dt = t - b['last']
                if b['v'] == '0':
                    b['T0'] += dt
                elif b['v'] == '1':
                    b['T1'] += dt
                else:
                    b['TX'] += dt
                if (b['v'] == '0' and nv == '1') or (b['v'] == '1' and nv == '0'):
                    b['TC'] += 1
                    if nv == b['prev'] and b['prev'] in '01' and (t - b['tedge']) < GLITCH_PS:
                        b['IG'] += 1
                    b['prev'] = b['v']; b['tedge'] = t
                b['v'] = nv; b['last'] = t

        for line in f:
            line = line.strip()
            if not line:
                continue
            c = line[0]
            if c == '#':
                t = int(line[1:])
                if tmax is not None and t > tmax:
                    t = tmax; break
            elif c in '01xzXZ':
                nv = line[0].lower().replace('z', 'x'); code = line[1:]
                if code in st:
                    flush(code, nv)
            elif c in 'bB':
                m = line.split()
                if len(m) == 2:
                    bits = m[0][1:].lower().replace('z', 'x'); code = m[1]
                    if code in st:
                        flush(code, bits)
    T = t
    for code, bits in st.items():
        for b in bits:
            dt = T - b['last']
            if b['v'] == '0':
                b['T0'] += dt
            elif b['v'] == '1':
                b['T1'] += dt
            else:
                b['TX'] += dt

    if want_saif:
        write_saif(saif, timescale, T,
                   ((full, w, st[code]) for code, (full, w) in ids.items()))
    tot = sum(bb['TC'] for bits in st.values() for bb in bits)
    print(f"nets={len(ids)}  bit-signals={sum(len(v) for v in st.values())}  "
          f"total_TC={tot}  duration={T} {timescale}")
    return st, ids


def load_keys(keyfile):
    with open(keyfile) as f:
        keys = [l.strip() for l in f if l.strip()]
    return keys, {k: i for i, k in enumerate(keys)}


def run_filtered(vcd, saif, keyfile, side=None, tmax=None, want_saif=True,
                 quiet=False):
    import numpy as np

    keys, kidx = load_keys(keyfile)
    nk = len(keys)
    keys_sha = hashlib.sha256(open(keyfile, 'rb').read()).hexdigest()

    col = {}          # vcd code -> column in keyfile order
    full = {}         # column -> hierarchical VCD name, for the SAIF
    timescale = "1 ps"
    scope = []
    with open(vcd, 'r', errors='replace') as f:
        for line in f:
            s = line.strip()
            if s.startswith('$timescale'):
                m = s.replace('$timescale', '').replace('$end', '').strip()
                timescale = m or timescale
            elif s.startswith('$scope'):
                scope.append(s.split()[2])
            elif s.startswith('$upscope'):
                if scope:
                    scope.pop()
            elif s.startswith('$var'):
                p = s.split()
                if int(p[2]) != 1 or len(scope) != 3:
                    continue
                name = p[4]
                m = SITE_RE.search(name)
                if m and m.group(1) in kidx:
                    c = kidx[m.group(1)]
                    col[p[3]] = c
                    full[c] = '/'.join(scope + [name])
            elif s.startswith('$enddefinitions'):
                break
        if not col:
            raise SystemExit(f"{vcd}: no netmap nets matched (wrong keyfile?)")

        v = ['x'] * nk
        prev = ['x'] * nk
        last = [0] * nk
        tedge = [0] * nk
        T0 = [0] * nk
        T1 = [0] * nk
        TX = [0] * nk
        TC = [0] * nk
        IG = [0] * nk
        Tw = np.zeros((len(WINDOWS), nk), dtype=np.int32)
        fine = [{} for _ in FINE_WINDOWS]        # (col, bin) -> count, sparse
        t = 0
        wi = -1
        fb = [-1] * len(FINE_WINDOWS)
        nfw = len(FINE_WINDOWS)

        def change(code, nv):
            c = col.get(code)
            if c is None:
                return
            ov = v[c]
            dt = t - last[c]
            if ov == '0':
                T0[c] += dt
            elif ov == '1':
                T1[c] += dt
            else:
                TX[c] += dt
            if (ov == '0' and nv == '1') or (ov == '1' and nv == '0'):
                TC[c] += 1
                if nv == prev[c] and prev[c] in '01' and (t - tedge[c]) < GLITCH_PS:
                    IG[c] += 1
                prev[c] = ov
                tedge[c] = t
                if wi >= 0:
                    Tw[wi, c] += 1
                for j in range(nfw):
                    b = fb[j]
                    if b >= 0:
                        d = fine[j]
                        k = (c, b)
                        d[k] = d.get(k, 0) + 1
            v[c] = nv
            last[c] = t

        for line in f:
            c0 = line[0]
            if c0 == '#':
                t = int(line[1:])
                if tmax is not None and t > tmax:
                    t = tmax
                    break
                wi = -1
                for i, (_, lo, hi) in enumerate(WINDOWS):
                    if lo <= t < hi:
                        wi = i
                        break
                for j, (_, lo, hi) in enumerate(FINE_WINDOWS):
                    fb[j] = (t - lo) // FINE_BIN if lo <= t < hi else -1
            elif c0 in '01xzXZ':
                change(line[1:].rstrip('\n'), 'x' if c0 in 'xzXZ' else c0)
            elif c0 in 'bB':
                p = line.split()
                if len(p) == 2:
                    b = p[0][-1].lower()
                    change(p[1], 'x' if b in 'xz' else b)

    duration = t
    for c in range(nk):
        dt = duration - last[c]
        if v[c] == '0':
            T0[c] += dt
        elif v[c] == '1':
            T1[c] += dt
        else:
            TX[c] += dt

    if want_saif and saif:
        write_saif(saif, timescale, duration,
                   ((full.get(c, keys[c]), 1,
                     [dict(T0=T0[c], T1=T1[c], TX=TX[c], TC=TC[c], IG=IG[c])])
                    for c in range(nk)))

    if int(Tw.max()) > 32000:
        raise SystemExit(f"{vcd}: window toggle count {Tw.max()} does not fit int16")

    meta = {"keys_sha256": keys_sha, "nkeys": nk,
            "matched_codes": len(col), "duration_ps": duration,
            "fine_bin_ps": FINE_BIN, "nfine": NFINE,
            "windows": ",".join(w[0] for w in WINDOWS),
            "window_bounds_ps": np.array([[w[1], w[2]] for w in WINDOWS], np.int64)}
    out = dict(meta)
    out["T"] = Tw.astype(np.int16)
    out["_TC"] = TC          # whole-duration per-net TC, the SAIF's own quantity
    out["_IG"] = IG
    out["_T0"] = T0
    out["_T1"] = T1
    out["_TX"] = TX
    out["TC_total"] = int(sum(TC))
    out["IG_total"] = int(sum(IG))

    nnz = {}
    for j, (nmw, lo, hi) in enumerate(FINE_WINDOWS):
        d = fine[j]
        if d:
            items = sorted(d.items())
            nets = np.fromiter((k[0] for k, _ in items), np.uint16, len(items))
            bins = np.fromiter((k[1] for k, _ in items), np.uint16, len(items))
            cnts = np.fromiter((c for _, c in items), np.int64, len(items))
            if int(cnts.max()) > 255:
                raise SystemExit(f"{vcd}: fine count {cnts.max()} overflows uint8")
            if int(bins.max()) >= NFINE:
                raise SystemExit(f"{vcd}: fine bin {bins.max()} outside [0,{NFINE})")
            bins = bins.astype(np.uint8)
            cnts = cnts.astype(np.uint8)
        else:
            nets = np.zeros(0, np.uint16)
            bins = np.zeros(0, np.uint8)
            cnts = np.zeros(0, np.uint8)
        out[f"fine_{nmw}_net"] = nets
        out[f"fine_{nmw}_bin"] = bins
        out[f"fine_{nmw}_cnt"] = cnts
        out[f"fine_{nmw}_window_ps"] = np.array([lo, hi], np.int64)
        nnz[nmw] = len(nets)

    if side:
        np.savez_compressed(side, **{k: val for k, val in out.items()
                                     if not k.startswith("_")})
    if not quiet:
        print(f"filtered: matched {len(col)}/{nk} netmap keys  "
              f"total_TC={out['TC_total']}  IG={out['IG_total']}  "
              f"duration={duration} {timescale}  "
              f"fine_nnz ct={nnz['ct']} ark={nnz['ark']}")
    return out


def selfcheck(vcd, keyfile):
    keys, kidx = load_keys(keyfile)
    fil = run_filtered(vcd, None, keyfile, want_saif=False)
    st, ids = main_unfiltered(vcd, None, want_saif=False)
    checked = bad = 0
    worst = None
    for code, (fullname, w) in ids.items():
        if w != 1 or fullname.count('/') != 3:
            continue
        m = SITE_RE.search(fullname.split('/')[-1])
        if not m or m.group(1) not in kidx:
            continue
        c = kidx[m.group(1)]
        b = st[code][0]
        got = (fil["_T0"][c], fil["_T1"][c], fil["_TX"][c],
               fil["_TC"][c], fil["_IG"][c])
        exp = (b["T0"], b["T1"], b["TX"], b["TC"], b["IG"])
        checked += 1
        if got != exp:
            bad += 1
            if worst is None:
                worst = (fullname, exp, got)
    print(f"selfcheck: {checked} tracked nets compared against the original "
          f"converter, {bad} mismatches")
    if worst:
        print("  first mismatch:", worst)
    return {"nets_compared": checked, "mismatches": bad, "pass": bad == 0
            and checked == fil["matched_codes"],
            "matched_codes": fil["matched_codes"]}


def main():
    # keep the original positional third argument working
    if len(sys.argv) > 3 and sys.argv[3].isdigit():
        main_unfiltered(sys.argv[1], sys.argv[2], int(sys.argv[3]))
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("vcd")
    ap.add_argument("saif", nargs="?", default=None)
    ap.add_argument("--nets", default=None)
    ap.add_argument("--side", default=None)
    ap.add_argument("--tmax", type=int, default=None)
    ap.add_argument("--no-saif", action="store_true")
    ap.add_argument("--selfcheck", action="store_true")
    a = ap.parse_args()
    if a.selfcheck:
        r = selfcheck(a.vcd, a.nets)
        sys.exit(0 if r["pass"] else 1)
    want = bool(a.saif) and not a.no_saif
    if a.nets:
        run_filtered(a.vcd, a.saif, a.nets, side=a.side, tmax=a.tmax, want_saif=want)
    else:
        main_unfiltered(a.vcd, a.saif, a.tmax, want_saif=want)


if __name__ == '__main__':
    main()
