"""Four paired CPA comparisons on stored FabLeak traces; no new simulation.

The combined projection is profiled: 200 disjoint, known-key training traces
determine two coefficients per byte/nibble. All four CPA inputs use the same
held-out encryptions. The routing residual uses a training-only regression.
Repeated partitions describe sensitivity within the existing fixed-key data;
they are not independent hardware replications or new-key generalization.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import numpy as np

ART = Path(__file__).resolve().parents[1]
OUT = ART / 'analysis' / 'four_way_cpa_20261010'
OUT.mkdir(exist_ok=True)
spec = importlib.util.spec_from_file_location('fourway_aescore', ART / 'aes_naive_sca_L1L2L3_2026-07-27/sca/aescore.py')
aes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aes)
INPUTS = []
METHODS = ['register', 'routing', 'combined_profiled', 'routing_residual']
TRAIN = 200
REPEATS = 30


def read_npz(path):
    INPUTS.append(path)
    return np.load(path, allow_pickle=True)


def load_aes(base):
    path = ART / base / 'netmap.json'
    INPUTS.append(path)
    nm = json.loads(path.read_text())
    keys = sorted(nm)
    w1 = np.array([.77 if nm[k]['cell'] == 'FF' and nm[k]['net'].startswith('aes_core.sbb_i[') else 0. for k in keys])
    w3 = np.array([0. if nm[k]['cell'] == 'FF' else nm[k]['c_route'] for k in keys])
    with read_npz(ART / base / 'data/rounds_archive.npz') as d:
        p1 = d['T2'][:, 11, :].astype(float) @ w1
        p3 = d['T3'][:, 11, :].astype(float) @ w3
        ct = np.array([list(bytes.fromhex(str(x))) for x in d['ct']], int)
    key = np.frombuffer(aes.key_expansion(aes.KEY_CW305)[10], dtype=np.uint8)
    guesses = np.arange(256)[:, None]
    hyps = [aes.HW[aes.NP_INV[ct[:, b][None, :] ^ guesses] ^ ct[:, aes.SR_SRC[b]][None, :]].astype(float) for b in range(16)]
    assert np.allclose(p1, .77 * np.column_stack([h[key[b]] for b, h in enumerate(hyps)]).sum(1))
    return np.repeat(p1[:, None], 16, axis=1), np.repeat(p3[:, None], 16, axis=1), hyps, key


def load_prince(base):
    with read_npz(ART / base / 'build/n1000_l2.npz') as d:
        p1 = d['S'][:, 0].astype(float)
        pts1 = d['pts']
    with read_npz(ART / base / 'build/n1000_l3.npz') as d:
        p3 = 7536 * d['Tcone'].astype(float).reshape(-1, 16, 4).sum(2)
        pts = d['pts']
    assert np.array_equal(pts, pts1)
    sbox = np.array([11, 15, 3, 2, 10, 12, 9, 1, 6, 7, 8, 0, 14, 5, 13, 4])
    hw = np.array([bin(i).count('1') for i in range(16)])
    key = np.array([(0xfedcba9876543210 >> (4*b)) & 15 for b in range(16)])
    hyps = []
    for b in range(16):
        plain = ((pts >> np.uint64(4*b)) & np.uint64(15)).astype(int)
        hyps.append(hw[sbox[plain[None, :] ^ np.arange(16)[:, None]] ^ sbox[0]].astype(float))
    return np.repeat(p1[:, None], 16, axis=1), p3, hyps, key


def compare(label, data):
    p1, p3, hyps, key = data
    total = len(p1)
    grid = [n for n in [50, 100, 200, 400, 800, 1000, 1500, total-TRAIN] if n <= total-TRAIN]
    grid = sorted(set(grid))
    runs = []
    for seed in range(REPEATS):
        order = np.random.default_rng(seed).permutation(total)
        tr, te = order[:TRAIN], order[TRAIN:]
        ranks = np.zeros((len(grid), len(METHODS), 16), dtype=int)
        leads = np.zeros_like(ranks, dtype=bool)
        margins = np.zeros_like(ranks, dtype=float)
        coefficients = []
        for b in range(16):
            x = np.column_stack([p1[:, b], p3[:, b]])
            mean, scale = x[tr].mean(0), x[tr].std(0)
            if np.any(scale == 0):
                raise ValueError(f'{label}: constant training feature')
            z = (x - mean) / scale
            target = hyps[b][key[b], tr]
            design = np.column_stack([np.ones(TRAIN), z[tr]])
            coef = np.linalg.lstsq(design, target, rcond=None)[0]
            pred = np.column_stack([np.ones(len(te)), z[te]]) @ coef
            reg_design = np.column_stack([np.ones(TRAIN), p1[tr, b]])
            reg = np.linalg.lstsq(reg_design, p3[tr, b], rcond=None)[0]
            residual = p3[te, b] - (reg[0] + reg[1] * p1[te, b])
            signals = np.column_stack([p1[te, b], p3[te, b], pred, residual])
            h = hyps[b][:, te]
            for i, n in enumerate(grid):
                hc = h[:, :n] - h[:, :n].mean(1, keepdims=True)
                yc = signals[:n] - signals[:n].mean(0, keepdims=True)
                denom = np.outer(np.linalg.norm(hc, axis=1), np.linalg.norm(yc, axis=0))
                corr = np.divide(abs(hc @ yc), denom, out=np.zeros_like(denom), where=denom > 0)
                true = corr[key[b]]
                wrong = np.delete(corr, key[b], axis=0).max(0)
                ranks[i, :, b] = (corr > true).sum(0)
                leads[i, :, b] = true > wrong
                margins[i, :, b] = true - wrong
            coefficients.append({'unit': b, 'means': mean.tolist(), 'scales': scale.tolist(), 'combined_coefficients': coef.tolist(), 'residual_coefficients': reg.tolist()})
        suffix = np.logical_and.accumulate(leads[::-1], axis=0)[::-1]
        disclosure = [[grid[np.flatnonzero(suffix[:, m, b])[0]] if suffix[:, m, b].any() else None for b in range(16)] for m in range(4)]
        runs.append({'seed': seed, 'training_ids': tr.tolist(), 'attack_ids': te.tolist(), 'ranks': ranks.tolist(), 'strict_leads': leads.tolist(), 'correlation_margins': margins.tolist(), 'disclosure_grid': disclosure, 'coefficients': coefficients})
    lead = np.array([r['strict_leads'] for r in runs])
    rank = np.array([r['ranks'] for r in runs])
    rows = []
    for i, n in enumerate(grid):
        row = {'attack_N': n, 'total_available_trace_budget': TRAIN+n}
        for m, method in enumerate(METHODS):
            counts = lead[:, i, m].sum(1)
            row[method] = {'mean_strict_leads': float(counts.mean()), 'minimum_strict_leads': int(counts.min()), 'maximum_strict_leads': int(counts.max()), 'mean_rank': float(rank[:, i, m].mean()), 'unit_success_rates': lead[:, i, m].mean(0).tolist()}
        rows.append(row)
    print(label, json.dumps(next(r for r in rows if r['attack_N'] == 800)), flush=True)
    return {'stored_N': total, 'training_N': TRAIN, 'attack_grid': grid, 'rows': rows, 'partitions': runs}


out = {'protocol': {'methods': METHODS, 'training_N': TRAIN, 'partition_repeats': REPEATS,
    'seeds': list(range(REPEATS)), 'training': 'First 200 entries of each seeded permutation; remaining entries form nested attack prefixes. Same split for all four methods.',
    'combined': 'Per-unit affine least-squares projection of the correct-key HD training hypothesis onto training-standardized register and routing observations. Signed coefficients permitted. Same-key known-key profiled diagnostic, not an unprofiled attack or physical power sum. Training and test encryptions use the same key; transfer to an unknown key is untested.',
    'residual': 'Routing minus affine register-derived prediction, estimated only on the disjoint training traces. No true-key labels used for this regression.',
    'rank': 'Number of candidates with strictly greater absolute Pearson correlation. Success requires correct-key correlation strictly greater than every wrong candidate.',
    'budget': 'Attack N excludes the 200 training traces. Baselines do not require training. Training cost reported separately; no total-budget advantage claimed.',
    'scope': 'Thirty overlapping random partitions of fixed stored data, one key and two placements per cipher. No independent repetition, new-key validation, hardware calibration, or new noise model.'}}
for label, loader, base in [
    ('AES_placement1', load_aes, 'aes_naive_sca_L1L2L3_2026-07-27'),
    ('AES_placement2', load_aes, 'aes_seed2'),
    ('PRINCE_placement1', load_prince, 'prince'),
    ('PRINCE_placement2', load_prince, 'prince_seed2')]:
    out[label] = compare(label, loader(base))
out['inputs'] = [{'path': str(p.relative_to(ART)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in dict.fromkeys(INPUTS)]
(OUT / 'results.json').write_text(json.dumps(out, indent=2) + '\n')
lines = ['# Four-way CPA on stored traces', '', 'Known-key profiled combination; 200 disjoint training traces and 30 random partitions. Results below use 800 identical attack traces per method. Training cost is additional. Values are mean strict correct-key leads out of 16.', '', '| Cipher / placement | Register | Routing | Combined (profiled) | Routing residual |', '|---|---:|---:|---:|---:|']
for label in [x for x in out if x.startswith(('AES_', 'PRINCE_'))]:
    row = next(r for r in out[label]['rows'] if r['attack_N'] == 800)
    lines.append('| ' + label.replace('_', ' ') + ' | ' + ' | '.join(f'{row[m]["mean_strict_leads"]:.2f}' for m in METHODS) + ' |')
lines += ['', 'Combined coefficients use known correct-key HD labels on training traces. All attack ranks use held-out traces. Residual prediction uses the same training traces without key labels. The combined signal is a statistical projection, not calibrated whole-device power. No conclusion about physical leakage independence follows from these counts.', '', 'Training and test encryptions use the same key. This is a same-key profiled diagnostic: knowing the training key also supplies the test key. It evaluates held-out candidate correlations, not a demonstrated attack on an unknown key. Transfer from a separate known profiling key to an unknown attack key has not been tested.', '', 'The JSON includes every split, coefficient, candidate rank, margin, and finite-grid disclosure trajectory. Repeated partitions overlap; their ranges describe sensitivity within these stored data. They do not establish generalization to other keys or independent campaigns.', '']
(OUT / 'summary.md').write_text('\n'.join(lines))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig, axes = plt.subplots(2, 2, figsize=(8, 5.5), sharey=True)
styles = ['o-', 's-', '^-', 'd-']
for ax, label in zip(axes.flat, [x for x in out if x.startswith(('AES_', 'PRINCE_'))]):
    d = out[label]
    for m, style in zip(METHODS, styles):
        ax.plot(d['attack_grid'], [r[m]['mean_strict_leads'] for r in d['rows']], style, ms=3, label=m.replace('_', ' '))
    ax.set_title(label.replace('_', ' '), fontsize=10)
    ax.set_xlabel('Attack traces (plus 200 training traces)')
    ax.set_ylabel('Mean strict key leads / 16')
    ax.set_ylim(-.4, 16.4)
    ax.grid(alpha=.25)
handles, labels = axes[0, 0].get_legend_handles_labels()
fig.legend(handles, labels, loc='lower center', ncol=4, fontsize=8)
fig.tight_layout(rect=[0, .06, 1, 1])
fig.savefig(OUT / 'recovery_vs_traces.pdf')
fig.savefig(OUT / 'recovery_vs_traces.png', dpi=160)
print('Saved', OUT, flush=True)
