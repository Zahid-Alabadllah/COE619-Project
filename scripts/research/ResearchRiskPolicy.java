package kfupm.coe619;

import org.cloudsimplus.hosts.Host;
import org.cloudsimplus.selectionpolicies.VmSelectionPolicyMinimumMigrationTime;
import org.cloudsimplus.selectionpolicies.VmSelectionPolicy;
import org.cloudsimplus.vms.Vm;
import java.util.Comparator;

/** Isolated capacity-risk experiment, never the default project policy. */
public final class ResearchRiskPolicy extends PredictiveLinearRegressionPolicy {
    private long predictions,triggers;
    private boolean planningMigrations;

    @Override
    public java.util.Map<Vm, Host> getOptimizedAllocationMap(java.util.List<? extends Vm> vms) {
        planningMigrations = Boolean.getBoolean("coe619.preferActiveRelief")
            || Boolean.getBoolean("coe619.forecastReliefTarget")
            || Boolean.getBoolean("coe619.reliefTargetHistory");
        try {
            return super.getOptimizedAllocationMap(vms);
        } finally {
            planningMigrations = false;
        }
    }

    @Override
    protected java.util.Optional<Host> findHostForVmInternal(
            Vm vm, java.util.function.Predicate<Host> eligible) {
        if (planningMigrations && Boolean.getBoolean("coe619.reliefTargetHistory")) {
            var historySafe = super.findHostForVmInternal(vm, host -> {
                if (!host.isActive() || host.getVmList().isEmpty() || !eligible.test(host)) return false;
                var members = new java.util.LinkedHashSet<Vm>(host.getVmList());
                members.add(vm);
                return UnderloadReservationPlanner.recentDemandFits(host, members, 5);
            });
            if (historySafe.isPresent()) return historySafe;
        }
        if (planningMigrations && Boolean.getBoolean("coe619.forecastReliefTarget")) {
            var forecastSafe = super.findHostForVmInternal(vm, host -> {
                if (!eligible.test(host)) return false;
                var members = new java.util.ArrayList<Vm>(host.getVmList());
                if (!members.contains(vm)) members.add(vm);
                return UnderloadReservationPlanner.groupRiskForecast(host, members)
                    <= 0.95 * host.getTotalMipsCapacity();
            });
            if (forecastSafe.isPresent()) return forecastSafe;
        }
        if (planningMigrations && Boolean.getBoolean("coe619.preferActiveRelief")) {
            var running = super.findHostForVmInternal(vm,
                host -> host.isActive() && !host.getVmList().isEmpty() && eligible.test(host));
            if (running.isPresent()) return running;
        }
        return super.findHostForVmInternal(vm, eligible);
    }
    private boolean shutdownPlanned;
    private boolean earned;
    private final java.util.Map<Host, Double> offSince = new java.util.IdentityHashMap<>();
    void observePowerForRelief() {
        if (shutdownPlanned || !Boolean.getBoolean("coe619.earnedRelief")) return;
        for (Host h : getDatacenter().getHostList()) {
            h.addOnShutdownListener(e -> offSince.put(h, h.getSimulation().clock()));
            h.addOnStartupListener(e -> {
                Double start = offSince.remove(h);
                if (start != null && h.getSimulation().clock() - start >= 3000) earned = true;
            });
        }
    }
    private double lastShutdownPlan = Double.NEGATIVE_INFINITY;

