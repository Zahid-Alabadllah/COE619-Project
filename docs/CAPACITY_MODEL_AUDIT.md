# CPU sharing and predictive risk study

**Latest qualification, temporal audit:** the original fluid workload applied a new CPU reading retrospectively to elapsed work. At a 300-second rise from 500 to 1,500 MIPS, expected prior work is 149,950 MI but the framework reports 449,750 MI. A repaired model now separates elapsed execution from current observations. Six known-integral fixtures and a complete three-policy smoke pass; full comparisons still need rerunning. Earlier fluid runs remain historical allocation/power comparisons, not final time-consistent validation. Forecast replay and zero-off-host checks alone do not establish correct elapsed work.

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

## Complete-sequence forecast check

`sequence_accuracy.json` scores every eligible five-minute target in fixed consecutive groups of four and eight VMs, including final partial groups. Unlike a simulation-moment comparison, it does not drop targets because migrations changed the host membership. Capacity is fixed at 8,000 MIPS per host and 2,000 MIPS per VM. No CPU-sharing or forecast setting was tuned for this check.

After counting the repeated synthetic day/night inputs only once, OLS has lower MAE and RMSE than persistence in all 18 fixed case/group-size comparisons. Relative MAE reduction ranges from 1.99% to 16.17%. These are overlapping group-size views of nine reused case inputs, not 18 statistically independent workloads or proof of general superiority.

The follow-up `sequence_accuracy_onsets.json` separately scores new crossings, excluding readings already above 99%. For the first heavy day with eight-VM groups, unbuffered OLS anticipates 21 of 51 crossings with 16 false warnings. The trend buffer anticipates 50 of 51 with 39 false warnings. Persistence with the same buffer anticipates 49 of 51 with 38 false warnings. On the second heavy day, all three catch both crossings with no false warning. Day/night trend-buffer catches all three crossings but produces 15 false warnings, versus 14 for persistence-buffer. Four-VM groups also show unnecessary buffered warnings where physical overload opportunities are absent. This explains the energy cost of conservative risk control and prevents crediting mostly persistent overload readings as successful early warnings.

The point-accuracy result is promising on these inputs; the buffer's value remains a false-alarm/performance tradeoff. Next work should test the frozen design on truly independent inputs and assess a documented service objective before changing its conservatism. Do not select a margin merely because it makes these energy figures look better.

## First-use VM cohort: generalization remains unresolved

