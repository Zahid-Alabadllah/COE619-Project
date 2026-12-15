param(
    [switch]$CheckResidualDemand,
    [switch]$FullRamHistory,
    [switch]$FullFifthHistory,
    [ValidateRange(2,5)][int]$FullFourthHistorySteps = 5,
    [switch]$ReliefTargetHistory,
    [ValidateRange(1,4)][int]$OpenHistorySteps = 4,
    [switch]$Day5,
    [switch]$Day6,
    [switch]$Day7,
    [switch]$Day8,
    [switch]$Day9,
    [switch]$Day10,
    [ValidateRange(2,4)][int]$Day10FourthHistorySteps = 4,
    [ValidateRange(2,5)][int]$Day10FifthHistorySteps = 5,
    [switch]$EarlyResidualDemand,
    [switch]$ResidualForecastHeadroom,
    [switch]$AllowOneFullFourthOutlier,
    [switch]$ForecastPeakTie,
    [switch]$LargeBatchPeakTie,
    [switch]$LowDemandFourthHistory,
    [switch]$RecentPeakTie,
    [switch]$BusyPeakTie,
    [switch]$BusyPeakTransferCost,
    [ValidateRange(0.80,0.90)][double]$BusyPeakFraction = 0.90,
    [ValidateRange(0,5)][int]$FullThirdHistorySteps = 0,
    [switch]$Day7Retest,
    [switch]$OrderFourthByRisk,
    [switch]$SearchFourthDestinations
)

