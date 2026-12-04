package kfupm.coe619;

import org.cloudsimplus.hosts.Host;
import org.cloudsimplus.selectionpolicies.VmSelectionPolicyMinimumMigrationTime;
import org.cloudsimplus.selectionpolicies.VmSelectionPolicy;
import org.cloudsimplus.vms.Vm;
import java.util.Comparator;

/** Isolated capacity-risk experiment, never the default project policy. */
public final class ResearchRiskPolicy extends PredictiveLinearRegressionPolicy {
    private long predictions,triggers;
    public ResearchRiskPolicy() {super(selection(),riskThreshold(),10,300);}
    private static double riskThreshold(){
        double value=Double.parseDouble(System.getProperty("coe619.riskThreshold","0.99"));
        if(!Double.isFinite(value) || value<=0 || value>1)throw new IllegalArgumentException("Invalid risk threshold");
        return value;
    }
    private static Object feedbackSimulation;
    private static boolean feedbackActive;
    private static void feedbackState(Object simulation){
        if(feedbackSimulation!=simulation){feedbackSimulation=simulation;feedbackActive=false;}
    }
    public static void reportSustainedShortage(Host host,Vm vm,double from,double to,double demand){
        feedbackState(host.getSimulation());
        if(!feedbackActive){feedbackActive=true;
            System.out.printf(java.util.Locale.ROOT,"HEADROOM_FEEDBACK time=%s host=%d vm=%d from=%s duration=%s host_demand=%s threshold=0.90%n",to,host.getId(),vm.getId(),from,to-from,demand);
        }
    }
    @Override public double getOverUtilizationThreshold(Host host){
        feedbackState(host.getSimulation());
        return Boolean.getBoolean("coe619.feedbackHeadroom") && feedbackActive?Math.min(.90,riskThreshold()):riskThreshold();
    }
    public double forecastRiskThreshold(Host host){
        double value=Double.parseDouble(System.getProperty("coe619.forecastRiskThreshold",Double.toString(getOverUtilizationThreshold(host))));
        if(!Double.isFinite(value) || value<=0 || value>1)throw new IllegalArgumentException("Invalid forecast risk threshold");
        return value;
    }
    private static VmSelectionPolicy selection() {
        String mode=System.getProperty("coe619.vmSelection","mmt");
        if(mode.equals("mmt"))return new VmSelectionPolicyMinimumMigrationTime();
        if(!mode.equals("current") && !mode.equals("forecast") && !mode.equals("decline"))throw new IllegalArgumentException("Unknown VM selection");
        return host -> host.getMigratableVms().stream().filter(vm -> !vm.isInMigration())
            .max(Comparator.comparingDouble((Vm vm) -> selectionScore(host,vm,mode))
                .thenComparingDouble(vm -> mode.equals("decline")?ConsolidationExperiment.rawVmDemand(vm,host.getSimulation().clock())/Math.max(1,vm.getRam().getCapacity()):0)
                .thenComparingLong(vm -> -vm.getId()));
    }
    private static double selectionScore(Host host,Vm vm,String mode) {
        if(mode.equals("decline")) {
            double current=ConsolidationExperiment.rawVmDemand(vm,host.getSimulation().clock());
            double future=UnderloadReservationPlanner.riskForecast(vm,host);
            return (current-future)/Math.max(1,vm.getRam().getCapacity());
        }
        double cpu=mode.equals("forecast")?UnderloadReservationPlanner.riskForecast(vm,host)
            :ConsolidationExperiment.rawVmDemand(vm,host.getSimulation().clock());
        // Research choice: evacuate greatest expected CPU per unit of RAM transfer.
        return cpu/Math.max(1,vm.getRam().getCapacity());
    }
    @Override public boolean isOverloaded(Host host) {
        if(!host.isActive() || host.getVmList().isEmpty())return false;
        double current=ConsolidationExperiment.rawExecutingCpuFraction(host);
        if(current>getOverUtilizationThreshold(host))return true;
        if(System.getProperty("coe619.riskMode").equals("current"))return false;
        if(!host.getVmsMigratingIn().isEmpty() || !host.getVmsMigratingOut().isEmpty())return false;
        double predicted=UnderloadReservationPlanner.groupRiskForecast(host,host.getVmList());
        predicted/=host.getTotalMipsCapacity();predictions++;
        boolean warning=predicted>forecastRiskThreshold(host);
        if(warning)triggers++;
        System.out.printf(java.util.Locale.ROOT,"CAPACITY_RISK time=%s host=%d current=%s forecast=%s warning=%s threshold=%s%n",
            host.getSimulation().clock(),host.getId(),current,predicted,warning,forecastRiskThreshold(host));
        return warning;
    }
    @Override public long getPredictionCount(){return predictions;}
    @Override public long getPredictiveTriggerCount(){return triggers;}
}
