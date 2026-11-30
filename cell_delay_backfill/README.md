Description: Cell-delay backfill for CARRY4 / MUXF7 / MUXF8 (2026-09-22)
Authors: Dillibabu Shanmugam, Patrick Schaumont
Affiliation: WPI

# Cell-delay backfill for CARRY4 / MUXF7 / MUXF8 (2026-09-22)

Panel point (fableak_loop_2026-09-21/reviews/panel_v55_fpga.md, section 4): the L2
(cell-delay) SDF used by the CVC runs carries IOPATH arcs for LUT6_2 only; CARRY4 and
MUXF7/MUXF8 cells switch at zero delay. Backfill them from prjxray-db `slicel.sdf`
(slow-corner max, the corner PROVENANCE.md used for C_reg), re-run, report.

The original campaign folders (`prince_cw305_2026-07-30/`, `cw305_aes_opensource_2026-07-22/`,
`aes_naive_sca_L1L2L3_2026-07-27/`) are not modified. Everything here is a copy.
Results and verdict: `RESULTS.md`. Tools: see `../esl_crosslayer_paper_2026-07-16/fableak_loop_2026-09-21/TOOLS.md`
(OSS CVC 7.00b at /usr/local/bin/cvc64; python3 with numpy).

Layout

```
prince/build     copies of the 2026-07-30 build inputs + new SDFs, simulators, captures
prince/flow      build_l2_iopath_sdf_orig.py (copy), build_l2_iopath_sdf_backfill.py (new), merge_sdf.py (copy)
prince/sca       copies of prince_cw305_2026-07-30/sca/*.py (+ prince_residual_control.py from the paper loop),
                 results path re-pointed to prince/results; campaign_scalar_fixedcls.py (new)
prince/results   analysis outputs (A_tvla, B_cpa, D_glitch_audit, E_sdf_audit, residual_control)
aes/flow         copies of the AES sdfrun inputs + backfilled SDF and simulators
aes/sca          worker_rounds_l2.py (new), copies of netpower/aescore/analyze_layers/aes_glitch_split/aes_tvla_netset_check
aes/data         re-captured per-trace files and the rebuilt rounds_archive.npz (T2 new, T3 original)
```

## Commands run, in order

### 0. Facts established first (scratch test, not kept)

A 30-line CVC test (one CARRY4 with vector ports and one MUXF7, one SDF) established:
bit-select specify paths `(S[0] => O[0])` compile in CVC and are annotated by
`(IOPATH S[0] O[0] ...)`; `+sdfverbose` prints one `delay set to` line per annotated arc;
an IOPATH whose ports do not match a specify path is not silent, CVC reports
`ERROR [1369] no module ... specify path matches` (and `[1385]` for a non-port name).

### 1. Working copies

```
mkdir -p prince/{build,flow,results,sca}
cp prince_cw305_2026-07-30/build/{tb_prince_trace.v,dut_wrap.v,prince_cw305_phys.v,cvc_models.v,cvc_extra.v,prince_cw305.sdf,prince_cw305_routed.json,prince_cw305_phys.sdf,prince_cw305_full.sdf,netmap_sbox1_keys.txt,netmap_sbox1.json,poi_l1.txt,poi_l23.txt,n1000_l2.npz,n1000_l3.npz,n1000_full.npz} prince/build/
cp prince_cw305_2026-07-30/build/prince_cw305_l2_iopath.sdf prince/build/prince_cw305_l2_iopath_orig.sdf
cp prince_cw305_2026-07-30/build/cvc_l2_compile.log prince/build/cvc_l2_compile_orig_2026-07-30.log
cp prince_cw305_2026-07-30/sca/*.py prince/sca/;  cp prince_cw305_2026-07-30/flow/build_l2_iopath_sdf.py prince/flow/build_l2_iopath_sdf_orig.py
cp esl_crosslayer_paper_2026-07-16/fableak_loop_2026-09-21/analysis/prince_residual_control.py prince/sca/
sed -i 's#"results_n1000_2026-07-31"#"results"#g' prince/sca/{an_tvla,an_cpa,an_glitch_audit,an_timeres,an_glitchstream}.py
sed -i 's#^PRI = os.path.join(M, "prince_cw305_2026-07-30")#PRI = <this folder>/prince#' prince/sca/prince_residual_control.py
```

### 2. CVC model: CARRY4 specify block

`prince/build/cvc_models.v` (copy of the original, also used for AES): the CARRY4 module gets a
36-path specify block, `(S[i] => O[j])`, `(S[i] => CO[j])` for j >= i, `(CI => O[j]/CO[j])`,
`(CYINIT => O[j]/CO[j])`. The original module had no specify block at all, so CVC could not
have annotated a CARRY4 arc even if the SDF had carried one. DI -> CO has no arc in slicel.sdf
and stays at zero. `prince/build/cvc_models_orig.v` is the untouched original.

### 3. Backfilled L2 SDF

