#!/usr/bin/env python3
# Description: capture AES-128 power traces on CW305 (XC7A35T) with CW-Lite, plot one trace
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import sys, time, numpy as np, chipwhisperer as cw
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from Crypto.Cipher import AES
import os; ROOT = os.environ.get("FABLEAK_ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BS = os.environ.get("FABLEAK_BIT", os.path.join(ROOT, "board_flow", "work", "cw305_top_tq.bit"))
KEY = bytes(range(16)); N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
scope = cw.scope(); target = cw.target(scope, cw.targets.CW305, bsfile=BS, force=False)
target.vccint_set(1.0); target.pll.pll_enable_set(True)
target.pll.pll_outenable_set(False, 0); target.pll.pll_outenable_set(True, 1); target.pll.pll_outenable_set(False, 2)
target.pll.pll_outfreq_set(10E6, 1); target.clkusbautooff = True; target.clksleeptime = 1
scope.gain.db = 25; scope.adc.samples = 200; scope.adc.offset = 0; scope.adc.basic_mode = "rising_edge"
scope.clock.clkgen_freq = 7.37E6; scope.clock.adc_src = "extclk_x4"; scope.trigger.triggers = "tio4"
scope.io.tio1 = "serial_rx"; scope.io.tio2 = "serial_tx"; scope.io.hs2 = "disabled"
time.sleep(0.5); print("adc locked", scope.clock.adc_locked, "adc freq", scope.clock.adc_freq, "samples/cycle", scope.clock.adc_freq / 10E6)
rng = np.random.default_rng(2026); traces, pts, cts = [], [], []
for i in range(N):
    pt = rng.integers(0, 256, 16).astype(np.uint8).tobytes()
    tr = cw.capture_trace(scope, target, bytearray(pt), bytearray(KEY))
    if tr is None: print("timeout", i); continue
    assert bytes(tr.textout) == AES.new(KEY, AES.MODE_ECB).encrypt(pt), "KAT fail"
    traces.append(tr.wave); pts.append(np.frombuffer(pt, np.uint8)); cts.append(np.frombuffer(bytes(tr.textout), np.uint8))
traces = np.array(traces); np.savez("one_trace_%d.npz" % N, traces=traces, pt=np.array(pts), ct=np.array(cts), key=np.frombuffer(KEY, np.uint8), fs=scope.clock.adc_freq)
scope.dis(); target.dis()
spc = 4; t_us = np.arange(traces.shape[1]) / scope.clock.adc_freq * 1e6  # noqa (adc_freq read before dis)
fig, ax = plt.subplots(2, 1, figsize=(7, 4.2), sharex=True)
ax[0].plot(traces[0], lw=0.8, color="#1f77b4"); ax[0].set_ylabel("ADC (one trace)")
ax[1].plot(traces.mean(0), lw=0.8, color="#d62728"); ax[1].set_ylabel("ADC (mean of %d)" % len(traces)); ax[1].set_xlabel("sample (4 per 10 MHz clock cycle)")
for a in ax:
    for c in range(0, traces.shape[1], spc): a.axvline(c, color="0.85", lw=0.4, zorder=0)
ax[0].set_title("CW305 XC7A35T, AES-128 (Vivado build), CW-Lite, 10 MHz, trigger = encryption window")
fig.tight_layout(); fig.savefig("one_trace.png", dpi=150); print("saved one_trace.png, shape", traces.shape, "ciphertexts all matched")
