"""Reproduce AES cycle TVLA at N=1000 from existing transition counts.

No simulation or CPA is run. The binned peak is imported from its stored report.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / "aes_naive_sca_L1L2L3_2026-07-27"
N = 1000


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def welch(y, bits):
    values = []
    group_counts = []
    for bit in bits.T:
        changed = y[bit.astype(bool)]
        unchanged = y[~bit.astype(bool)]
        denominator = np.sqrt(changed.var(ddof=1) / len(changed)
                              + unchanged.var(ddof=1) / len(unchanged))
        values.append(float((changed.mean() - unchanged.mean()) / denominator))
        group_counts.append([len(changed), len(unchanged)])
    maximum = int(np.argmax(np.abs(values)))
    return {"max_abs_t": abs(values[maximum]), "byte": maximum // 8,
            "bit": maximum % 8, "per_bit_signed_t": values,
            "groups_changed_unchanged": group_counts}


def main():
    mapping_path = BASE / "netmap.json"
    archive_path = BASE / "data/rounds_archive.npz"
    aes_path = BASE / "sca/aescore.py"
    report_path = BASE / "sca/rootcause_report.txt"
    prior_path = (ROOT / "fableak_revision_20261008/reader_friendly/"
                  "panel_review_v3v0_20261010/evidence_summary.json")
    spec = importlib.util.spec_from_file_location("aescore", aes_path)
    aes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(aes)
    mapping = json.loads(mapping_path.read_text())
    entries = [mapping[k] for k in sorted(mapping)]
    w1 = np.array([0.77 if v["cell"] == "FF"
                   and v["net"].startswith("aes_core.sbb_i[") else 0.0
                   for v in entries])
    w3 = np.array([0.0 if v["cell"] == "FF" else v["c_route"]
                   for v in entries])
    with np.load(archive_path, allow_pickle=True) as data:
        t2 = data["T2"][:N, 11, :].astype(float)
        t3 = data["T3"][:N, 11, :].astype(float)
        ciphertexts = [str(c) for c in data["ct"][:N]]
        plaintexts = [str(p) for p in data["pt"][:N]]
        ct = np.array([list(bytes.fromhex(c)) for c in ciphertexts])
    fine_paths = sorted((ROOT / "aes_fine/data").glob("f*.npz"))
    if len(fine_paths) != N:
        raise ValueError("Expected exactly 1000 stored binned traces")
    for i, path in enumerate(fine_paths):
        with np.load(path, allow_pickle=True) as data:
            if str(data["pt"]) != plaintexts[i] or str(data["ct"]) != ciphertexts[i]:
                raise ValueError(f"Binned and cycle inputs differ at trace {i}")
    k10 = np.frombuffer(aes.key_expansion(aes.KEY_CW305)[10], dtype=np.uint8)
    changes = np.column_stack([aes.NP_INV[ct[:, i] ^ k10[i]]
                               ^ ct[:, aes.SR_SRC[i]] for i in range(16)])
    bits = np.column_stack([((changes[:, i] >> b) & 1)
                            for i in range(16) for b in range(8)])
    p1, p3 = t2 @ w1, t3 @ w3
    results = {name: welch(value, bits) for name, value in
               [("register", p1), ("routing_cycle", p3), ("direct_sum", p1 + p3)]}
    prior = json.loads(prior_path.read_text())["matched_N_AES_cycle"]
    differences = {
        "register": results["register"]["max_abs_t"] - prior["register_max_abs_t"],
        "routing_cycle": results["routing_cycle"]["max_abs_t"] - prior["routing_cycle_max_abs_t"],
        "direct_sum": results["direct_sum"]["max_abs_t"] - prior["sum_cycle_max_abs_t"],
    }
    binned_line = next(line.strip() for line in report_path.read_text().splitlines()
                       if "0.4 ns:" in line and "44.7" in line)
    result = {
        "scope": "AES placement one, first 1000 stored encryptions; cycle values recomputed, binned value taken from its existing report. No new simulation, CPA, or hardware acquisition.",
        "N": N, "attack_window_ns": [2570, 2590], "archive_window_index": 11,
        "eta": 1, "partition": "128 correct-key last-round transition bits; changed versus unchanged",
        "welch": "(mean_changed-mean_unchanged)/sqrt(var_changed/n_changed+var_unchanged/n_unchanged), sample variances ddof=1",
        "net_sets": {"state_registers": int(np.count_nonzero(w1)),
                     "combinational_outputs": int(np.count_nonzero(w3))},
        "results": results, "difference_from_prior_review": differences,
        "paired_input_check": {
            "binned_trace_files": N, "plaintexts_and_ciphertexts_match_in_order": True,
            "plaintext_ciphertext_sequence_sha256": hashlib.sha256(
                "\n".join(p + ":" + c for p, c in zip(plaintexts, ciphertexts)).encode()
            ).hexdigest(),
        },
        "stored_binned_reference": {"bin_ps": 100, "max_abs_t_rounded": 44.7,
                                    "report_line": binned_line, "recomputed_here": False},
        "provenance": [{"path": str(f.relative_to(ROOT)), "sha256": digest(f)}
                       for f in [archive_path, mapping_path, aes_path, report_path, prior_path,
                                 Path(__file__).resolve()]],
    }
    (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    for name, value in results.items():
        print(f"{name}: max |t| = {value['max_abs_t']:.14f}")


if __name__ == "__main__":
    main()
