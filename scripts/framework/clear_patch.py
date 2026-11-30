from pathlib import Path
root=Path(__file__).resolve().parents[2]
compiled=root/"target/meeting-build/classes/org/cloudsimplus/allocationpolicies/migration/VmAllocationPolicyMigrationAbstract.class"
assert compiled.resolve().is_relative_to((root/"target").resolve())
compiled.unlink(missing_ok=True)

# Research planner classes must not survive into an ordinary baseline/debug run.
research_classes=root/"target/meeting-build/classes/kfupm/coe619"
for path in research_classes.glob("UnderloadReservationPlanner*.class"):
    assert path.resolve().is_relative_to((root/"target").resolve())
    path.unlink()
for path in research_classes.glob("ResearchRiskPolicy*.class"):
    assert path.resolve().is_relative_to((root/"target").resolve())
    path.unlink()
for pattern in ("FluidVmScheduler*.class","FluidHost*.class","FluidDatacenter*.class","FluidCpuModel*.class","FluidSchedulerCheck*.class","CpuAccountingCheck*.class","TemporalCpuCheck*.class","CpuForecastBlend*.class","CpuLadModel*.class"):
    for path in research_classes.glob(pattern):
        assert path.resolve().is_relative_to((root/"target").resolve())
        path.unlink()
