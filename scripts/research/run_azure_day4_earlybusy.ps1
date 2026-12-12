$ErrorActionPreference='Stop'
foreach($day in (Get-Content results/predictor_investigation/azure_day4/days.json -Raw | ConvertFrom-Json)){
$folder="results/predictor_investigation/online_holdout_$day"
if (!$?) {throw 'run failed'}
if ($LASTEXITCODE) {throw 'validation failed'}
./scripts/research/run_forecast_validation.ps1 -Day $day -Label unseen_cap4 -Model robust_guard -StablePlanning -ReadOnlyUnderload -UnderloadDemandAdmission -UnderloadDemandSources -CollectVmDemand -PostTransferReview -GlobalPacking -FluidCpu -ForecastRule step -ForecastRiskThreshold 1 -RiskMode blend_lad -DestinationRanking forecast_plan -VmSelection mmt -RiskThreshold 0.95 -ForecastEvacuationOnly -MaxEvacuationVms 4 -FullDay -AuditMetrics -AuditCpuDemand -AuditPlacement -AuditPower -DecisionAudit -ExactWindow -AuditForecasts -WorkloadManifests "$folder/manifests" -Scenario heavy
if (!$?) {throw 'run failed'}
python -B scripts/research/check_capacity_model.py "$folder/unseen_cap4" --output "results/predictor_investigation/azure_day4/${day}_cap4_checks.json"
if ($LASTEXITCODE) {throw 'validation failed'}
./scripts/research/run_forecast_validation.ps1 -Day $day -Label unseen_earlybusy -Model robust_guard -StablePlanning -ReadOnlyUnderload -UnderloadDemandAdmission -UnderloadDemandSources -CollectVmDemand -PostTransferReview -GlobalPacking -FluidCpu -ForecastRule step -ForecastRiskThreshold 1 -RiskMode blend_lad -DestinationRanking forecast_plan -VmSelection mmt -RiskThreshold 0.95 -ForecastEvacuationOnly -ForecastTieOnly -PhysicalTrigger -CheckReserve -WaitForPlan -SpreadForecast -FirstShutdown -FitRelief -SelectiveRelief -EarnedRelief -SafeFourth -ForecastFifth -FifthHeadroom -EarlyBusyRelief -TriggerMargin -MaxEvacuationVms 4 -FullDay -AuditMetrics -AuditCpuDemand -AuditPlacement -AuditPower -DecisionAudit -ExactWindow -AuditForecasts -WorkloadManifests "$folder/manifests" -Scenario heavy
if (!$?) {throw 'run failed'}
python -B scripts/research/check_capacity_model.py "$folder/unseen_earlybusy" --control "$folder/unseen_cap4" --output "results/predictor_investigation/azure_day4/${day}_earlybusy_checks.json"
if ($LASTEXITCODE) {throw 'validation failed'}
}

python -B scripts/research/azure_day2.py compare earlybusy --day4
if ($LASTEXITCODE) {throw 'comparison failed'}
