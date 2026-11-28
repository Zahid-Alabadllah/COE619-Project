$ErrorActionPreference='Stop'
Push-Location (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent)
try {
    & ./scripts/run.ps1 -PrepareDebug -ReadOnlyUnderload -FluidCpu *> target/fluid-check-build.log
    if($LASTEXITCODE -ne 0){throw 'Fluid check build failed'}
    $cp='target/meeting-build/classes;'+(Get-Content target/meeting-build/classpath.txt -Raw).Trim()
    & javac --release 17 -cp $cp -d target/meeting-build/classes scripts/research/FluidSchedulerCheck.java scripts/research/CpuAccountingCheck.java scripts/research/UnderloadReservationPlannerCheck.java
    if($LASTEXITCODE -ne 0){throw 'Fixture compilation failed'}
    foreach($check in @('FluidSchedulerCheck','CpuAccountingCheck','UnderloadReservationPlannerCheck')) {
        & java -cp $cp "kfupm.coe619.$check" *> "target/$check.log"
        if($LASTEXITCODE -ne 0){throw "Fixture failed: $check"}
        Select-String -LiteralPath "target/$check.log" -Pattern '^PASS' | ForEach-Object {$_.Line}
    }
} finally {
    & python scripts/framework/clear_patch.py
    Pop-Location
}