```
python3 prince/flow/build_l2_iopath_sdf_backfill.py prince/build     > prince/build/0_l2_sdf_backfill.log
```
Part 1 is the 2026-07-30 translator unchanged (LUT6_2 blocks); part 2 walks the physical
netlist and emits one CELL block per CARRY4 / MUXF7 / MUXF8 with the slicel.sdf slow-max arcs
(port names mapped to the CVC models: CIN->CI, S0->S[0], O0->O[0], CO0->CO[0]; mux 0->I0,
1->I1, S0->S, OUT->O; MUXF7A->F7AMUX, MUXF7B->F7BMUX, MUXF8->F8MUX). The LUT part of the output
was checked byte-identical to the original file (diff of the first 38 261 lines).

Diagnosis printed by the script: nextpnr's own SDF *does* carry CELLTYPE "CARRY4" (22 blocks,
418 arcs) and "SELMUX2_1" (339 blocks, 1017 arcs) with slow-max values from the same database
(within a few ps of slicel.sdf). The 2026-07-30 translator dropped them: SELMUX2_1 was not in
its accepted celltype list, and its CARRY4 lookup keyed on bel letter "A" while the physical
instance name carries no letter. The paper's statement that nextpnr emits no cell delay for
these cells is therefore not correct; the loss is in the translation and in the CVC model.

### 4. Simulators (before / after), annotated-arc counts

```
cd prince/build; cp prince_cw305_l2_iopath_orig.sdf prince_cw305_l2_iopath.sdf      # "before" under its paper name
# tb_prince_trace.v: added an `L2B branch that annotates prince_cw305_l2_iopath_backfill.sdf
cvc64 +2012 +define+L2  +sdfverbose -o cvcsim_l2_before tb_prince_trace.v dut_wrap.v prince_cw305_phys.v cvc_models_orig.v cvc_extra.v > cl2_before.log
cvc64 +2012 +define+L2B +sdfverbose -o cvcsim_l2        tb_prince_trace.v dut_wrap.v prince_cw305_phys.v cvc_models.v      cvc_extra.v > cl2_backfill.log
grep -c 'delay set to' cl2_before.log cl2_backfill.log        # 15672 / 17481, 0 SDF errors each
mv prince_cw305_full.sdf prince_cw305_full_orig.sdf
python3 ../flow/merge_sdf.py prince_cw305_l2_iopath_backfill.sdf prince_cw305_phys.sdf prince_cw305_full.sdf
cvc64 +2012              +sdfverbose -o cvcsim_l3   ... cvc_models.v cvc_extra.v > cl3.log            # 0 IOPATH, 15197 INTERCONNECT
cvc64 +2012 +define+FULL +sdfverbose -o cvcsim_full ... cvc_models.v cvc_extra.v > clf_backfill.log   # 17481 IOPATH, 15197 INTERCONNECT
./cvcsim_l2_before +pt=0123456789abcdef ...; ./cvcsim_l2 +pt=0123456789abcdef ...   # CT=ae25ad3ca8fa9ccf both; 0.96 s / 1.13 s per trace
```

### 5. PRINCE N=1000 campaigns (same key, same seed 20260731 -> plaintexts verified equal to the stored `pts`)

```
mv n1000_l2.npz n1000_l2_orig.npz; mv n1000_full.npz n1000_full_orig.npz; cp n1000_l3.npz n1000_l3_orig.npz
python3 ../sca/campaign_n1000.py --sim ./cvcsim_l2   --n 1000 --out ../build/n1000_l2.npz   -j 12  > camp_l2_backfill_n1000.log   # 341 s
../run_sims_2026-09-22.sh (nohup):
  python3 ../sca/campaign_n1000.py --sim ./cvcsim_l3   --n 1000 --out ../build/n1000_l3_rerun.npz -j 12   # reproducibility gate
  python3 ../sca/campaign_n1000.py --sim ./cvcsim_full --n 1000 --out ../build/n1000_full.npz   -j 12
```
Static check on the way: the round-1 cone (64 nets) is driven by LUT6_2 only; depth 1 = 256
LUT6_2 inputs; depth 2 = 194 FDRE. No CARRY4 or MUXF7/MUXF8 anywhere in its fan-in.

### 6. PRINCE analyses (paper scripts, unchanged apart from the results path)

```
cd prince/sca
python3 an_tvla.py        > ../results/A_tvla.txt
python3 an_cpa.py         > ../results/B_cpa.txt
python3 an_sdf_audit.py   > ../results/E_sdf_audit.txt          # prince_cw305_l2_iopath.sdf re-pointed to the backfilled file for the audit
( cd ../build && python3 ../sca/an_glitch_audit.py --n 100 -j 12 > ../results/D_glitch_audit.txt )
python3 prince_residual_control.py > ../results/residual_control.txt
```

### 7. Side check: CARRY4 outputs were never in the whole-design scalar

`tvla_campaign.net_classes()` stores CARRY4 output ports as the concatenation string
`{D_CY, C_CY, B_CY, A_CY}` (44 such keys), which no VCD net matches; the 176 CARRY4 output
nets therefore never entered the whole-design L2/L3 scalars of the paper. `campaign_scalar_fixedcls.py`
re-captures the scalars with those nets tracked (before-backfill L2, backfilled L2, L3):
```
../run_fixedcls_2026-09-22.sh (nohup, queued after run_sims): for s in l2_before l2 l3:
  python3 ../sca/campaign_scalar_fixedcls.py --sim ./cvcsim_$s --out ../build/scalar_fixed_$s.npz -j 12
