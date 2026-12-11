$ErrorActionPreference = 'Stop'
$variants = [ordered]@{
    spread = @{}
    guard = @{GuardLargeBatch=$true}
    first = @{FirstShutdown=$true}
    early = @{FirstShutdown=$true;TriggerMargin=$true}
    relief = @{FirstShutdown=$true}
}
foreach($variant in $variants.Keys) {
    $extra = $variants[$variant]
    $selection = if ($variant -eq 'relief') { 'current' } else { 'mmt' }
    foreach($day in (Get-Content results/predictor_investigation/azure_day2/days.json -Raw | ConvertFrom-Json)){
        $folder="results/predictor_investigation/online_holdout_$day"
        ./scripts/research/run_forecast_validation.ps1 -Day $day -Label "unseen_$variant" -Model robust_guard -StablePlanning -ReadOnlyUnderload -UnderloadDemandAdmission -UnderloadDemandSources -CollectVmDemand -PostTransferReview -GlobalPacking -FluidCpu -ForecastRule step -ForecastRiskThreshold 1 -RiskMode blend_lad -DestinationRanking forecast_plan -VmSelection $selection -RiskThreshold 0.95 -ForecastEvacuationOnly -ForecastTieOnly -PhysicalTrigger -CheckReserve -WaitForPlan -SpreadForecast @extra -MaxEvacuationVms 4 -FullDay -AuditMetrics -AuditCpuDemand -AuditPlacement -AuditPower -DecisionAudit -ExactWindow -AuditForecasts -WorkloadManifests "$folder/manifests" -Scenario heavy
        if (!$? -or $LASTEXITCODE) {throw 'run failed'}
        python -B scripts/research/check_capacity_model.py "$folder/unseen_$variant" --control "$folder/unseen_cap4" --output "results/predictor_investigation/azure_day2/${day}_${variant}_checks.json"
        if ($LASTEXITCODE) {throw 'validation failed'}
    }
}
python -B scripts/research/audit_azure_day2.py
if ($LASTEXITCODE) {throw 'audit failed'}
