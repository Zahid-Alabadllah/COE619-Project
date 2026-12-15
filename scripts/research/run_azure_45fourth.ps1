param(
    [switch]$CheckResidualDemand,
    [switch]$FullRamHistory,
    [switch]$FullFifthHistory,
    [ValidateRange(3,5)][int]$FullFourthHistorySteps = 5,
    [switch]$ReliefTargetHistory,
    [ValidateRange(1,4)][int]$OpenHistorySteps = 4,
    [switch]$Day5,
    [switch]$Day6,
    [switch]$Day7
)

if (@($Day5, $Day6, $Day7).Where({$_}).Count -gt 1) { throw 'Choose one workload day' }
if ($Day7) {
    $FullFifthHistory = $true
    $FullFourthHistorySteps = 4
    $OpenHistorySteps = 2
    $ReliefTargetHistory = $true
    $development = Get-Content results/predictor_investigation/azure_day6/history_variants.json -Raw | ConvertFrom-Json
    foreach ($key in '20190550','20190565','20190580') {
        if ($development.$key.residual_fullfourth4.passed -ne $true) { throw "Development gate failed for $key" }
    }
    python -B scripts/research/check_azure_day4_disjoint.py --day7
    if ($LASTEXITCODE) { throw 'Trace verification failed' }
}
if ($Day6) { $ReliefTargetHistory = $true }
if ($ReliefTargetHistory) { $FullRamHistory = $true }
if ($FullRamHistory) { $CheckResidualDemand = $true }
if ($Day5 -and !$FullRamHistory) { throw 'Day 5 is reserved for the frozen RAM history rule' }
$cohort = if ($Day7) { 'azure_day7' } elseif ($Day6) { 'azure_day6' } elseif ($Day5) { 'azure_day5' } else { 'azure_day4' }
$evidence = "results/predictor_investigation/$cohort"
$steps = if ($FullRamHistory) { 4 } else { 9 }
$ErrorActionPreference="Stop"
$label = if ($ReliefTargetHistory) { 'residual_targethistory' } elseif ($FullRamHistory) { 'residual_fullram' } elseif ($CheckResidualDemand) { 'residual_cpu' } else { 'unseen_45fourth' }
if ($OpenHistorySteps -lt 4) {
    if (!$Day6 -and !$Day7) { throw 'The shorter history experiment requires day 6 or day 7' }
    $label = "residual_open$OpenHistorySteps"
}
if ($FullFifthHistory) {
    if (!$Day6 -and !$Day7) { throw 'Five-VM placement history requires day 6 or day 7' }
    $label = "residual_fullfifth$OpenHistorySteps"
    if ($FullFourthHistorySteps -ne 5) { $label = "residual_fullfourth$FullFourthHistorySteps" }
}
$auditLabel = if ($FullRamHistory) { $label } elseif ($CheckResidualDemand) { "residual_cpu" } else { "45fourth" }
if ($Day6) {
    $development = Get-Content results/predictor_investigation/azure_day5/relief_target_history.json -Raw | ConvertFrom-Json
    foreach ($key in '20190350','20190365','20190380','20190450','20190465','20190480') {
        if ($development.runs.$key.passed -ne $true) { throw "Development gate failed for $key" }
    }
    python -B scripts/research/check_azure_day4_disjoint.py --day6
    if ($LASTEXITCODE) { throw 'Trace verification failed' }
}
if ($Day5) {
    $development = Get-Content results/predictor_investigation/azure_day4/residual_fullram_comparison.json -Raw | ConvertFrom-Json
    foreach ($key in '20190350','20190365','20190380') {
        if ($development.$key.passed -ne $true) { throw "Development gate failed for $key" }
    }
    python -B scripts/research/check_azure_day4_disjoint.py --day5
    if ($LASTEXITCODE) { throw 'Trace verification failed' }
}
foreach ($day in (Get-Content "$evidence/days.json" -Raw | ConvertFrom-Json)) {
    $folder = "results/predictor_investigation/online_holdout_$day"
    $common = @{
        Day = $day
        Model = 'robust_guard'
        StablePlanning = $true
        ReadOnlyUnderload = $true
        UnderloadDemandAdmission = $true
        UnderloadDemandSources = $true
        CollectVmDemand = $true
        PostTransferReview = $true
        GlobalPacking = $true
        FluidCpu = $true
        ForecastRule = 'step'
        ForecastRiskThreshold = 1
        RiskMode = 'blend_lad'
        DestinationRanking = 'forecast_plan'
        VmSelection = 'mmt'
        RiskThreshold = 0.95
        ForecastEvacuationOnly = $true
        MaxEvacuationVms = 4
        FullDay = $true
        AuditMetrics = $true
        AuditCpuDemand = $true
        AuditPlacement = $true
        AuditPower = $true
        DecisionAudit = $true
        ExactWindow = $true
        AuditForecasts = $true
        WorkloadManifests = "$folder/manifests"
        Scenario = 'heavy'
    }
    if ((($Day6 -or $Day7) -and !(Test-Path "$folder/unseen_cap4/invariants.json")) -or ($Day5 -and !$ReliefTargetHistory)) {
        ./scripts/research/run_forecast_validation.ps1 @common -Label unseen_cap4
        if (!$? -or $LASTEXITCODE) { throw 'Baseline simulation failed' }
        python -B scripts/research/check_capacity_model.py "$folder/unseen_cap4" --output "$evidence/${day}_cap4_checks.json"
        if ($LASTEXITCODE) { throw 'Baseline validation failed' }
    }
    $candidate = @{
        CheckResidualDemand = $CheckResidualDemand
        ForecastTieOnly = $true
        PhysicalTrigger = $true
        CheckReserve = $true
        WaitForPlan = $true
        SpreadForecast = $true
        FirstShutdown = $true
        FitRelief = $true
        SelectiveRelief = $true
        EarnedRelief = $true
        SafeFourth = $true
        ForecastFifth = $true
        FifthHeadroom = $true
        EarlyBusyRelief = $true
        HourDemandGuard = $true
        HourDemandFourthOnly = $true
        HourDemandSteps = $steps
        FullRamHistory = $FullRamHistory
        FullFifthHistory = $FullFifthHistory
        FullFourthHistorySteps = $FullFourthHistorySteps
        ReliefTargetHistory = $ReliefTargetHistory
        OpenHistorySteps = $OpenHistorySteps
        TriggerMargin = $true
    }
    ./scripts/research/run_forecast_validation.ps1 @common @candidate -Label $label
    if (!$? -or $LASTEXITCODE) { throw 'Candidate simulation failed' }
    python -B scripts/research/check_capacity_model.py "$folder/$label" --control "$folder/unseen_cap4" --output "$evidence/${day}_${auditLabel}_checks.json"
    if ($LASTEXITCODE) { throw 'Candidate validation failed' }
}
if ($FullRamHistory -and !$ReliefTargetHistory) {
    python -B scripts/research/compare_azure_history.py $cohort
    if ($LASTEXITCODE) { throw 'Comparison failed' }
}
