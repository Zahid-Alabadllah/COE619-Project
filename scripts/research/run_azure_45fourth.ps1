param([switch]$CheckResidualDemand)

$ErrorActionPreference='Stop'
$label = if ($CheckResidualDemand) { 'residual_cpu' } else { 'unseen_45fourth' }
$auditLabel = if ($CheckResidualDemand) { 'residual_cpu' } else { '45fourth' }
foreach($day in (Get-Content results/predictor_investigation/azure_day4/days.json -Raw | ConvertFrom-Json)){
$folder="results/predictor_investigation/online_holdout_$day"
./scripts/research/run_forecast_validation.ps1 -Day $day -Label $label -CheckResidualDemand:$CheckResidualDemand -Model robust_guard -StablePlanning -ReadOnlyUnderload -UnderloadDemandAdmission -UnderloadDemandSources -CollectVmDemand -PostTransferReview -GlobalPacking -FluidCpu -ForecastRule step -ForecastRiskThreshold 1 -RiskMode blend_lad -DestinationRanking forecast_plan -VmSelection mmt -RiskThreshold 0.95 -ForecastEvacuationOnly -ForecastTieOnly -PhysicalTrigger -CheckReserve -WaitForPlan -SpreadForecast -FirstShutdown -FitRelief -SelectiveRelief -EarnedRelief -SafeFourth -ForecastFifth -FifthHeadroom -EarlyBusyRelief -HourDemandGuard -HourDemandFourthOnly -HourDemandSteps 9 -TriggerMargin -MaxEvacuationVms 4 -FullDay -AuditMetrics -AuditCpuDemand -AuditPlacement -AuditPower -DecisionAudit -ExactWindow -AuditForecasts -WorkloadManifests "$folder/manifests" -Scenario heavy
if (!$? -or $LASTEXITCODE) {throw 'run failed'}
python -B scripts/research/check_capacity_model.py "$folder/$label" --control "$folder/unseen_cap4" --output "results/predictor_investigation/azure_day4/${day}_${auditLabel}_checks.json"
if ($LASTEXITCODE) {throw 'validation failed'}
}