The frozen predictor was then checked on 76 previously unevaluated Bitbrains VMs, selected by file order and timestamp completeness from the next 128 files after the first 512. Model and selection sources were hashed before outcomes. This is a disjoint VM cohort from a previously examined provider, not a completely new provider. CPU percentages were mapped to uniform project VM capacity, not reconstructed provider hardware. [Dataset description and attribution: Bitbrains IT Services, Grid Workloads Archive, Shen, van Beek and Iosup (2015)](https://atlarge-research.com/gwa-t-12/).

The outcome is a failed generalization check for OLS against persistence:

| Fixed group size | Persistence MAE, percentage points | OLS MAE | Past-error selector MAE |
|---|---:|---:|---:|
| 4 VMs | 0.239139 | 0.358691 | 0.258827 |
| 8 VMs | 0.414365 | 0.636691 | 0.453666 |

The secondary selector was preregistered while the archive was downloading, before any new-cohort results existed. For each VM it selects OLS only when its last twenty strictly earlier forecast errors are smaller than persistence, with ten-pair warmup and persistence on ties. This reduces OLS MAE by about 28% on the new cohort but remains worse than persistence. It beats persistence on the 18 reused case/group-size views, while sometimes giving up part of OLS's earlier advantage. It remains offline; no production model was changed or energy gain claimed.

There are no 99% overload targets in this cohort under either fixed grouping. OLS nevertheless makes 14 false warnings per group-size view; trend-buffer makes 62. This data can assess forecast error and false alarms, but cannot validate overload-detection recall or energy savings. The new test scores 5,244 and 2,760 complete targets for the two group sizes. Selection/provenance, normalized inputs, frozen source copies and every outcome are retained in `bitbrains_capacity_frozen`; 610 archive VM files remain unparsed.

The current conclusion is narrower than the earlier reused-data success: OLS improves those PlanetLab/day-night comparisons but does not generalize to this Bitbrains cohort. The simple fallback reduces that weakness without solving it. Further work must distinguish mostly steady low-CPU workloads from trend-driven ones and use another frozen evaluation; this cohort is now examined and cannot be called untouched again.

An offline timing sensitivity then allowed the selector to use the newly completed error at the current issue time. This is causal because that CPU reading is already a model input; a future-perturbation fixture confirms later observations cannot affect earlier forecasts. It improves 5 of 20 case/group-size views and worsens 15. On the now-examined Bitbrains cohort MAE falls to 0.249219/0.436010 percentage points, still above persistence. No Java change was made and the variant was not promoted. Its plan and all results remain in `available_error_plan.json` and `available_error_results.json`. This is a development sensitivity after holdout inspection, not another independent validation.

The post-outcome error diagnosis finds mean group CPU of 3.65% and 6.93% for the two group sizes, with no target above 99%. In four-VM groups, OLS loses to persistence not only on unchanged readings but also when CPU rises or falls. Ten targets account for about 36% of total OLS absolute error. Therefore the generalization failure cannot be explained merely by exact-flat readings. `error_diagnosis.json` preserves every direction bucket and concentration measure. These future-direction labels are explanatory evaluation labels only, never forecasting inputs. No further model was selected from this diagnosis.

## Ideal-information diagnostic: useful headroom exists

An explicitly **non-causal oracle diagnostic** supplied actual trace demand five minutes ahead, using current demand when that target would fall outside the 24-hour window. It is not a usable predictor, a claimed novel model or an optimal-energy bound. Its purpose is to check whether correct future information could help this policy design before further model changes.

In `fluid_oracle_window_diagnostic`, the heavy oracle row uses 19.152267 kWh versus IQR 21.155694, about 9.47% less energy, with 152 versus 299 migrations. Sampled shortfall is zero versus IQR 0.228081%; this still does not prove zero loss at every instant. Day/night uses 8.211722 kWh with 12 moves and zero sampled shortfall. Quiet real groups tie. All 15 policy runs pass power/placement checks and THR/IQR rows exactly match the coherent current-demand control. The preliminary unbounded-horizon oracle run is superseded.

This demonstrates useful ideal-information headroom in the setup. It does not prove an implementable predictor can infer those future values. The causal trend-buffer result remains 21.286396 kWh on heavy load and does not beat IQR there. Next work should target the gap between causal forecasts and this explicitly labeled diagnostic, especially inaccurate warnings and destination choices, while retaining the independent-cohort failure. Never put an oracle row in a presentation as the project's predictive-policy result.

## One margin sensitivity: promising operating point, not universal dominance

The empirical 90th-percentile margin replaces the largest recent underprediction with the nearest-rank 90th percentile. With twenty errors this ignores the two largest. OLS, history length, current 99% trigger, destination guard and all physical rules remain unchanged. This single exploratory choice is not a confidence guarantee, a service standard or an optimized quantile. No quantile grid was searched.

| Heavy input | Policy | Energy kWh | Sampled shortfall % | Migrations |
|---|---|---:|---:|---:|
| 20110420 | THR | 21.661912 | 0.078847 | 246 |
| 20110420 | IQR | 21.155694 | 0.228081 | 299 |
| 20110420 | Trend + empirical margin | 20.800857 | 0.110318 | 124 |
| 20110409 | THR | 24.609028 | 0.044269 | 362 |
| 20110409 | IQR | 22.821098 | 0.188441 | 201 |
| 20110409 | Trend + empirical margin | 22.371754 | 0.136395 | 82 |

The candidate uses 1.68% and 1.97% less energy than IQR and has lower sampled shortfall, but higher saturation. It also uses less energy and makes fewer moves than THR, with greater shortfall. On day/night it uses 8.284303 kWh and ten moves, but sampled shortfall rises to 0.016422%, worse than both baselines. Quiet real cases tie. All inputs are reused development data.

The same-margin persistence ablation uses 20.994870/22.340427 kWh on the two heavy inputs. Trend therefore reduces energy on the first but slightly increases it on the second, while reducing sampled shortfall and migrations on both. Forecast contribution is mixed; do not attribute the entire saving versus THR/IQR to forecasting. The four new batches have 60 policy runs, 120 zero power checks and 60 clean final placements. Independent OLS/quantile calculations replay exactly and THR/IQR controls are unchanged.

A simple mean of the last ten readings was also tested offline on all examined inputs, without changing Java. It improves error on the real PlanetLab groups but worsens day/night and the examined Bitbrains cohort (MAE 0.537226/0.976916 points versus persistence 0.239139/0.414365). It was not promoted as a general solution.

### Measurement and baseline qualifications

An offered-work audit integrates each held trace from the cloudlet's real start to the exact end and compares that offered MI with framework job progress. The signed gap includes migration, contention and numerical/discretization effects. It is our diagnostic, not published PDM or a universal SLA definition. Across 135 checked runs, 29 aggregate gaps are slightly negative; the largest excess is 0.000373% of offered work. Individual VM excesses are retained rather than clipped. This exposes a small numerical floor and prevents treating the simulation counters as exact physical loss.

In heavy oracle output, sampled shortfall is zero but the offered-work gap is 0.017430%. Zero sampled shortfall therefore does not mean zero loss. Candidate heavy offered-work gaps are 0.108532%/0.139536%, versus IQR 0.238767%/0.193834%, with the same stated numerical limitations. `offered_work_audit.json` preserves every signed result.

Our IQR baseline computes its spread from all active-host allocated-CPU history entries, with two-entry warmup and 80% fallback. Entries are event-driven, not guaranteed evenly spaced five-minute samples. The fluid study uses raw desired CPU for every policy's current overload check; the IQR history still measures delivered utilization. These are explicit implementation choices, not a claim to reproduce every detail of Beloglazov and Buyya's evaluation. Baselines remain unchanged in this sensitivity; a future sampling-controlled baseline comparison should be labeled separately.

## Frozen cross-provider simulation before the temporal repair

The next untouched Bitbrains block, files after the first 640, supplied 76 VMs on 2013-08-13 selected only by file order and completeness. Model/physics hashes were frozen before reading outcomes. Three complete 15-policy batches compare current99, trend-q90 and persistence-q90, with THR/IQR repeated unchanged. All power/placement and causal calculation checks pass. The remaining unparsed reserve is 482 VM files.

Three provider groups tie with no moves. In provider group C the trend candidate uses 14.558273 kWh and 37 moves, versus THR 14.325328/12 and IQR 14.412689/31. Current99 uses 14.310625/4; same-margin persistence uses 14.573655/41. Sampled shortfall is identical, 0.169162%, across all these policies. This does not confirm the development energy gain. Group D uses the legacy `heavy` configuration slot but was not selected for high CPU load; summaries and metadata explicitly label the provider groups. The repeated synthetic case is not fresh validation.

The identical burst-loss measurement prompted the temporal fixture described at the top. Treat these data as the frozen pre-repair outcome, retain their source/provenance and do not retune the cohort while calling it untouched. The numerical 90% margin also has only 86.89% descriptive coverage on one issue-selected development group set; it is not a 90% guarantee.

## Time-consistent revision

The repair executes each elapsed interval using its previous CPU demand and physical share, then refreshes current state with zero elapsed time. Explicit five-minute trace events wake idle workloads. A migration completion immediately seeds the destination's new interval; otherwise work between arrival and the next periodic tick disappeared. Both source and destination are refreshed at handoff.

For held demand, energy now uses the preceding state over each interval rather than a trapezoid. Continuous offered/delivered MI replaces the five-minute sampled deficit as the primary fluid-study shortfall. The sampled audit remains available as a diagnostic. Runtime checks require offered MI to match the exact trace integral, delivered MI to agree with framework progress within integer-counter rounding, and energy to equal the linear model's active-idle component plus delivered-CPU component. This is a simulation CPU-work deficit, not a published SLA formula or application latency guarantee. The simplified power model still excludes separate network/copy energy.

Known-integral tests cover rising/falling CPU, contention, wake-up from zero CPU, a fixed migration penalty and a real ownership transfer. All pass. A full day/night smoke with all three policies also passes independent work/energy reconciliation. The original non-fluid default's fifteen rows remain exactly unchanged. Persistent full-day jobs are the validated scope; mixed-job fluid runs are blocked pending separate validation.

Full repaired comparisons will use the already examined inputs with every policy under the same revision. These are repair reruns, not fresh holdouts. Do not compare old and repaired numbers as a model-only improvement.

## Reproduction and safeguards

Use `scripts/research/run_fluid_checks.ps1` for physical sharing, migration ownership, disk reservation, power-gap and numeric planner fixtures. Use `scripts/research/run_forecast_validation.ps1` with the recorded properties in each run's `run.json` for complete comparisons. `check_run_invariants.py` rejects nonzero power/placement failures; `check_capacity_model.py` independently replays issued trend and group-buffer calculations and checks unchanged THR/IQR controls.

The model, experiment runner and validation helpers remain under `scripts/research`; production still has five Java files. The main harness has explicit opt-in research hooks. Runtime overrides are generated under `target` and cleared afterward. The original CloudSim Plus jar is never modified.
