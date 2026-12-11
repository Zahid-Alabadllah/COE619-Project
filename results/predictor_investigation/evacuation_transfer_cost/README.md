# Which transfers increased CPU loss?

These are development tests on the same two 24-hour PlanetLab workloads used to identify the problem. Each day has 16 VMs. The four-VM limit was chosen after inspecting both days. Independent validation is still needed.

## What happened

The original whole-plan rule increased five-VM batches from 7 to 32 on April 11 and from 8 to 21 on April 12. In every one of those batches, all five residents left the same source together. The extra copying cost in that group was about 53,707 and 26,876 million instructions respectively. Changes in other groups partly offset those increases. Very quick repeat moves fell on April 11 and rose on April 12.

For each VM, the audit matches the source and the time spent transferring to the logged CPU work intervals. The scheduler first shares available CPU, then deducts 10% of that allocation during copying. The direct copy penalty is therefore one ninth of the delivered work during the transfer. Other CPU shortage is counted separately. The difference between two schedules includes later changes in placement. The audit can identify which transfers cost CPU directly, but cannot assign every later shortage to a single earlier decision.

## What changed

- **current** uses the existing planner and current CPU use.
- **planscore** searches complete plans and uses the five-minute forecast.
- **lowcost** breaks ties in projected server time by preferring less busy VMs with less memory to copy. It met all three goals only on April 12.
- **cap4** skips a source with more than four VMs when trying to empty a server. It retains the original whole-plan score, allows mandatory overload relief and does not limit the total moves across different servers.
- **cap4_now** searches the same plans with the same limit and uses current CPU demand in place of the five-minute forecast.

The per-day JSON files report CPU work missed as a percentage of requested work, total powered server-hours, energy, migration counts and loss by VM and batch size. Each compressed event list identifies the VM, source, destination, start and finish times in simulated seconds. A repeat starts less than 300 seconds after the same VM finished moving.

## Reproduction

Run the following PowerShell command from the repository root for each day (20110411, 20110412) and variant using a fresh label. The example is for cap4. For cap4_now use current risk mode. For lowcost replace -MaxEvacuationVms 4 with -LowTransferCost. The original controls are archived at commit 1377dc2.

```powershell
$day = '20110411'
$folder = "results/predictor_investigation/online_holdout_$day"
./scripts/research/run_forecast_validation.ps1 -Day $day -Label repeat_cap4 -Model robust_guard -StablePlanning -ReadOnlyUnderload -UnderloadDemandAdmission -UnderloadDemandSources -CollectVmDemand -PostTransferReview -GlobalPacking -FluidCpu -ForecastRule step -ForecastRiskThreshold 1 -RiskMode blend_lad -DestinationRanking forecast_plan -VmSelection mmt -RiskThreshold 0.95 -ForecastEvacuationOnly -MaxEvacuationVms 4 -FullDay -AuditMetrics -AuditCpuDemand -AuditPlacement -AuditPower -DecisionAudit -ExactWindow -AuditForecasts -WorkloadManifests "$folder/manifests" -Scenario heavy
python -B scripts/research/check_capacity_model.py "$folder/repeat_cap4" --control "$folder/heavy_validation_current" --output "target/repeat_${day}_checks.json"
```

Rebuild the event lists and comparisons from the archived runs with `python -B scripts/research/audit_plan_transfers.py`. The original lowcost verification files use the name YYYYMMDD_checks.json.

## 2026-12-11 | Limiting large VM transfers

Moving five VMs together to empty one server was the largest source of extra copying losses on both studied days. Skipping optional evacuations of more than four VMs while keeping overload relief available eliminated these five-VM batches. Against the current rule, the forecast planner with that limit achieved the following results.

| PlanetLab day | Powered server-minutes saved | Energy saved | Requested CPU work missed, current to limited | Migrations |
| --- | ---: | ---: | ---: | ---: |
| April 11, 2011 | 30.38 | 0.440% | 0.023914% to 0.022679% | 403 to 387 |
| April 12, 2011 | 10.11 | 0.156% | 0.017691% to 0.015815% | 336 to 293 |

With the same plan search and four-VM limit, using current CPU instead of forecasts saved 0.581% on April 11 and used 0.312% more energy on April 12 versus the original rule. Forecasting improved CPU delivery on both days and improved energy only on April 12 versus that matched control. All 18 added simulations passed placement, power and work checks. THR and IQR results matched the archived controls. This is development evidence. Freeze the limit and validate on other days before adoption. Evidence is in results/predictor_investigation/evacuation_transfer_cost.
