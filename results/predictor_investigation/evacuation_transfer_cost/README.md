# Can we save energy and still get the work done?

**Yes, on both days we tested.** Compared with the current rule, the new rule saved a little energy, moved fewer virtual machines (VMs), and completed slightly more of the requested work.

## What changed?

To switch off a server, we first have to move all its VMs elsewhere. Moving five VMs together caused the biggest increase in CPU work lost during transfers.

The new rule skips a server if switching it off would require moving more than four VMs. It can still move VMs to help an overloaded server.

## How much did it help?

We ran the same 16 VMs for 24 hours under each rule. The dates refer to the original PlanetLab CPU recordings.

| Recording | Energy saved | Less time running across all servers | VM moves, current → new |
| --- | ---: | ---: | ---: |
| April 11, 2011 | 0.44% | 30 minutes | 403 → 387 |
| April 12, 2011 | 0.16% | 10 minutes | 336 → 293 |

Both rules completed more than 99.97% of the requested CPU work. The new rule improved that figure slightly on both days.

## Did the forecast help?

We kept the four-VM limit and tested the same planner twice. One version used current CPU readings. The other predicted CPU needs five minutes ahead.

**The forecast helped complete more work on both days.** It saved energy on April 12 but used slightly more on April 11. Only part of the result can be credited to forecasting.

**Next test:** We chose the limit after studying these two days. We need to try it on different days to see whether the savings hold up.

<details>
<summary>Exact results for each rule</summary>

CPU work missed is the share of requested processing the VMs did not receive. Lower is better in both columns.

| Recording | Rule | Energy (kWh) | CPU work missed |
| --- | --- | ---: | ---: |
| April 11 | Current rule | 20.1470 | 0.02391% |
| April 11 | Four-VM limit without forecast | 20.0298 | 0.02372% |
| April 11 | Four-VM limit with forecast | 20.0584 | 0.02268% |
| April 12 | Current rule | 18.8299 | 0.01769% |
| April 12 | Four-VM limit without forecast | 18.8886 | 0.01663% |
| April 12 | Four-VM limit with forecast | 18.8005 | 0.01582% |

All 18 additional simulations passed the power, placement and CPU work checks. See the [April 11 records](20110411.json) and [April 12 records](20110412.json).

</details>

<details>
<summary>How to repeat the tests</summary>

Run the following PowerShell command from the repository root for each day (20110411, 20110412) and variant using a fresh label. The example is for cap4. For cap4_now use current risk mode. For lowcost replace -MaxEvacuationVms 4 with -LowTransferCost. The original controls are archived at commit 1377dc2.

```powershell
$day = '20110411'
$folder = "results/predictor_investigation/online_holdout_$day"
./scripts/research/run_forecast_validation.ps1 -Day $day -Label repeat_cap4 -Model robust_guard -StablePlanning -ReadOnlyUnderload -UnderloadDemandAdmission -UnderloadDemandSources -CollectVmDemand -PostTransferReview -GlobalPacking -FluidCpu -ForecastRule step -ForecastRiskThreshold 1 -RiskMode blend_lad -DestinationRanking forecast_plan -VmSelection mmt -RiskThreshold 0.95 -ForecastEvacuationOnly -MaxEvacuationVms 4 -FullDay -AuditMetrics -AuditCpuDemand -AuditPlacement -AuditPower -DecisionAudit -ExactWindow -AuditForecasts -WorkloadManifests "$folder/manifests" -Scenario heavy
python -B scripts/research/check_capacity_model.py "$folder/repeat_cap4" --control "$folder/heavy_validation_current" --output "target/repeat_${day}_checks.json"
```

Rebuild the event lists and comparisons from the archived runs with `python -B scripts/research/audit_plan_transfers.py`. The original lowcost verification files use the name YYYYMMDD_checks.json.

</details>
