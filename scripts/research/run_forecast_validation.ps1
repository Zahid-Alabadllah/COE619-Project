param(
    [Parameter(Mandatory=$true)][ValidatePattern('^20[0-9]{6}$')][string]$Day,
    [ValidateSet('online','half','control','online_guard','mean_guard','robust_guard')][string]$Model = 'online',
    [string]$Label = '',
    [switch]$CheckResidualDemand,
    [switch]$EarlyResidualDemand,
    [switch]$ResidualForecastHeadroom,
    [switch]$ForecastPeakTie,
    [switch]$LargeBatchPeakTie,
    [switch]$LowDemandFourthHistory,
    [switch]$RecentPeakTie,
    [switch]$BusyPeakTie,
    [ValidateRange(0.80,0.90)][double]$BusyPeakFraction = 0.90,
    [switch]$AllowOneFullFourthOutlier,
    [switch]$StallHistory,
    [switch]$FullRamHistory,
    [switch]$FullFifthHistory,
    [ValidateRange(2,5)][int]$FullFifthHistorySteps = 5,
    [ValidateRange(0,5)][int]$FullThirdHistorySteps = 0,
    [switch]$OrderFourthByRisk,
    [switch]$SearchFourthDestinations,
    [ValidateRange(2,5)][int]$FullFourthHistorySteps = 5,
    [switch]$ReliefTargetHistory,
    [ValidateRange(1,4)][int]$OpenHistorySteps = 4,
    [ValidatePattern('^[0-9]+(,[0-9]+/[0-9]+/[0-9]+)+$')][string]$TransferReplay,
    [switch]$StablePlanning,
    [switch]$ReadOnlyUnderload,
    [switch]$UnderloadDemandAdmission,
    [switch]$UnderloadDemandSources,
    [switch]$VmGroupAdmission,
    [switch]$CollectVmDemand,
    [switch]$EarlySourceForecast,
    [switch]$GlobalPacking,
    [switch]$FeedbackHeadroom,
    [switch]$PostTransferReview,
    [switch]$FluidCpu,
    [ValidateSet('','current','blend','blend_cautious','blend_lad','robust','trend','trend_guard','trend_q90','persistence_guard','persistence_q90','oracle_diagnostic')][string]$RiskMode='',
    [ValidateSet('power','current','forecast','forecast_uptime','forecast_plan')][string]$DestinationRanking='power',
    [ValidateSet('mmt','current','forecast','decline')][string]$VmSelection='mmt',
    [ValidateRange(0.5,1.0)][double]$RiskThreshold=0.99,
    [ValidateRange(0.0,1.0)][double]$ForecastRiskThreshold=0,
    [ValidateSet("static","step")][string]$ForecastRule="static",
    [string]$WorkloadManifests='',
    [switch]$PredictiveUnderloadAdmission,
    [switch]$ForecastEvacuationOnly,
    [ValidateRange(0,1000)][int]$MaxEvacuationVms=0,
    [switch]$BatchBuffer,
    [switch]$AdaptiveBatch,
    [switch]$TwoIntervals,
    [switch]$FourthPayback,
    [switch]$FourthActiveOnly,
    [switch]$PreferActiveRelief,
    [switch]$PhysicalFourthForecast,
    [switch]$ReactiveReliefMargin,
    [switch]$ReliefForecastBuffer,
    [switch]$WiderReliefWarning,
    [switch]$RelaxOldestDemand,
    [switch]$HourDemandFourthOnly,
    [switch]$HourDemandFifthOnly,
    [switch]$HourDemandGuard,
    [ValidateRange(1,12)][int]$HourDemandSteps=12,
    [switch]$RecentDemandGuard,
    [switch]$ForecastReliefTarget,
    [switch]$RecentRiseWarning,
    [switch]$EarlyBusyRelief,
    [switch]$FifthHeadroom,
    [switch]$ForecastFifth,
    [switch]$SafeFourth,
    [switch]$EarnedRelief,
    [switch]$SettledRelief,
    [switch]$WarmRelief,
    [switch]$RisingRelief,
    [switch]$LargestReliefVm,
    [switch]$SelectiveRelief,
    [switch]$ExactRelief,
    [switch]$FitRelief,
    [switch]$FirstShutdown,
    [switch]$GuardLargeBatch,
    [switch]$SpreadForecast,
    [switch]$TriggerMargin,
    [switch]$WaitForPlan,
    [switch]$CheckReserve,
    [switch]$PhysicalTrigger,
    [switch]$FewestMoves,
    [switch]$ForecastTieOnly,
    [switch]$Payback,
    [switch]$TransferBudget,
    [switch]$LowTransferCost,
    [switch]$PreferEvacuationReuse,
    [ValidateSet("","diurnal","real_a","real_b","real_c","heavy")][string]$Scenario = "",
    [switch]$FullDay,
    [switch]$AuditPower,
    [switch]$AuditPlacement,
    [switch]$AuditMetrics,
    [switch]$AuditCpuDemand,
    [switch]$DecisionAudit,
    [switch]$NoMigrations,
    [switch]$MixedJobs,
    [switch]$ExactWindow,
    [switch]$AuditForecasts,
    [switch]$AllHostForecasts,
    [ValidateRange(0,86400)][int]$IdleShutdownSeconds=0,
    [switch]$PowerGuard=$true
)
$ErrorActionPreference = 'Stop'
if (($AuditForecasts -or $AllHostForecasts) -and $Model -ne 'robust_guard') {
    throw 'This forecast-scope audit currently supports robust_guard only'
}
if ($AuditMetrics -and !($MixedJobs -or $ExactWindow)) { throw 'Migration metric audit requires exact-window observation' }
if ($UnderloadDemandAdmission -and !$ReadOnlyUnderload) { throw 'Demand admission requires numeric underload planning' }
if ($UnderloadDemandSources -and !$UnderloadDemandAdmission) { throw 'Demand sources require demand admission' }
if ($VmGroupAdmission -and (!$UnderloadDemandSources -or !$CollectVmDemand -or $PredictiveUnderloadAdmission)) { throw 'VM-group admission needs demand sources, VM observations, and no host-only veto' }
if ($EarlySourceForecast -and (!$UnderloadDemandSources -or !$CollectVmDemand -or $VmGroupAdmission)) { throw 'Early source forecast needs current-demand controls and VM history, with no destination forecast veto' }
if ($GlobalPacking -and !$UnderloadDemandAdmission) {throw 'Global packing needs numeric demand admission'}
if ($FluidCpu -and (!$ReadOnlyUnderload -or !$GlobalPacking -or !$AuditCpuDemand)) {throw 'Fluid study requires numeric/global packing and nominal CPU audit'}
if ($FluidCpu -and (!$ExactWindow -or !$FullDay -or $MixedJobs)) {throw 'Time-consistent fluid study currently requires persistent full-day jobs and ExactWindow; MixedJobs is not validated'}
if ($RiskMode -and (!$GlobalPacking -or !$CollectVmDemand -or $EarlySourceForecast -or $VmGroupAdmission)) {throw 'Risk comparison requires global current-demand packing and VM observations only'}
if ($PredictiveUnderloadAdmission -and (!$UnderloadDemandAdmission -or $Model -ne 'robust_guard')) { throw 'Predictive admission requires robust_guard and demand admission' }
if ($FeedbackHeadroom -and (!$FluidCpu -or $RiskThreshold -ne 0.99 -or $RiskMode -notin @('current','blend_lad'))) { throw 'Feedback study requires FluidCpu, base threshold99%, and current or LAD mode' }
if ($ForecastEvacuationOnly -and (!$FluidCpu -or $RiskMode -notin @('current','blend_lad') -or ($VmSelection -ne 'mmt' -and !($ForecastTieOnly -and $VmSelection -eq 'current')) -or $DestinationRanking -notin @('current','forecast','forecast_uptime','forecast_plan'))) { throw 'Evacuation study requires fluid CPU, current or LAD mode, MMT selection (or current CPU for forecast ties) and supported ranking' }
if ($ForecastEvacuationOnly -and $DestinationRanking -in @('forecast','forecast_uptime') -and $RiskMode -ne 'blend_lad') { throw 'Forecast ranking in the evacuation study requires the frozen LAD model' }
if ($DestinationRanking -in @('forecast_uptime','forecast_plan') -and !$ForecastEvacuationOnly) { throw 'Uptime and plan ranking require the isolated evacuation study' }
if ($PreferEvacuationReuse -and (!$ForecastEvacuationOnly -or $RiskMode -ne 'current')) { throw 'The destination reuse comparison requires the forecast-off evacuation control' }
$codeRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Push-Location $codeRoot
$priorJavaOptions = $env:JAVA_TOOL_OPTIONS
try {
    $root = "results/predictor_investigation/online_holdout_$Day"
    if (!(Test-Path -LiteralPath "$root/provenance.json")) { throw 'Prepare fixed workload manifests first' }
    if (!$Label) { $Label = $Model }
    if ($Label -notmatch '^[a-z0-9_-]+$') { throw 'Use a simple run label' }
    $output = "$root/$Label"
    if (Test-Path -LiteralPath "$output/experiments.csv") { throw 'Do not overwrite an existing experiment' }
    $properties = '-Dcoe619.spacedHistory=true -Dcoe619.evaluateForecast=true'
    if ($Model -in @('online','online_guard','mean_guard','robust_guard')) { $properties += ' -Dcoe619.onlineForecast=true' }
    elseif ($Model -eq 'half') { $properties += ' -Dcoe619.dampedForecast=true' }
    else { $properties += ' -Dcoe619.disableForecast=true' }
    if ($Model -in @('online_guard','mean_guard','robust_guard')) { $properties += ' -Dcoe619.planningHistoryGuard=true' }
    if ($Model -eq 'mean_guard') { $properties += ' -Dcoe619.meanForecast=true' }
    if ($Model -eq 'robust_guard') { $properties += ' -Dcoe619.robustForecast=true' }
    if ($ReadOnlyUnderload) { $properties += ' -Dcoe619.auditPlanning=true' }
    if ($UnderloadDemandAdmission) { $properties += ' -Dcoe619.underloadDemandAdmission=true' }
    if ($UnderloadDemandSources) { $properties += ' -Dcoe619.underloadDemandSources=true' }
    if ($VmGroupAdmission) { $properties += ' -Dcoe619.vmGroupAdmission=true' }
    if ($CollectVmDemand) { $properties += ' -Dcoe619.collectVmDemand=true' }
    if ($EarlySourceForecast) { $properties += ' -Dcoe619.earlySourceForecast=true' }
    if ($PostTransferReview) { $properties += ' -Dcoe619.postTransferReview=true' }
    if ($FeedbackHeadroom) { $properties += ' -Dcoe619.feedbackHeadroom=true' }
    if ($GlobalPacking) { $properties += ' -Dcoe619.globalPacking=true' }
    if ($FluidCpu) { $properties += ' -Dcoe619.fluidCpu=true' }
    $properties += " -Dcoe619.forecastRule=$ForecastRule"
    if ($ForecastRiskThreshold -gt 0) { $properties += " -Dcoe619.forecastRiskThreshold=$($ForecastRiskThreshold.ToString([System.Globalization.CultureInfo]::InvariantCulture))" }
    if ($RiskMode) { $properties += " -Dcoe619.riskMode=$RiskMode" }
    $properties += " -Dcoe619.destinationRanking=$DestinationRanking -Dcoe619.vmSelection=$VmSelection -Dcoe619.riskThreshold=$($RiskThreshold.ToString([System.Globalization.CultureInfo]::InvariantCulture))"
    if ($PredictiveUnderloadAdmission) { $properties += ' -Dcoe619.predictiveUnderloadAdmission=true' }
    if ($ForecastEvacuationOnly) { $properties += ' -Dcoe619.forecastEvacuationOnly=true' }
    if ($PreferEvacuationReuse) { $properties += ' -Dcoe619.preferEvacuationReuse=true' }
    if ($BatchBuffer) {
        if (!$AdaptiveBatch) { throw 'Batch buffer requires AdaptiveBatch' }
        $properties += ' -Dcoe619.batchBuffer=true'
    }
    if ($AdaptiveBatch) {
        if (!$WaitForPlan -or $TriggerMargin -or $SpreadForecast -or $MaxEvacuationVms -ne 4) { throw 'Adaptive batch requires the delayed four-VM setup' }
        $properties += ' -Dcoe619.adaptiveBatch=true'
    }
    if ($TwoIntervals) {
        if (!$FourthPayback) { throw 'Two intervals requires four-VM payback' }
        $properties += ' -Dcoe619.twoIntervals=true'
    }
    if ($FourthPayback) {
        if (!$SafeFourth -or !$CheckReserve) { throw 'Four-VM payback requires CPU and reserve checks' }
        $properties += ' -Dcoe619.fourthPayback=true'
    }
    if ($FourthActiveOnly) {
        if (!$SafeFourth) { throw 'Active destinations for four-VM moves require the forecast CPU check' }
        $properties += ' -Dcoe619.fourthActiveOnly=true'
    }
    if ($PreferActiveRelief) {
        if (!$SafeFourth -or !$ReadOnlyUnderload) { throw 'Active relief requires the isolated evacuation study' }
        $properties += ' -Dcoe619.preferActiveRelief=true'
    }
    if ($PhysicalFourthForecast) {
        if (!$SafeFourth) { throw 'Physical forecast limit requires SafeFourth' }
        $properties += ' -Dcoe619.physicalFourthForecast=true'
    }
    if ($ReactiveReliefMargin) {
        if (!$FifthHeadroom -or !$PhysicalTrigger -or $EarlyBusyRelief) { throw 'Reactive relief replaces the early warning in the five-VM study' }
        $properties += ' -Dcoe619.reactiveReliefMargin=true'
    }
    if ($ReliefForecastBuffer) {
        if (!$WiderReliefWarning) { throw 'The warning buffer requires the wider forecast check' }
        $properties += ' -Dcoe619.reliefForecastBuffer=true'
    }
    if ($WiderReliefWarning) {
        if (!$EarlyBusyRelief) { throw 'Wider warning requires EarlyBusyRelief' }
        $properties += ' -Dcoe619.widerReliefWarning=true'
    }
    if ($RelaxOldestDemand) {
        if (!$HourDemandFourthOnly -or $HourDemandSteps -ne 7) { throw 'Oldest-reading allowance requires seven readings on four-VM moves' }
        $properties += ' -Dcoe619.relaxOldestDemand=true'
    }
    if ($HourDemandFourthOnly) {
        if (!$HourDemandGuard -or $HourDemandFifthOnly) { throw 'Fourth-only history requires its own demand check' }
        $properties += ' -Dcoe619.hourDemandFourthOnly=true'
    }
    if ($HourDemandFifthOnly) {
        if (!$HourDemandGuard) { throw 'Fifth-only history requires the long demand check' }
        $properties += ' -Dcoe619.hourDemandFifthOnly=true'
    }
    if ($HourDemandGuard) {
        if (!$EarlyBusyRelief -or !$FifthHeadroom -or $RecentDemandGuard) { throw 'Hour guard requires the frozen five-VM experiment' }
        $properties += ' -Dcoe619.hourDemandGuard=true'
        if ($HourDemandSteps -ne 12) { $properties += " -Dcoe619.hourDemandSteps=$HourDemandSteps" }
    }
    if ($RecentDemandGuard) {
        if (!$EarlyBusyRelief -or !$FifthHeadroom) { throw 'Recent demand guard requires frozen early relief and five-VM headroom' }
        $properties += ' -Dcoe619.recentDemandGuard=true'
    }
    if ($ForecastReliefTarget) {
        if (!$EarlyBusyRelief -or !$ReadOnlyUnderload -or $PreferActiveRelief) { throw 'Forecast destination requires the isolated early relief study' }
        $properties += ' -Dcoe619.forecastReliefTarget=true'
    }
    if ($RecentRiseWarning) {
        if (!$EarlyBusyRelief -or $ReliefForecastBuffer) { throw 'Recent rise requires early relief and its own warning margin' }
        $properties += ' -Dcoe619.recentRiseWarning=true'
    }
    if ($EarlyBusyRelief) {
        if (!$FifthHeadroom -or !$PhysicalTrigger) { throw 'Early relief requires the five-VM headroom experiment' }
        $properties += ' -Dcoe619.earlyBusyRelief=true'
    }
    if ($FifthHeadroom) {
        if (!$ForecastFifth) { throw 'Five-VM headroom requires ForecastFifth' }
        $properties += ' -Dcoe619.fifthHeadroom=true'
    }
    if ($ForecastFifth) {
        if (!$SafeFourth -or !$CheckReserve -or $PhysicalFourthForecast) { throw 'Forecast fifth VM requires the CPU and reserve checks' }
        $properties += ' -Dcoe619.forecastFifth=true'
    }
    if ($SafeFourth) {
        if (!$FirstShutdown -or !$SpreadForecast) { throw 'Safe fourth VM requires first shutdown and forecast spreading' }
        $properties += ' -Dcoe619.safeFourth=true'
    }
    if ($EarnedRelief) {
        if (!$FitRelief -or !$TriggerMargin -or $WarmRelief -or $SettledRelief) { throw 'Earned relief requires FitRelief and TriggerMargin alone' }
        $properties += ' -Dcoe619.earnedRelief=true'
    }
    if ($SettledRelief) {
        if (!$FitRelief -or !$TriggerMargin -or $WarmRelief) { throw 'Settled relief requires FitRelief and TriggerMargin without WarmRelief' }
        $properties += ' -Dcoe619.settledRelief=true'
    }
    if ($WarmRelief) {
        if (!$FitRelief -or !$TriggerMargin) { throw 'Warm relief requires FitRelief and TriggerMargin' }
        $properties += ' -Dcoe619.warmRelief=true'
    }
    if ($RisingRelief) {
        if (!$FitRelief) { throw 'Rising relief requires FitRelief' }
        $properties += ' -Dcoe619.risingRelief=true'
    }
    if ($LargestReliefVm) {
        if (!$SelectiveRelief -or !$FitRelief -or $RisingRelief -or $ExactRelief) { throw 'Largest VM relief requires selective fit relief' }
        $properties += ' -Dcoe619.largestReliefVm=true'
    }
    if ($SelectiveRelief) {
        if (!$FitRelief) { throw 'Selective relief requires FitRelief' }
        $properties += ' -Dcoe619.selectiveRelief=true'
    }
    if ($ExactRelief) {
        if (!$FitRelief) { throw 'Exact relief requires FitRelief' }
        $properties += ' -Dcoe619.exactRelief=true'
    }
    if ($FitRelief) {
        if (!$FirstShutdown -or $VmSelection -ne 'mmt') { throw 'Fit relief requires first shutdown and MMT fallback' }
        $properties += ' -Dcoe619.fitRelief=true'
    }
    if ($FirstShutdown) {
        if (!$SpreadForecast -or $MaxEvacuationVms -ne 4) { throw 'First shutdown requires four-VM forecast spreading' }
        $properties += ' -Dcoe619.firstShutdown=true'
    }
    if ($GuardLargeBatch) {
        if (!$SpreadForecast -or $MaxEvacuationVms -ne 4) { throw 'Large batch guard requires four-VM forecast spreading' }
        $properties += ' -Dcoe619.guardLargeBatch=true'
    }
    if ($SpreadForecast) {
        if (!$WaitForPlan) { throw 'Forecast spreading requires WaitForPlan' }
        $properties += ' -Dcoe619.spreadForecast=true'
    }
    if ($TriggerMargin) {
        if (!$WaitForPlan) { throw 'Trigger margin requires the delayed shutdown study' }
        $properties += ' -Dcoe619.triggerMargin=true'
    }
    if ($WaitForPlan) {
        if (!$CheckReserve) { throw 'Delayed trigger requires reserve check' }
        $properties += ' -Dcoe619.waitForPlan=true'
    }
    if ($CheckReserve) {
        if (!$PhysicalTrigger -or !$ForecastTieOnly -or ($MaxEvacuationVms -ne 4 -and !($SpreadForecast -and $MaxEvacuationVms -eq 3))) {
            throw 'Reserve check requires the four-VM timing study or three-VM spread test'
        }
        $properties += ' -Dcoe619.checkReserve=true'
    }
    if ($PhysicalTrigger) {
        if (!$ForecastEvacuationOnly) { throw 'Physical trigger requires the isolated evacuation study' }
        $properties += ' -Dcoe619.physicalTrigger=true'
    }
    if ($FewestMoves) {
        if (!$ForecastTieOnly) { throw 'Fewest moves requires forecast tie-breaking' }
        $properties += ' -Dcoe619.fewestMoves=true'
    }
    if ($ForecastTieOnly) {
        if ($DestinationRanking -ne 'forecast_plan' -or $RiskMode -ne 'blend_lad' -or ($LowTransferCost -and !$BusyPeakTie) -or $TransferBudget -or $Payback) {
            throw 'Forecast tie-breaking requires LAD whole-plan ranking without other cost rules'
        }
        $properties += ' -Dcoe619.forecastTieOnly=true'
    }
    if ($Payback) {
        if ($DestinationRanking -ne 'forecast_plan' -or $LowTransferCost -or $TransferBudget) {
            throw 'Payback requires whole-plan ranking without other transfer cost options'
        }
        $properties += ' -Dcoe619.payback=true'
    }
    if ($TransferBudget) {
        if ($DestinationRanking -ne 'forecast_plan' -or $MaxEvacuationVms -or $LowTransferCost) {
            throw 'Use the transfer budget alone with whole-plan ranking'
        }
        $properties += ' -Dcoe619.transferBudget=true'
    }
    if ($MaxEvacuationVms) {
        if (!$ForecastEvacuationOnly) { throw 'VM limit requires evacuation study' }
        $properties += " -Dcoe619.maxEvacuationVms=$MaxEvacuationVms"
    }
    if ($LowTransferCost) {
        if ($DestinationRanking -ne 'forecast_plan') { throw 'Transfer cost requires whole-plan ranking' }
        $properties += ' -Dcoe619.lowTransferCost=true'
    }
    if ($FullDay) { $properties += ' -Dcoe619.fullDay=true' }
    if ($AuditMetrics) { $properties += " -Dcoe619.metricAuditDirectory=$output/metric_audit" }
    if ($AuditCpuDemand) { $properties += " -Dcoe619.nominalCpuAuditDirectory=$output/nominal_cpu_audit" }
    if ($AuditPlacement) { $properties += ' -Dcoe619.auditPlacement=true' }
    if ($AuditPower) { $properties += ' -Dcoe619.auditPower=true' }
    if ($DecisionAudit) { $properties += ' -Dcoe619.predictorDiagnostics=true' }
    if ($NoMigrations) { $properties += ' -Dcoe619.noMigrations=true' }
    if ($MixedJobs) { $properties += ' -Dcoe619.mixedJobs=true' }
    if ($ExactWindow) { $properties += ' -Dcoe619.exactWindow=true' }
    if ($AuditForecasts) { $properties += " -Dcoe619.forecastAuditDirectory=$output/host_observations" }
    if ($AllHostForecasts) { $properties += ' -Dcoe619.liveForecastOnly=false' }
    $properties += " -Dcoe619.idleShutdownSeconds=$IdleShutdownSeconds"
    $properties += " -Dcoe619.powerGuard=$($PowerGuard.IsPresent.ToString().ToLowerInvariant())"
    if(!$WorkloadManifests) {$WorkloadManifests="$root/manifests"}
    $provenancePath=Join-Path (Split-Path $WorkloadManifests -Parent) "provenance.json"
    if(!(Test-Path -LiteralPath $provenancePath)){throw "Workload manifests require matching parent provenance.json"}
    foreach($case in @('diurnal','real_a','real_b','real_c','heavy')) {
        if(!(Test-Path -LiteralPath "$WorkloadManifests/$case.txt")) {throw "Missing workload manifest: $case"}
    }
    $properties += " -Dcoe619.researchWorkloads=$WorkloadManifests"
    $csvBefore = (Get-FileHash -LiteralPath results/experiments.csv -Algorithm SHA256).Hash
    $reportBefore = (Get-FileHash -LiteralPath docs/progress_report_2/PR2_Progress_Report_II.pdf -Algorithm SHA256).Hash
    $currentReports = @{}
    foreach ($extension in @('docx','pdf')) {
        $path = "docs/progress_report_2/coordinator_template/PR2_202045160.$extension"
        $currentReports[$path] = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    }
    $log = "target/forecast-$Day-$Label.log"
    New-Item -ItemType Directory -Path target -Force | Out-Null
    $started = (Get-Date).ToUniversalTime().ToString('o')
    if ($OpenHistorySteps -ne 4) {
        if (!$ReliefTargetHistory) { throw 'Short history requires the relief destination experiment' }
        $properties += " -Dcoe619.openHistorySteps=$OpenHistorySteps"
    }
    if ($ReliefTargetHistory) {
        if (!$FullRamHistory) { throw 'Relief target history requires the memory-aware rule' }
        $properties += ' -Dcoe619.reliefTargetHistory=true'
    }
    if ($FullThirdHistorySteps -gt 0) {
        if (!$SearchFourthDestinations) { throw 'Three-VM history requires the fourth-destination candidate' }
        $properties += " -Dcoe619.fullThirdHistorySteps=$FullThirdHistorySteps"
    }
    if ($SearchFourthDestinations) {
        if (!$FullFifthHistory -or $OrderFourthByRisk) { throw 'Alternative destinations require the frozen batch ordering' }
        $properties += ' -Dcoe619.searchFourthDestinations=true'
    }
    if ($OrderFourthByRisk) {
        if (!$FullFifthHistory) { throw 'Risk ordering requires the five-VM history comparison' }
        $properties += ' -Dcoe619.orderFourthByRisk=true'
    }
    if ($FullFourthHistorySteps -ne 5) {
        if (!$FullFifthHistory) { throw 'Four-VM memory history comparison requires the five-VM history check' }
        $properties += " -Dcoe619.fullFourthHistorySteps=$FullFourthHistorySteps"
    }
    if ($FullFifthHistory) {
        if (!$FullRamHistory -or !$FifthHeadroom) { throw 'Five-VM history requires the memory and headroom checks' }
        $properties += ' -Dcoe619.fullFifthHistory=true'
        if ($FullFifthHistorySteps -ne 5) {
            $properties += " -Dcoe619.fullFifthHistorySteps=$FullFifthHistorySteps"
        }
    }
    if ($FullRamHistory) {
        if (!$CheckResidualDemand -or !$HourDemandFourthOnly -or $HourDemandSteps -ne 4 -or $StallHistory) {
            throw 'Full RAM history requires four readings, four-VM checks and residual CPU relief'
        }
        $properties += ' -Dcoe619.fullRamHistory=true'
    }
    if ($StallHistory) {
        if (!$CheckResidualDemand -or !$HourDemandFourthOnly -or $HourDemandSteps -ne 5) {
            throw 'Stall history requires the residual CPU check and five readings for four-VM moves'
        }
        $properties += ' -Dcoe619.stallHistory=true'
    }
    if ($AllowOneFullFourthOutlier) {
        if (!$FullRamHistory) { throw 'Fourth outlier tolerance requires the memory-aware history check' }
        $properties += ' -Dcoe619.allowOneFullFourthOutlier=true'
    }
    if ($LowDemandFourthHistory) {
        if (!$FullRamHistory) { throw 'Short low-demand history requires memory-aware placement' }
        $properties += ' -Dcoe619.lowDemandFourthHistory=true'
    }
    if ($ForecastPeakTie) {
        if (!$ForecastTieOnly) { throw 'The forecast peak tie-break requires the shutdown ranking' }
        $properties += ' -Dcoe619.forecastPeakTie=true'
        if ($RecentPeakTie) { $properties += ' -Dcoe619.recentPeakTie=true' }
        if ($BusyPeakTie) { $properties += ' -Dcoe619.busyPeakTie=true' }
        if ($BusyPeakTie -and $BusyPeakFraction -ne 0.90) { $properties += " -Dcoe619.busyPeakFraction=$BusyPeakFraction" }
        if ($LargeBatchPeakTie) { $properties += ' -Dcoe619.largeBatchPeakTie=true' }
    }
    if ($ResidualForecastHeadroom) {
        if (!$CheckResidualDemand) { throw 'Forecast headroom requires the residual CPU check' }
        $properties += ' -Dcoe619.residualForecastHeadroom=true'
    }
    if ($EarlyResidualDemand) {
        if (!$CheckResidualDemand) { throw 'Early residual demand requires the residual CPU check' }
        $properties += ' -Dcoe619.earlyResidualDemand=true'
    }
    if ($CheckResidualDemand) {
        if (!$FitRelief) { throw 'Checking residual demand requires FitRelief' }
        $properties += ' -Dcoe619.checkResidualDemand=true'
    }
    if ($TransferReplay) {
        if (!$FluidCpu) { throw 'Transfer replay requires FluidCpu' }
        $properties += " -Dcoe619.transferReplay=$TransferReplay"
    }
    $env:JAVA_TOOL_OPTIONS = $properties
    & ./scripts/run.ps1 -FrameworkFix -StablePlanning:$StablePlanning -ReadOnlyUnderload:$ReadOnlyUnderload -FluidCpu:$FluidCpu -Scenario $Scenario -OutputDir $output *> $log
    if ($LASTEXITCODE -ne 0) { throw 'Simulation failed; retain target log for diagnosis' }
    if ((Get-FileHash -LiteralPath results/experiments.csv -Algorithm SHA256).Hash -ne $csvBefore) { throw 'Frozen CSV changed' }
    if ((Get-FileHash -LiteralPath docs/progress_report_2/PR2_Progress_Report_II.pdf -Algorithm SHA256).Hash -ne $reportBefore) { throw 'Frozen PR2 changed' }
    foreach ($path in $currentReports.Keys) {
        if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $currentReports[$path]) { throw "Frozen current PR2 changed: $path" }
    }
    $runMetadata = [ordered]@{
        started_utc=$started; completed_utc=(Get-Date).ToUniversalTime().ToString('o')
        day=$Day; model=$Model; java_options=$properties; framework_fix=$true; stable_planning=$StablePlanning.IsPresent; full_day=$FullDay.IsPresent
        cloudlet_length_mi_per_pe=$(if ($FullDay) { 1000000000 } else { 20000000 })
        read_only_underload=$ReadOnlyUnderload.IsPresent; scenario=$Scenario
        underload_demand_admission=$UnderloadDemandAdmission.IsPresent
        underload_demand_sources=$UnderloadDemandSources.IsPresent
        vm_group_admission=$VmGroupAdmission.IsPresent; collect_vm_demand=$CollectVmDemand.IsPresent
        early_source_forecast=$EarlySourceForecast.IsPresent
        post_transfer_review=$PostTransferReview.IsPresent; feedback_headroom=$FeedbackHeadroom.IsPresent; vm_selection=$VmSelection; destination_ranking=$DestinationRanking; global_packing=$GlobalPacking.IsPresent; risk_mode=$RiskMode; risk_threshold=$(if($RiskMode){$RiskThreshold}else{$null})
        forecast_rule=$ForecastRule; forecast_risk_threshold=$(if($ForecastRiskThreshold -gt 0){$ForecastRiskThreshold}else{$null}); forecast_threshold_follows_reactive=($ForecastRiskThreshold -eq 0)
        forecast_is_causal=($RiskMode -ne 'oracle_diagnostic')
        fluid_cpu=$FluidCpu.IsPresent; nominal_cpu_overcommit=$(if($FluidCpu){2}else{1})
        fluid_model_revision=$(if($FluidCpu){'time_consistent_v2'}else{$null})
        energy_integration=$(if($FluidCpu){'left_piecewise_constant'}else{'legacy_trapezoidal'})
        trace_interpretation=$(if($FluidCpu){'zero_order_hold_300s_absolute_mips'}else{'framework_planetlab_midpoint'})
        shortfall_definition=$(if($FluidCpu){'continuous_held_trace_offered_minus_delivered_cpu_work'}else{'legacy_requested_api_minus_vm_allocation'})
        cpu_observation_stage=$(if($FluidCpu){'after_completed_host_updates'}else{'legacy_clock_listener'})
        overload_signal=$(if($FluidCpu){'unconstrained_executing_vm_cpu_demand'}else{'allocated_cpu'})
        workload_kind=(Get-Content -LiteralPath $provenancePath -Raw | ConvertFrom-Json).kind
        study_day_semantics=(Get-Content -LiteralPath $provenancePath -Raw | ConvertFrom-Json).day_semantics
        workload_manifests=$WorkloadManifests
        workload_provenance_file=$provenancePath
        workload_provenance_sha256=(Get-FileHash -LiteralPath $provenancePath -Algorithm SHA256).Hash
        case_labels=(Get-Content -LiteralPath $provenancePath -Raw | ConvertFrom-Json).case_labels
        predictive_underload_admission=$PredictiveUnderloadAdmission.IsPresent
        forecast_evacuation_only=$ForecastEvacuationOnly.IsPresent
        prefer_evacuation_reuse=$PreferEvacuationReuse.IsPresent
        forecast_evacuation_ranking_only=($ForecastEvacuationOnly.IsPresent -and $RiskMode -ne 'current' -and $DestinationRanking -like 'forecast*')
        metric_audit=$AuditMetrics.IsPresent
        nominal_cpu_audit=$AuditCpuDemand.IsPresent
        placement_audit=$AuditPlacement.IsPresent
        power_audit=$AuditPower.IsPresent; idle_shutdown_seconds=$IdleShutdownSeconds
        decision_audit=$DecisionAudit.IsPresent; migrations_disabled=$NoMigrations.IsPresent; mixed_jobs=$MixedJobs.IsPresent
        exact_window=$ExactWindow.IsPresent
        energy_demand_window_seconds=$(if ($MixedJobs -or $ExactWindow) { @(0,86400) } else { $null })
        short_cloudlet_length_mi_per_pe=$(if ($MixedJobs) { 5000000 } else { $null })
        completed_vm_destruction_delay_seconds=$(if ($MixedJobs) { 1 } else { $null })
        observation_mode=$(if ($MixedJobs -or $ExactWindow) { 'synchronous_exact_window' } else { 'graceful_recorded_histories' })
        forecast_observations=$AuditForecasts.IsPresent; all_host_forecasts=$AllHostForecasts.IsPresent
        power_guard=$PowerGuard.IsPresent
        frozen_csv_sha256=$csvBefore; frozen_pr2_sha256=$reportBefore
        frozen_current_reports=$currentReports
        code_commit=(& git rev-parse HEAD); code_status=(@(& git status --short))
    }
    $runMetadata | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath "$output/run.json" -Encoding utf8
    & python -c "import gzip,pathlib,sys; p=pathlib.Path(sys.argv[1]); q=pathlib.Path(sys.argv[2]); gzip.open(q,'wb').write(p.read_bytes()); p.unlink()" $log "$output/simulation.log.gz"
    if ($LASTEXITCODE -ne 0) { throw 'Log compression failed' }
    & python scripts/research/check_run_invariants.py $output
    if ($LASTEXITCODE -ne 0) { throw 'Research run failed power/placement validation; do not interpret its results' }
    if($RiskMode -eq 'oracle_diagnostic') {
        $summaryPath="$output/summary.md"
        $summaryText=Get-Content -LiteralPath $summaryPath -Raw
        Set-Content -LiteralPath $summaryPath -Value ("NON-CAUSAL ORACLE DIAGNOSTIC. LR rows use actual future trace values, not a usable predictor or valid predictive superiority result.`n`n"+$summaryText.TrimEnd()+"`n") -Encoding utf8 -NoNewline
    }
    $provenance=Get-Content -LiteralPath $provenancePath -Raw | ConvertFrom-Json
    if($provenance.kind -eq 'bitbrains_fluid_simulation') {
        $summaryPath="$output/summary.md"
        $summaryText=Get-Content -LiteralPath $summaryPath -Raw
        Set-Content -LiteralPath $summaryPath -Value ("BITBRAINS VM COHORT: real_a/b/c/heavy are fixed configuration slots, not PlanetLab or heavy-load selections. 'heavy' is provider groupD. Diurnal repeats the old synthetic control.`n`n"+$summaryText.TrimEnd()+"`n") -Encoding utf8 -NoNewline
    }
    Write-Output "Completed $Day $Label; frozen report and CSV verified"
} finally {
    $env:JAVA_TOOL_OPTIONS = $priorJavaOptions
    Pop-Location
}