if (@($Day5, $Day6, $Day7, $Day7Retest, $Day8, $Day9, $Day10).Where({$_}).Count -gt 1) { throw 'Choose one workload day' }
if ($Day9 -or $Day10) {
    $FullThirdHistorySteps = 3
    $SearchFourthDestinations = $true
    $FullFifthHistory = $true
    $FullFourthHistorySteps = if ($Day10) { $Day10FourthHistorySteps } else { 4 }
    $OpenHistorySteps = 2
    $ReliefTargetHistory = $true
    if ($Day10) { $ResidualForecastHeadroom = $true }
    $developmentDay = if ($Day10) { 'azure_day9' } else { 'azure_day8' }
    $developmentLabel = if ($Day10) { 'residual_cpuheadroom' } else { 'residual_fullthird3' }
    $development = Get-Content "results/predictor_investigation/$developmentDay/history_variants.json" -Raw | ConvertFrom-Json
    foreach ($entry in $development.PSObject.Properties) {
        if ($entry.Value.$developmentLabel.passed -ne $true) { throw "Development gate failed for $($entry.Name)" }
    }
    $validationFlag = if ($Day10) { '--day10' } else { '--day9' }
    python -B scripts/research/check_azure_day4_disjoint.py $validationFlag
    if ($LASTEXITCODE) { throw 'Trace verification failed' }
}
if ($Day8) {
    $SearchFourthDestinations = $true
    $FullFifthHistory = $true
    $FullFourthHistorySteps = 4
    $OpenHistorySteps = 2
    $ReliefTargetHistory = $true
    $development = Get-Content results/predictor_investigation/azure_day7/history_variants.json -Raw | ConvertFrom-Json
    foreach ($key in '20190650','20190665','20190680') {
        if ($development.$key.residual_fourthsearch.passed -ne $true) { throw "Development gate failed for $key" }
    }
    python -B scripts/research/check_azure_day4_disjoint.py --day8
    if ($LASTEXITCODE) { throw 'Trace verification failed' }
}
if ($Day7Retest) {
    $FullFifthHistory = $true
    $FullFourthHistorySteps = if ($OrderFourthByRisk -or $SearchFourthDestinations) { 4 } else { 3 }
    $OpenHistorySteps = 2
    $ReliefTargetHistory = $true
    python -B scripts/research/check_azure_day4_disjoint.py --day7
    if ($LASTEXITCODE) { throw 'Trace verification failed' }
}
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
$cohort = if ($Day10) { 'azure_day10' } elseif ($Day9) { 'azure_day9' } elseif ($Day8) { 'azure_day8' } elseif ($Day7 -or $Day7Retest) { 'azure_day7' } elseif ($Day6) { 'azure_day6' } elseif ($Day5) { 'azure_day5' } else { 'azure_day4' }
$evidence = "results/predictor_investigation/$cohort"
$steps = if ($FullRamHistory) { 4 } else { 9 }
$ErrorActionPreference="Stop"
$label = if ($ReliefTargetHistory) { 'residual_targethistory' } elseif ($FullRamHistory) { 'residual_fullram' } elseif ($CheckResidualDemand) { 'residual_cpu' } else { 'unseen_45fourth' }
if ($OpenHistorySteps -lt 4) {
    if (!$Day6 -and !$Day7 -and !$Day7Retest -and !$Day8 -and !$Day9 -and !$Day10) { throw 'The shorter history experiment requires day 6 or later' }
    $label = "residual_open$OpenHistorySteps"
}
if ($FullFifthHistory) {
    if (!$Day6 -and !$Day7 -and !$Day7Retest -and !$Day8 -and !$Day9 -and !$Day10) { throw 'Five-VM placement history requires day 6 or later' }
    $label = "residual_fullfifth$OpenHistorySteps"
    if ($FullFourthHistorySteps -ne 5) { $label = "residual_fullfourth$FullFourthHistorySteps" }
}
$auditLabel = if ($FullRamHistory) { $label } elseif ($CheckResidualDemand) { "residual_cpu" } else { "45fourth" }
if ($OrderFourthByRisk) {
    if (!$Day7Retest) { throw 'Risk ordering uses the day-7 retest' }
    $label = 'residual_fourthrisk'
    $auditLabel = $label
}
if ($SearchFourthDestinations) {
    if (!$Day7Retest -and !$Day8 -and !$Day9 -and !$Day10) { throw 'Alternative destinations require the day-7 retest or later' }
    $label = 'residual_fourthsearch'
    $auditLabel = $label
}
if ($FullThirdHistorySteps -gt 0) {
    if (!$Day8 -and !$Day9 -and !$Day10) { throw 'Three-VM history requires day 8 or later' }
    $label = "residual_fullthird$FullThirdHistorySteps"
    $auditLabel = $label
}
if ($EarlyResidualDemand) {
    if (!$Day9) { throw 'Early residual demand uses the day-9 retest' }
    $label = 'residual_earlycpu'
    $auditLabel = $label
}
if ($ResidualForecastHeadroom) {
    if ((!$Day9 -and !$Day10) -or $EarlyResidualDemand) { throw 'Forecast headroom requires day 9 or 10 with normal relief timing' }
    $label = 'residual_cpuheadroom'
    if ($Day10 -and $Day10FourthHistorySteps -lt 4) {
        $label = "residual_day10_fourth$Day10FourthHistorySteps"
    }
    if ($Day10 -and $Day10FifthHistorySteps -lt 5) {
        if ($Day10FourthHistorySteps -lt 4) { throw 'Test one history change at a time' }
        $label = "residual_day10_fifth$Day10FifthHistorySteps"
    }
    $auditLabel = $label
}
if ($AllowOneFullFourthOutlier) {
    if (!$Day10 -or $Day10FourthHistorySteps -ne 4 -or $Day10FifthHistorySteps -ne 5) {
        throw 'The outlier comparison keeps the frozen day-10 history windows'
    }
    $label = 'residual_day10_outlier'
    $auditLabel = $label
}
if ($LargeBatchPeakTie -or $RecentPeakTie -or $BusyPeakTie) { $ForecastPeakTie = $true }
if ($ForecastPeakTie) {
    if (!$Day10 -or $Day10FourthHistorySteps -ne 4 -or $Day10FifthHistorySteps -ne 5) {
        throw 'Test the forecast tie-break with the frozen day-10 history windows'
    }
    $label = 'residual_day10_peaktie'
    if ($LargeBatchPeakTie) { $label = 'residual_day10_largepeaktie' }
    if ($RecentPeakTie) { $label = 'residual_day10_recentpeaktie' }
    if ($BusyPeakTie) { $label = 'residual_day10_busypeaktie' }
    if ($BusyPeakTie -and $BusyPeakFraction -ne 0.90) { $label += [int]($BusyPeakFraction * 100) }
    if ($AllowOneFullFourthOutlier) { $label += '_outlier' }
    if ($BusyPeakTransferCost) { $label += '_cost' }
    $auditLabel = $label
}
if ($LowDemandFourthHistory) {
    if (!$Day10 -or $ForecastPeakTie -or $AllowOneFullFourthOutlier -or
        $Day10FourthHistorySteps -ne 4 -or $Day10FifthHistorySteps -ne 5) {
        throw 'Low-demand history uses the frozen day-10 comparison'
    }
    $label = 'residual_day10_lowhistory'
    $auditLabel = $label
}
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
    if ((($Day6 -or $Day7 -or $Day8 -or $Day9 -or $Day10) -and !(Test-Path "$folder/unseen_cap4/invariants.json")) -or ($Day5 -and !$ReliefTargetHistory)) {
        ./scripts/research/run_forecast_validation.ps1 @common -Label unseen_cap4
        if (!$? -or $LASTEXITCODE) { throw 'Baseline simulation failed' }
        python -B scripts/research/check_capacity_model.py "$folder/unseen_cap4" --output "$evidence/${day}_cap4_checks.json"
        if ($LASTEXITCODE) { throw 'Baseline validation failed' }
    }
    $candidate = @{
        CheckResidualDemand = $CheckResidualDemand
        EarlyResidualDemand = $EarlyResidualDemand
        ResidualForecastHeadroom = $ResidualForecastHeadroom
        ForecastPeakTie = $ForecastPeakTie
        LargeBatchPeakTie = $LargeBatchPeakTie
        LowDemandFourthHistory = $LowDemandFourthHistory
        RecentPeakTie = $RecentPeakTie
        BusyPeakTie = $BusyPeakTie
        LowTransferCost = $BusyPeakTransferCost
        BusyPeakFraction = $BusyPeakFraction
        AllowOneFullFourthOutlier = $AllowOneFullFourthOutlier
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
        FullFifthHistorySteps = $Day10FifthHistorySteps
        FullThirdHistorySteps = $FullThirdHistorySteps
        OrderFourthByRisk = $OrderFourthByRisk
        SearchFourthDestinations = $SearchFourthDestinations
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
