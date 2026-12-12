$ErrorActionPreference='Stop'
foreach($day in (Get-Content results/predictor_investigation/azure_day3/days.json -Raw | ConvertFrom-Json)){
$folder="results/predictor_investigation/online_holdout_$day"
if (Test-Path "results/predictor_investigation/azure_day3/${day}_active4_checks.json") { continue }
./scripts/research/run_forecast_validation.ps1 -Day $day -Label unseen_active4 -Model robust_guard -StablePlanning -ReadOnlyUnderload -UnderloadDemandAdmission -UnderloadDemandSources -CollectVmDemand -PostTransferReview -GlobalPacking -FluidCpu -ForecastRule step -ForecastRiskThreshold 1 -RiskMode blend_lad -DestinationRanking forecast_plan -VmSelection mmt -RiskThreshold 0.95 -ForecastEvacuationOnly -ForecastTieOnly -PhysicalTrigger -CheckReserve -WaitForPlan -SpreadForecast -FirstShutdown -FitRelief -SelectiveRelief -EarnedRelief -SafeFourth -FourthActiveOnly -TriggerMargin -MaxEvacuationVms 4 -FullDay -AuditMetrics -AuditCpuDemand -AuditPlacement -AuditPower -DecisionAudit -ExactWindow -AuditForecasts -WorkloadManifests "$folder/manifests" -Scenario heavy
if (!$? -or $LASTEXITCODE) {throw 'run failed'}
python -B scripts/research/check_capacity_model.py "$folder/unseen_active4" --control "$folder/unseen_cap4" --output "results/predictor_investigation/azure_day3/${day}_active4_checks.json"
if ($LASTEXITCODE) {throw 'validation failed'}
}
