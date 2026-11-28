# CPU sharing and predictive risk study

This is an opt-in research experiment. It is separate from PR2 and the original benchmark. PR2 and `results/experiments.csv` remain historical records.

## Why the original setup gave prediction little room

The original scheduler reserves each VM's maximum CPU capacity. It refuses another VM if those reservations exceed the server's capacity. Every trace is also capped at the VM's own maximum. Therefore, combined CPU demand cannot exceed the server's capacity under those assumptions. Better predictions can still improve forecast accuracy, but there is little real CPU shortage for them to prevent.

Beloglazov and Buyya (2012), section 3, instead allow combined VM demand to exceed host capacity. That is a research assumption, not a universal cloud standard. Their local regression uses tricube weights; our straight-line model is unweighted OLS and is not a reproduction of their LOESS predictor. [Read the free paper](https://beloglazov.info/papers/2012-optimal-algorithms-ccpe.pdf).

## What the separate study changes

- Allow at most twice as much nominal virtual CPU as physical CPU. This 2:1 limit is our experimental choice.
- Keep RAM, bandwidth and storage as hard limits.
- If VMs together request more CPU than exists, share physical CPU in proportion to their demands. Never execute more than the physical capacity.
- Each workload reading specifies absolute desired CPU work and is held for 300 seconds. This avoids scaling demand down twice through the framework's percentage API.
- Keep all jobs alive for the same 24-hour window. Compare energy, migrations, actual work progress, saturation and sampled CPU shortfall.
- Keep incoming VM CPU work at zero until migration completes. Source execution receives the specified migration penalty.

These changes apply equally to THR, IQR and both experimental policy arms. They do not silently replace the original benchmark.

## The candidate in plain English

Fit a line to ten past CPU readings for each VM and look five minutes ahead. Add the VM forecasts to estimate a proposed host's load. Because a line can miss sudden rises, add the largest recent underprediction for that same VM group. Use only already observed errors from the last twenty matching five-minute pairs; require ten pairs before using this buffer.

The buffer is a conservative empirical rule. It is not a confidence level or a guarantee. The 99% limit, ten-point window and buffer settings are project choices. A separate persistence control uses the current CPU reading plus the same error-buffer procedure, to check whether the fitted trend itself helps.

## Measurement corrections

1. **Demand:** the framework's requested-CPU API can shrink with the CPU share already granted. A real execution fixture requesting 1,000 nominal MIPS reports 900 requested and 900 delivered when its VM is granted 1,800 MIPS. Comparing that request against the allocation incorrectly suggests no shortfall. The new study compares nominal trace demand with delivered work.
2. **Time:** the clock listener can expose the previous event time while CPU getters use the current simulation clock. New VM observations use the actual availability time. Earlier observation-based results need that qualification; a replay of incorrectly stamped observations alone cannot prove causal timing.
3. **Sampling:** CPU shortfall is measured at completed host updates, about five minutes apart. It is a sampled approximation, not an exact continuous loss integral. A reported zero does not prove every moment was free of loss.
4. **Migration:** completed outgoing rosters, live transfer flags and incoming disk reservations need consistent handling. The experimental compatibility layer repairs these without changing the dependency jar. A failed migration invalidates the run.
5. **Power:** an empty destination selected by the optimizer must stay on between allocation refresh and incoming-migration registration. Earlier fluid runs missed this gap and recorded CPU on off hosts. Their energy figures are invalid. Valid current runs have zero off-host CPU samples and history entries.
6. **Legacy PDM:** VM execution-time resets during migration can leave the stored PDM at zero. Do not use legacy PDM, SLAV or ESV as proof of performance in this study. Report sampled nominal shortfall, saturation and actual work progress separately.

## Evidence and current interpretation

The first coherent five-case comparison is `fluid_disk_current` versus `fluid_disk_guard`, under `results/predictor_investigation/online_holdout_20110420`. Both retain all jobs for exactly 86,400 seconds. The independent replay verifies the full OLS and past-error buffer calculations, not just selected matched prediction moments.

On day/night, the buffered predictor uses 8.634465 kWh versus THR 9.567684 and IQR 9.713187, with 15 versus 31 and 36 migrations. However, the identical 99% reactive policy uses only 8.166978 kWh and has greater sampled shortfall. Therefore the energy difference versus THR/IQR cannot be credited entirely to prediction. The buffer spends additional energy to reduce risk.

On heavy load, the buffered predictor uses 21.286396 kWh, slightly above IQR's 21.155694. It makes 79 migrations versus IQR's 299 and THR's 246. Its sampled shortfall is 0.033163%, versus IQR 0.228081% and the same 99% reactive policy 0.854794%. This is a promising energy/performance tradeoff, not an across-the-board energy win.

The three quiet real groups tie on energy with no migrations. All inputs have already been inspected, so this is development evidence.

The same-buffer persistence ablation uses 8.998976 kWh and 52 moves on day/night, versus trend's 8.634465 and 15. On heavy load it uses 21.694302 kWh and 198 moves, versus trend's 21.286396 and 79. Trend also has smaller sampled shortfall in both cases. This supports a contribution from the fitted trend beyond simply adding a safety margin.

With settings frozen, the already inspected 20110409 day was evaluated next. Heavy trend uses 23.325542 kWh and 123 moves, versus persistence 24.529832 and 298. Its sampled shortfall is 0.088238%, versus persistence 0.108877%. However, its saturation measure is slightly higher than persistence. IQR still uses less energy at 22.821098 kWh, with greater sampled shortfall of 0.188441%. The forecasting-off control uses 21.510114 kWh but has 1.308315% sampled shortfall. Therefore the cross-day result supports predictive risk control, not prediction-caused energy superiority. The synthetic day/night case is reused exactly and is not a second independent test.

Across both days, six complete arms provide 90 policy runs, 180 zero power checks and 90 clean final-placement checks. Independent Python calculations exactly reproduce 89,788 OLS calculations and all recorded trend/persistence group buffers. These counts include repeated hypothetical planning calls, not distinct operational forecasts or migrations. Fresh independent validation remains necessary before recommending a final model.

## Reproduction and safeguards

Use `scripts/research/run_fluid_checks.ps1` for physical sharing, migration ownership, disk reservation, power-gap and numeric planner fixtures. Use `scripts/research/run_forecast_validation.ps1` with the recorded properties in each run's `run.json` for complete comparisons. `check_run_invariants.py` rejects nonzero power/placement failures; `check_capacity_model.py` independently replays issued trend and group-buffer calculations and checks unchanged THR/IQR controls.

The model, experiment runner and validation helpers remain under `scripts/research`; production still has five Java files. The main harness has explicit opt-in research hooks. Runtime overrides are generated under `target` and cleared afterward. The original CloudSim Plus jar is never modified.
