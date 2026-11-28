package kfupm.coe619;

import org.cloudsimplus.hosts.Host;
import org.cloudsimplus.selectionpolicies.VmSelectionPolicyMinimumMigrationTime;

/** Isolated capacity-risk experiment, never the default project policy. */
public final class ResearchRiskPolicy extends PredictiveLinearRegressionPolicy {
    private long predictions,triggers;
    public ResearchRiskPolicy() {super(new VmSelectionPolicyMinimumMigrationTime(),.99,10,300);}
    @Override public boolean isOverloaded(Host host) {
        if(!host.isActive() || host.getVmList().isEmpty())return false;
        double current=ConsolidationExperiment.rawExecutingCpuFraction(host);
        if(current>.99)return true;
        if(System.getProperty("coe619.riskMode").equals("current"))return false;
        if(!host.getVmsMigratingIn().isEmpty() || !host.getVmsMigratingOut().isEmpty())return false;
        double predicted=UnderloadReservationPlanner.groupRiskForecast(host,host.getVmList());
        predicted/=host.getTotalMipsCapacity();predictions++;
        boolean warning=predicted>.99;
        if(warning)triggers++;
        System.out.printf(java.util.Locale.ROOT,"CAPACITY_RISK time=%s host=%d current=%s forecast=%s warning=%s%n",
            host.getSimulation().clock(),host.getId(),current,predicted,warning);
        return warning;
    }
    @Override public long getPredictionCount(){return predictions;}
    @Override public long getPredictiveTriggerCount(){return triggers;}
}