    boolean hasShutdownPlan() { return shutdownPlanned; }
    int consolidationHistorySteps(int defaultSteps, int batchSize, double now) {
        if (Boolean.getBoolean("coe619.stallHistory") && shutdownPlanned && batchSize == 4
            && now - lastShutdownPlan >= 3600) return defaultSteps - 1;
        return defaultSteps;
    }
    void recordShutdownPlan(double now) {
        observePowerForRelief();
        lastShutdownPlan = now;
        shutdownPlanned = true;
    }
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
    public double forecastRiskThreshold(Host host){return forecastRiskThreshold(host,host.getVmList());}
    public double forecastRiskThreshold(Host host,java.util.Collection<Vm> members){
        double physical=Double.parseDouble(System.getProperty("coe619.forecastRiskThreshold",Double.toString(getOverUtilizationThreshold(host))));
        if(!Double.isFinite(physical) || physical<=0 || physical>1)throw new IllegalArgumentException("Invalid forecast risk threshold");
        if(!System.getProperty("coe619.forecastRule","static").equals("step"))return physical;
        var ordered=members.stream().distinct().sorted(Comparator.comparingLong(Vm::getId)).toList();
        double now=host.getSimulation().clock(),current=0,past=0;boolean missing=false;
        long previousBin=(long)Math.floor(now/300)-1;
        for(Vm vm:ordered){
            current+=ConsolidationExperiment.rawVmDemand(vm,now);
            var history=ConsolidationExperiment.vmDemandObservations(vm);boolean found=false;
            for(int i=history.size()-1;i>=0;i--){var point=history.get(i);long bin=(long)Math.floor(point.time()/300);
                if(point.time()<now-1e-6 && bin==previousBin){past+=point.fraction()*vm.getTotalMipsCapacity();found=true;break;}
                if(bin<previousBin)break;
            }
            if(!found)missing=true;
        }
        double headroom=(1-getOverUtilizationThreshold(host))*host.getTotalMipsCapacity();
        double limit=missing || Math.abs(current-past)>headroom+1e-6?getOverUtilizationThreshold(host):physical;
        String ids=ordered.stream().map(vm->Long.toString(vm.getId())).collect(java.util.stream.Collectors.joining(";"));
        System.out.printf(java.util.Locale.ROOT,"FORECAST_STEP_LIMIT time=%s host=%d vms=%s current=%s past=%s missing=%s headroom=%s threshold=%s%n",now,host.getId(),ids,current,past,missing,headroom,limit);
        return limit;
    }
    private static boolean reliefReady(Host host) {
        if (Boolean.getBoolean("coe619.earnedRelief")
            && host.getDatacenter().getVmAllocationPolicy() instanceof ResearchRiskPolicy risk) {
            double now = host.getSimulation().clock();
            if (!risk.earned && risk.offSince.values().stream().anyMatch(t -> now - t >= 3000)) risk.earned = true;
            return risk.earned;
        }
        // Leave a full ten-interval settling period after planning an evacuation.
        if (Boolean.getBoolean("coe619.settledRelief")
            && host.getDatacenter().getVmAllocationPolicy() instanceof ResearchRiskPolicy risk)
            return host.getSimulation().clock() - risk.lastShutdownPlan >= 10 * 300;
        return !Boolean.getBoolean("coe619.warmRelief") || host.getSimulation().clock() >= 10 * 300;
    }
    private static VmSelectionPolicy selection() {
        String mode=System.getProperty("coe619.vmSelection","mmt");
        if (Boolean.getBoolean("coe619.fitRelief")) {
            var fallback = new VmSelectionPolicyMinimumMigrationTime();
            return host -> {
                if (!(host.getDatacenter().getVmAllocationPolicy() instanceof ResearchRiskPolicy risk))
                    return fallback.getVmToMigrate(host);
                boolean reliefAllowed = risk.hasShutdownPlan() && reliefReady(host);
                double now = host.getSimulation().clock();
                if (Boolean.getBoolean("coe619.checkResidualDemand")
                    && (reliefAllowed || Boolean.getBoolean("coe619.earlyResidualDemand"))
                    && ConsolidationExperiment.rawExecutingCpuFraction(host) > 1.0) {
                    var original = fallback.getVmToMigrate(host);
                    if (original.isPresent() && !leavesCpuRoom(host, original.get(), now)) {
                        var alternative = host.getMigratableVms().stream()
                            .filter(vm -> !vm.isInMigration() && leavesCpuRoom(host, vm, now))
                            .min(Comparator.comparingDouble((Vm vm) -> ConsolidationExperiment.rawVmDemand(vm, now))
                                .thenComparingLong(Vm::getId));
                        if (alternative.isPresent()) return alternative;
                    }
                }
                if (!reliefAllowed) return fallback.getVmToMigrate(host);
                if (Boolean.getBoolean("coe619.selectiveRelief")) {
                    var original = fallback.getVmToMigrate(host);
                    double deficit = (ConsolidationExperiment.rawExecutingCpuFraction(host) - 1.0)
                        * host.getTotalMipsCapacity();
                    if (original.isEmpty() || ConsolidationExperiment.rawVmDemand(original.get(), now) >= deficit)
                        return original;
                }
                if (Boolean.getBoolean("coe619.largestReliefVm")) {
                    return host.getMigratableVms().stream()
                        .filter(vm -> !vm.isInMigration())
                        .max(Comparator.comparingDouble((Vm vm) -> ConsolidationExperiment.rawVmDemand(vm, now))
                            .thenComparingLong(vm -> -vm.getId()));
                }
                double excess = (ConsolidationExperiment.rawExecutingCpuFraction(host) - (Boolean.getBoolean("coe619.exactRelief") ? 1.0 : riskThreshold()))
                    * host.getTotalMipsCapacity();
                if (Boolean.getBoolean("coe619.risingRelief")) {
                    var sufficient = host.getMigratableVms().stream().filter(vm -> !vm.isInMigration())
                        .filter(vm -> ConsolidationExperiment.rawVmDemand(vm, now) >= excess)
                        .max(Comparator.comparingDouble((Vm vm) -> UnderloadReservationPlanner.riskForecast(vm,host)
                            - ConsolidationExperiment.rawVmDemand(vm,now)).thenComparingLong(vm -> -vm.getId()));
                    if (sufficient.isPresent()) return sufficient;
                }
                // Prefer the smallest demand that restores headroom. Otherwise free the most CPU.
                return host.getMigratableVms().stream().filter(vm -> !vm.isInMigration())
                    .min(Comparator.comparingDouble((Vm vm) -> {
                        double d = ConsolidationExperiment.rawVmDemand(vm, now);
                        return d >= excess ? d : host.getTotalMipsCapacity() * 2 - d;
                    }).thenComparingLong(Vm::getId));
            };
        }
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
    private static boolean leavesCpuRoom(Host host, Vm removed, double now) {
        var remaining = host.getVmList().stream().filter(vm -> vm != removed).toList();
        double current = remaining.stream().mapToDouble(vm -> ConsolidationExperiment.rawVmDemand(vm, now)).sum();
        double forecastLimit = host.getTotalMipsCapacity()
            * (Boolean.getBoolean("coe619.residualForecastHeadroom") ? 0.90 : 1.0);
        return current <= host.getTotalMipsCapacity()
            && UnderloadReservationPlanner.groupRiskForecast(host, remaining)
                <= forecastLimit;
    }
    private static double recentRiseAllowance(Host host) {
        double now = host.getSimulation().clock();
        double largestRise = 0;
        double newer = ConsolidationExperiment.rawExecutingCpuFraction(host) * host.getTotalMipsCapacity();
        for (int step = 1; step <= 3 && now >= step * 300; step++) {
            double time = now - step * 300;
            double older = host.getVmList().stream()
                .filter(vm -> vm.getHost() == host && vm.isCreated())
                .mapToDouble(vm -> ConsolidationExperiment.rawVmDemand(vm, time)).sum();
            largestRise = Math.max(largestRise, newer - older);
            newer = older;
        }
        return Math.min(largestRise, 0.05 * host.getTotalMipsCapacity());
    }

    @Override public boolean isOverloaded(Host host) {
        if(!host.isActive() || host.getVmList().isEmpty())return false;
        double current=ConsolidationExperiment.rawExecutingCpuFraction(host);
        // Keep the admission margin for new arrivals. Existing VMs can
        // stay while the host can still serve their full CPU demand.
        if (Boolean.getBoolean("coe619.physicalTrigger")
            && (shutdownPlanned || !Boolean.getBoolean("coe619.waitForPlan"))) {
            // Preserve half the admission margin for sudden increases during transfer.
            double trigger = Boolean.getBoolean("coe619.triggerMargin") && reliefReady(host)
                ? (1.0 + getOverUtilizationThreshold(host)) / 2 : 1.0;
            if (Boolean.getBoolean("coe619.reactiveReliefMargin")) return current > getOverUtilizationThreshold(host);
            double warningFloor = Boolean.getBoolean("coe619.widerReliefWarning")
                ? 0.90 : getOverUtilizationThreshold(host);
            if (Boolean.getBoolean("coe619.earlyBusyRelief") && current > warningFloor
                && current <= trigger && host.getVmsMigratingIn().isEmpty() && host.getVmsMigratingOut().isEmpty()) {
                double forecast = UnderloadReservationPlanner.groupRiskForecast(host, host.getVmList());
                if (Boolean.getBoolean("coe619.reliefForecastBuffer")) {
                    // Keep half of the five-VM admission margin as a warning buffer.
                    forecast += 0.05 * host.getTotalMipsCapacity();
                }
                if (Boolean.getBoolean("coe619.recentRiseWarning")) forecast += recentRiseAllowance(host);
                if (forecast > host.getTotalMipsCapacity()) return true;
            }
            return current > trigger;
        }
        if(current>getOverUtilizationThreshold(host))return true;
        if(System.getProperty("coe619.riskMode").equals("current") || Boolean.getBoolean("coe619.forecastEvacuationOnly"))return false;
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
