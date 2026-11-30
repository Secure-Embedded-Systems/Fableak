# Description: Build targets for the FabLeak artifact
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
.PHONY: help figures fig2 fig4 fig5 fig6 fig7 fig8 tables rootcause silicon
PF = paper_figures
help:
	@echo "make figures     Figs. 2, 4, 5, 6, 7, 8 into paper_figures/"
	@echo "make figN        one figure, N in 2 4 5 6 7 8"
	@echo "make tables      numbers of Tables I and II"
	@echo "make rootcause   AES per-net root cause report"
	@echo "make silicon     CW305 TVLA and CPA summary"
figures: fig2 fig4 fig5 fig6 fig7 fig8
fig2:
	python3 $(PF)/fig2_power_layers.py
fig4:
	python3 $(PF)/fig4_tvla_time.py
fig5:
	python3 $(PF)/fig5_aes_transitions.py
fig6:
	python3 $(PF)/fig6_measured_corr.py
fig7:
	python3 $(PF)/fig7_correct_key_corr.py
fig8:
	python3 $(PF)/fig8_prince_transitions.py
tables:
	python3 analysis/aes_glitch_split.py
	python3 analysis/combined_units_20261010/combined_cpa_20261010.py
	python3 analysis/prince_residual_control.py
rootcause:
	cd aes_naive_sca_L1L2L3_2026-07-27/sca && python3 rootcause_aes.py
silicon:
	python3 silicon/plot_silicon.py