```

### 8. AES (CARRY4 only; no MUXF7/MUXF8 in that netlist)

```
mkdir -p aes/{flow,sca,data/rounds,results,scratch}; cd aes/flow
cp cw305_aes_opensource_2026-07-22/aes/{dut_wrap.v,cw305_sdfrun_phys.v,cw305_sdfrun.sdf,cw305_sdfrun_routed.json} .
cp .../cw305_sdfrun_l2_iopath.sdf cw305_sdfrun_l2_iopath_orig.sdf (and under its paper name for the "before" sim)
cp .../aes/cvc_models.v cvc_models_orig.v; cp ../../prince/build/cvc_models.v cvc_models.v     # identical base + CARRY4 specify
cp aes_naive_sca_L1L2L3_2026-07-27/sim/tb_key_l2.v .   (+ `L2B branch); cp .../netmap.json ../; cp .../sca/{netpower,worker_rounds,aescore,analyze_layers}.py ../sca/
cp artifact/analysis/{aes_glitch_split,aes_tvla_netset_check}.py ../sca/
DESIGN=cw305_sdfrun python3 ../../prince/flow/build_l2_iopath_sdf_backfill.py . > 0_l2_sdf_backfill.log   # 23 CARRY4 blocks, 828 arcs; LUT part byte-identical
cvc64 +2012 +sdfverbose             -o cvcsim_l2_before tb_key_l2.v dut_wrap.v cw305_sdfrun_phys.v cvc_models_orig.v > cl2_before.log   # 18452 arcs
cvc64 +2012 +define+L2B +sdfverbose -o cvcsim_l2        tb_key_l2.v dut_wrap.v cw305_sdfrun_phys.v cvc_models.v      > cl2_backfill.log # 19280 arcs
./cvcsim_l2_before +vcd=...; ./cvcsim_l2 +vcd=...        # NIST KAT 69c4e0d8... passes on both; 9.5 s / 10.5 s per trace
```
Re-capture (in `run_sims_2026-09-22.sh`, after the PRINCE runs): the 2159 archive plaintexts in
archive order (`aes/sca/archive_pts.txt` = ids and pts of `rounds_archive.npz`), 12 workers,
`worker_rounds_l2.py` (worker_rounds.py minus the L3 simulation), then the archive is rebuilt
with T2 new and T3 from the original file, and the two paper analysis scripts are run on it:
```
xargs -P 12 -L1 bash -c 'python3 worker_rounds_l2.py "$0" "$1" ../data/rounds ../scratch' < archive_pts.txt
python3 aes_glitch_split.py > ../results/aes_glitch_split.txt; python3 aes_tvla_netset_check.py > ../results/aes_tvla_netset_check.txt
```

### 9. PRINCE seed 2 (second placement, Table IV "2.50 / 2.59" column)

```
mkdir -p prince_seed2/{build,sca,results}
cp prince_cw305_seed2_2026-09-21/build/{tb_prince_trace.v,dut_wrap.v,prince_cw305_phys.v,cvc_extra.v,prince_cw305.sdf,prince_cw305_routed.json,netmap_sbox1_keys.txt,netmap_sbox1.json,n1000_l2.npz} prince_seed2/build/
cp .../build/prince_cw305_l2_iopath.sdf prince_seed2/build/prince_cw305_l2_iopath_orig.sdf; cp .../sca/*.py prince_seed2/sca/; cp prince/build/cvc_models.v prince_seed2/build/
cd prince_seed2/build; mv n1000_l2.npz n1000_l2_orig.npz
python3 ../../prince/flow/build_l2_iopath_sdf_backfill.py . > 0_l2_sdf_backfill.log     # 22 CARRY4, 279 MUXF7, 60 MUXF8; LUT part byte-identical
cvc64 +2012 +define+L2B +sdfverbose -o cvcsim_l2 tb_prince_trace.v dut_wrap.v prince_cw305_phys.v cvc_models.v cvc_extra.v > cl2_backfill.log   # 17558 arcs (was 15749)
../run_seed2_2026-09-22.sh (nohup, queued after run_fixedcls): python3 ../sca/campaign_n1000.py --sim ./cvcsim_l2 --n 1000 --out ../build/n1000_l2.npz -j 12
```

### 10. Analysis of the fixed-classifier scalars

```
cd prince/sca; python3 an_scalar_fixedcls.py > ../results/scalar_fixedcls.txt
```

Note on machine load: from about 02:00 another user's jobs (an AES L3 `worker_rounds_l3.py`
campaign and two Questa `vsimk` sessions) shared the 16 cores, so the wall times of the
fixed-classifier captures and the seed-2 campaign are not representative (load average 37).
