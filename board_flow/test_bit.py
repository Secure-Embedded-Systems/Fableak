#!/usr/bin/env python3
# Description: program a CW305 bitstream, read its registers, run an AES known-answer check, capture traces
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import sys, time, numpy as np, chipwhisperer as cw
from Crypto.Cipher import AES
BS = sys.argv[1]; NCAP = int(sys.argv[2]) if len(sys.argv) > 2 else 0; KEY = bytes(range(16))
scope = cw.scope(); target = cw.target(scope, cw.targets.CW305, bsfile=BS, force=True)
print("programmed:", target.fpga.isFPGAProgrammed())
target.vccint_set(1.0); target.pll.pll_enable_set(True)
target.pll.pll_outenable_set(False, 0); target.pll.pll_outenable_set(True, 1); target.pll.pll_outenable_set(False, 2)
target.pll.pll_outfreq_set(10E6, 1); target.clkusbautooff = True; target.clksleeptime = 1
time.sleep(0.2)
print("IDENTIFY", bytes(target.fpga_read(target.REG_IDENTIFY, 1)).hex(), "CRYPT_TYPE", bytes(target.fpga_read(target.REG_CRYPT_TYPE, 1)).hex(), "REV", bytes(target.fpga_read(target.REG_CRYPT_REV, 1)).hex())
target.fpga_write(target.REG_CRYPT_KEY, bytearray(range(16))); print("key readback", bytes(target.fpga_read(target.REG_CRYPT_KEY, 16)).hex())
ok = 0
for i in range(20):
    pt = np.random.default_rng(i).integers(0, 256, 16).astype(np.uint8).tobytes()
    target.loadEncryptionKey(bytearray(KEY)); target.loadInput(bytearray(pt)); target.go(); time.sleep(0.005)
    ok += bytes(target.readOutput()) == AES.new(KEY, AES.MODE_ECB).encrypt(pt)
print("KAT", ok, "/ 20")
if NCAP:
    scope.gain.db = 25; scope.adc.samples = 200; scope.adc.offset = 0; scope.adc.basic_mode = "rising_edge"
    scope.clock.clkgen_freq = 7.37E6; scope.clock.adc_src = "extclk_x4"; scope.trigger.triggers = "tio4"
    scope.io.tio1 = "serial_rx"; scope.io.tio2 = "serial_tx"; scope.io.hs2 = "disabled"; time.sleep(0.5)
    print("adc locked", scope.clock.adc_locked, "adc freq", scope.clock.adc_freq, "extclk", scope.clock.freq_ctr)
    W, m = [], 0
    for i in range(NCAP):
        pt = np.random.default_rng(100 + i).integers(0, 256, 16).astype(np.uint8).tobytes()
        tr = cw.capture_trace(scope, target, bytearray(pt), bytearray(KEY))
        if tr is None: print("capture timeout", i); continue
        m += bytes(tr.textout) == AES.new(KEY, AES.MODE_ECB).encrypt(pt); W.append(tr.wave)
    W = np.array(W); print("captured", len(W), "matched", m); np.savez("openflow_traces_%d.npz" % NCAP, traces=W)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 2.6)); ax.plot(W[0], lw=0.8); ax.plot(W.mean(0), lw=0.8)
    ax.set_title("CW305 XC7A35T, AES-128 open-flow bitstream, one trace and mean of %d" % len(W), fontsize=9); ax.set_xlabel("sample (4 per 10 MHz cycle)")
    fig.tight_layout(); fig.savefig("openflow_trace.png", dpi=150)
scope.dis(); target.dis()
