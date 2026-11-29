package kfupm.coe619;

import org.apache.commons.math3.stat.descriptive.DescriptiveStatistics;
import org.cloudsimplus.allocationpolicies.migration.VmAllocationPolicyMigration;
import org.cloudsimplus.allocationpolicies.migration.VmAllocationPolicyMigrationAbstract;
import org.cloudsimplus.allocationpolicies.migration.VmAllocationPolicyMigrationDynamicUpperThresholdFirstFit;
import org.cloudsimplus.allocationpolicies.migration.VmAllocationPolicyMigrationStaticThreshold;
import org.cloudsimplus.brokers.DatacenterBroker;
import org.cloudsimplus.brokers.DatacenterBrokerSimple;
import org.cloudsimplus.cloudlets.Cloudlet;
import org.cloudsimplus.cloudlets.CloudletSimple;
import org.cloudsimplus.core.CloudSimPlus;
import org.cloudsimplus.datacenters.DatacenterSimple;
import org.cloudsimplus.hosts.Host;
import org.cloudsimplus.hosts.HostSimple;
import org.cloudsimplus.hosts.HostStateHistoryEntry;
import org.cloudsimplus.power.models.PowerModelHostSimple;
import org.cloudsimplus.resources.Pe;
import org.cloudsimplus.resources.PeSimple;
import org.cloudsimplus.schedulers.vm.VmSchedulerTimeShared;
import org.cloudsimplus.selectionpolicies.VmSelectionPolicyMinimumMigrationTime;
import org.cloudsimplus.util.Log;
import org.cloudsimplus.utilizationmodels.UtilizationModelPlanetLab;
import org.cloudsimplus.vms.Vm;
import org.cloudsimplus.vms.VmSimple;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.stream.Stream;

/**
 * Unified experiment harness: runs one consolidation policy (THR, IQR, or predictive LR)
 * on one workload scenario and returns its metrics.
 *
 * <p>Differences from the original baseline classes (kept unchanged for PR1 reproducibility):
 * <ul>
 *   <li>Idle hosts are shut down after {@link Config#idleShutdownSeconds}, so consolidation can
 *       actually save idle power. The original baselines never power hosts off.</li>
 *   <li>PDM denominator: total length of the VM's finished cloudlets; if none finished (full-day
 *       PlanetLab runs), VM MIPS capacity x VM execution time is used instead.</li>
 *   <li>Legacy unmet demand compares the framework requested-CPU API with its VM allocation.
 *       These values can hide losses because requested CPU depends on the granted share.
 *       The opt-in fluid study instead samples nominal trace demand minus delivered work
 *       after host updates. Neither is an exact continuous performance-loss integral.</li>
 * </ul>
 *
 * <p>Run with {@code -Dcoe619.trace=true} to print migrations and host power events.</p>
 */
public final class ConsolidationExperiment {

    public enum Policy { THR, IQR, LR }

    /** Do not power down an empty destination while a VM is on its way to it. */
    static class MigrationAwareHost extends HostSimple {
        MigrationAwareHost(long ram, long bandwidth, long storage, List<Pe> pes) {
            super(ram, bandwidth, storage, pes);
        }

        @Override
        public double updateProcessing(final double time) {
            final double deadline = getIdleShutdownDeadline();
            final boolean protect = Boolean.parseBoolean(System.getProperty("coe619.powerGuard", "true"))
                && !getVmsMigratingIn().isEmpty();
            if (protect) setIdleShutdownDeadline(-1);
            try {
                return super.updateProcessing(time);
            } finally {
                if (protect) setIdleShutdownDeadline(deadline);
            }
        }
    }

    public static final double UPPER_THRESHOLD = 0.80;
    public static final double IQR_SAFETY = 0.75;
    public static final int LR_WINDOW = 10;
    public static final double SCHEDULING_INTERVAL = 300;
    public static final double MIGRATION_PENALTY = 0.10;
    public static final double SATURATION = 0.999;

    private static final boolean TRACE = Boolean.getBoolean("coe619.trace");

    private static void trace(final String fmt, final Object... args) {
        if (TRACE) {
            System.out.println("  [trace] " + String.format(Locale.ROOT, fmt, args));
        }
    }

    private static final int HOST_PES = 8;
    private static final int HOST_MIPS = 1000;
    private static final int HOST_RAM = 16384;
    private static final long HOST_BW = 10_000;
    private static final long HOST_STORAGE = 1_000_000;
    private static final int VM_PES = 2;
    private static final int VM_MIPS = 1000;
    private static final int VM_RAM = 2048;
    private static final long VM_BW = 1000;
    private static final long VM_STORAGE = 10_000;

    /**
     * @param cloudletLength MI per PE; a negative value keeps cloudlets running until the
     *                       simulation ends (used for full-day PlanetLab runs)
     */
    public record Config(String scenario, Policy policy, List<Path> traces, int hosts,
                         long cloudletLength, double durationSeconds,
                         double idleShutdownSeconds, long seed) {
        public int vms() {
            return traces.size();
        }
    }

    public record Result(Config config, double energyJ, double slatah, double pdm, double slav,
                         double esv, double unmetDemand, int migrations, double activeHostHours,
                         int vmsCreated, int cloudletsFinished, double endTime,
                         long lrPredictions, long lrPredictiveTriggers) {

        public double energyKwh() {
            return energyJ / 3_600_000.0;
        }

        public static String csvHeader() {
            return "scenario,policy,seed,hosts,vms,energy_j,energy_kwh,slatah,pdm,slav,esv,"
                + "unmet_demand,migrations,active_host_hours,vms_created,cloudlets_finished,"
                + "end_time_s,lr_predictions,lr_predictive_triggers";
        }

        public String toCsv() {
            return String.format(Locale.ROOT,
                "%s,%s,%d,%d,%d,%.2f,%.6f,%.9e,%.9e,%.9e,%.9e,%.9e,%d,%.4f,%d,%d,%.1f,%d,%d",
                config.scenario(), config.policy(), config.seed(), config.hosts(), config.vms(),
                energyJ, energyKwh(), slatah, pdm, slav, esv, unmetDemand, migrations,
                activeHostHours, vmsCreated, cloudletsFinished, endTime, lrPredictions,
                lrPredictiveTriggers);
        }
    }

    private final Config config;
    private final CloudSimPlus simulation;
    private final List<Host> hosts = new ArrayList<>();
    private final List<Vm> vms = new ArrayList<>();
    private final Map<Vm, Double> migrationStart = new HashMap<>();
    private final Map<Vm, Host> migrationSource = new HashMap<>();
    private final Map<Vm, Double> migrationTime = new HashMap<>();
    private record PowerObservation(double time, boolean active) { }
    private final Map<Long, List<PowerObservation>> powerObservations = new HashMap<>();
    private int migrations;
    private int inactiveWorkSamples;

    // Demand sampling (once per scheduling interval): MIPS x seconds summed over all VMs.
    private final List<String> nominalCpuAudit = new ArrayList<>();
    private double demandMipsSeconds;
    private double unmetMipsSeconds;
    private double nextSample = SCHEDULING_INTERVAL;
    private List<Cloudlet> cloudletList = List.of();

    private VmAllocationPolicyMigration allocationPolicy;
    private DatacenterBroker broker;

    private ConsolidationExperiment(final Config config) {
        this.config = config;
        this.simulation = new CloudSimPlus();
    }

    public static Result run(final Config config) {
        return new ConsolidationExperiment(config).execute();
    }

    private Result execute() {
        Log.setLevel(ch.qos.logback.classic.Level.ERROR);
        if (Boolean.getBoolean("coe619.evaluateForecast")) {
            System.out.println("CASE_START scenario=" + config.scenario() + " policy=" + config.policy());
        }
        final boolean boundedObservation = boundedWindow();
        if (!boundedObservation) simulation.terminateAt(config.durationSeconds());

        final DatacenterSimple dc = createDatacenter();
        broker = new DatacenterBrokerSimple(simulation);
        if (Boolean.getBoolean("coe619.mixedJobs")) {
            // Separate lifecycle benchmark: completed batch VMs release their resources.
            broker.setVmDestructionDelay(1);
            System.out.println("MIXED_JOB_WORKLOAD shortMIperPE=5000000 longMIperPE=" + config.cloudletLength()
                + " longVmIndexModulo4=3 finishedVmDestructionDelaySeconds=1");
            System.out.println("MEASUREMENT_WINDOW start=0 end=" + config.durationSeconds()
                + " energyAndDemandBounded=true end_time_sRetainsActualClock=true");
        }
        broker.addOnVmsCreatedListener(info -> {
            allocationPolicy.setFindHostForVmFunction(null); // later placements use the policy
            broker.removeOnVmsCreatedListener(info.getListener());
        });

        createVms();
        broker.submitVmList(vms);
        final List<Cloudlet> cloudlets = createCloudlets();
        for (int i = 0; i < cloudlets.size(); i++) {
            broker.bindCloudletToVm(cloudlets.get(i), vms.get(i));
        }
        broker.submitCloudletList(cloudlets);

        final int n = vms.size();
        cloudletList = cloudlets;
        simulation.addOnClockTickListener(info -> {
            // The framework drains pending events after terminateAt. New experimental
            // migrations must not create further work outside their measurement window.
            if (boundedWindow()
                && info.getTime() >= config.durationSeconds() && dc.isMigrationsEnabled()) {
                dc.disableMigrations();
                System.out.printf(Locale.ROOT, "MIGRATION_HORIZON_REACHED time=%.3f limit=%.3f%n",
                    info.getTime(), config.durationSeconds());
            }
            if(!Boolean.getBoolean("coe619.fluidCpu"))sampleDemand(Boolean.getBoolean("coe619.exactWindow")?simulation.clock():info.getTime());
        });

        if (boundedObservation) {
            // Public synchronous API avoids the framework's unbounded final-event
            // drain when an experimental policy keeps scheduling future actions.
            simulation.startSync();
            while (simulation.clock() < config.durationSeconds()) {
                simulation.runFor(config.durationSeconds() - simulation.clock());
            }
            dc.disableMigrations();
            hosts.forEach(host -> host.updateProcessing(config.durationSeconds()));
            sampleDemand(config.durationSeconds());
            simulation.abort(); // intentional observation cutoff, not a failed experiment
            System.out.printf(Locale.ROOT, "BOUNDED_OBSERVATION_COMPLETE time=%.3f%n", simulation.clock());
        } else {
            simulation.start();
        }

        if (Boolean.getBoolean("coe619.evaluateForecast") && allocationPolicy instanceof PredictiveLinearRegressionPolicy predictor) {
            predictor.finishForecastEvaluation();
        }

        final int created = broker.getVmCreatedList().size();
        if (created != n) {
            throw new IllegalStateException("Only " + created + "/" + n + " VMs were created");
        }
        if (Boolean.getBoolean("coe619.auditPower")) {
            System.out.printf(Locale.ROOT, "POWER_AUDIT scenario=%s policy=%s inactiveWorkSamples=%d%n",
                config.scenario(), config.policy(), inactiveWorkSamples);
        }
        auditPlacement();
        exportForecastObservations();
        exportMigrationMetricAudit();
        exportNominalCpuAudit();
        return computeResult(dc, cloudlets);
    }

    private void exportNominalCpuAudit() {
        final String directory=System.getProperty("coe619.nominalCpuAuditDirectory");
        if(directory==null)return;
        final List<String> rows=new ArrayList<>();
        rows.add("listener_time,observation_time,vm,raw_at_listener_mips,raw_demand_mips,delivered_work_mips,legacy_demand_mips,legacy_allocation_mips,weight_seconds,migrating,legacy_skipped");
        rows.addAll(nominalCpuAudit);
        try {
            Path output=Path.of(directory).resolve(config.scenario()+"-"+config.policy()+"-samples.csv");
            Files.createDirectories(output.getParent());Files.write(output,rows);
        } catch(IOException ex){throw new IllegalStateException("Cannot export nominal CPU audit",ex);}
    }
    public static double rawVmDemand(Vm vm,double time) {
        double sum=0;
        for(var execution:vm.getCloudletScheduler().getCloudletExecList())sum+=rawJobDemand(execution.getCloudlet(),vm,time);
        return sum;
    }
    public static double rawExecutingCpuFraction(Host host) {
        return host.getVmList().stream().filter(vm->vm.getHost()==host && vm.isCreated() && !host.getVmsMigratingIn().contains(vm))
            .sorted(java.util.Comparator.comparingLong(Vm::getId)).mapToDouble(vm->rawVmDemand(vm,host.getSimulation().clock())).sum()/host.getTotalMipsCapacity();
    }
    private static double rawJobDemand(Cloudlet job,Vm vm,double time) {
        double value=job.getUtilizationModelCpu().getUtilization(time);
        if(job.getUtilizationModelCpu().getUnit()!=org.cloudsimplus.utilizationmodels.UtilizationModel.Unit.ABSOLUTE)value*=vm.getMips();
        return value*job.getPesNumber();
    }
    /** Requested demand for overload destination tests, excluding the temporary clone. */
    public static double resolvedUpperThreshold(VmAllocationPolicyMigration policy,Host host) {
        for(int depth=0;depth<8;depth++) {
            double value=policy.getOverUtilizationThreshold(host);
            if(value==Double.MAX_VALUE && policy instanceof org.cloudsimplus.allocationpolicies.migration.VmAllocationPolicyMigrationDynamicUpperThreshold dynamic) {
                policy=dynamic.getFallbackVmAllocationPolicy();continue;
            }
            if(!Double.isFinite(value) || value<0 || value>1)throw new IllegalStateException("Invalid effective CPU threshold: "+value);
            return value;
        }
        throw new IllegalStateException("Cyclic threshold fallback");
    }
    public static double prospectiveRawCpu(VmAllocationPolicyMigration policy,Host host,Vm candidate,Vm temporary) {
        double sum=0;boolean present=false;
        java.util.Set<Vm> desired=java.util.Collections.newSetFromMap(new java.util.IdentityHashMap<>());
        desired.addAll(host.getVmList());desired.addAll(host.getVmsMigratingIn());
        for(Vm vm:desired.stream().sorted(java.util.Comparator.comparingLong(Vm::getId)).toList()) {
            if(vm==temporary)continue;
            sum+=rawVmDemand(vm,host.getSimulation().clock());if(vm==candidate)present=true;
        }
        if(!present)sum+=rawVmDemand(candidate,host.getSimulation().clock());
        double fraction=sum/host.getTotalMipsCapacity();
        return fraction>resolvedUpperThreshold(policy,host)?Double.POSITIVE_INFINITY:fraction;
    }
    public static double rawPowerAfterAllocation(Host host,Vm candidate) {
        java.util.Set<Vm> desired=java.util.Collections.newSetFromMap(new java.util.IdentityHashMap<>());
        desired.addAll(host.getVmList());desired.addAll(host.getVmsMigratingIn());desired.add(candidate);
        double sum=desired.stream().sorted(java.util.Comparator.comparingLong(Vm::getId)).mapToDouble(vm->rawVmDemand(vm,host.getSimulation().clock())).sum();
        double fraction=sum/host.getTotalMipsCapacity();
        if(fraction>1+1e-9)throw new IllegalStateException("Unsafe fluid power proposal: "+fraction);
        return Math.min(1,fraction);
    }

    /** Observation only: audit migration costs and VM timing without changing stored metrics. */
    private void exportMigrationMetricAudit() {
        final String directory = System.getProperty("coe619.metricAuditDirectory");
        if (directory == null) return;
        if (!boundedWindow()) {
            throw new IllegalStateException("Migration metric audit requires exact-window observation");
        }
        final double end = Math.min(simulation.clock(), config.durationSeconds());
        final List<String> rows = new ArrayList<>();
        rows.add("vm,trace,capacity_mips,job_start,job_finish,job_status,last_vm_start,vm_stop,vm_execution_seconds,completed_transfer_seconds,pending_transfer_seconds,observed_end,finished_work_mi,legacy_denominator_mi,job_length_mi,progress_mi");
        for (int i = 0; i < vms.size(); i++) {
            final Vm vm = vms.get(i);
            final Cloudlet job = cloudletList.get(i);
            final Double pending = migrationStart.get(vm);
            final double pendingSeconds = pending == null ? 0 : Math.max(0, end - pending);
            double finishedWork = 0;
            for (org.cloudsimplus.cloudlets.CloudletExecution finished : vm.getCloudletScheduler().getCloudletFinishedList()) {
                finishedWork += finished.getCloudlet().getTotalLength();
            }
            final double legacyDenominator = finishedWork > 0 ? finishedWork : vm.getTotalMipsCapacity() * vm.getTotalExecutionTime();
            final String trace = "\"" + config.traces().get(i).toString().replace("\"", "\"\"") + "\"";
            rows.add(vm.getId() + "," + trace + "," + vm.getTotalMipsCapacity() + "," + job.getExecStartTime()
                + "," + job.getFinishTime() + "," + job.getStatus() + "," + vm.getStartTime() + "," + vm.getStopTime()
                + "," + vm.getTotalExecutionTime() + "," + migrationTime.getOrDefault(vm, 0.0)
                + "," + pendingSeconds + "," + end + "," + finishedWork + "," + legacyDenominator + "," + job.getTotalLength() + "," + job.getFinishedLengthSoFar()*job.getPesNumber());
        }
        try {
            final Path output = Path.of(directory).resolve(config.scenario() + "-" + config.policy() + "-vms.csv");
            Files.createDirectories(output.getParent());
            Files.write(output, rows);
        } catch (IOException ex) {
            throw new IllegalStateException("Cannot export migration metric audit", ex);
        }
    }

    /** End-window correctness check only; never changes the migration policy. */
    private void auditPlacement() {
        if (!Boolean.getBoolean("coe619.auditPlacement")) return;
        final Map<Vm, Integer> copies = new java.util.IdentityHashMap<>();
        int repeated = 0, wrongHost = 0, overCapacity = 0, missing = 0, crossHost = 0, notCreated = 0;
        for (final Host host : hosts) {
            final var seen = java.util.Collections.newSetFromMap(new java.util.IdentityHashMap<Vm, Boolean>());
            double reserved = 0;
            for (final Vm vm : host.getVmList()) {
                if (!seen.add(vm)) repeated++;
                copies.merge(vm, 1, Integer::sum);
                if (!vm.isCreated() && !vm.isInMigration()) notCreated++;
                reserved += vm.getTotalMipsCapacity();
                if (vm.getHost() != host && !host.getVmsMigratingIn().contains(vm)) wrongHost++;
            }
            if (reserved > host.getTotalMipsCapacity()*(Boolean.getBoolean("coe619.fluidCpu")?2:1) + 1e-9
                || host.getCpuMipsUtilization()>host.getTotalMipsCapacity()+1e-6) overCapacity++;
        }
        for (int i = 0; i < vms.size(); i++) {
            final Vm vm = vms.get(i);
            final int count = copies.getOrDefault(vm, 0);
            if (count > 1 && !vm.isInMigration()) crossHost++;
            // Graceful termination intentionally destroys unfinished VMs; exact-window observation does not.
            if (boundedWindow()
                && cloudletList.get(i).getStatus() != Cloudlet.Status.SUCCESS && count == 0) missing++;
        }
        System.out.printf(Locale.ROOT,
            "PLACEMENT_AUDIT scenario=%s policy=%s repeatedEntries=%d crossHostWithoutMigration=%d wrongHost=%d overCapacity=%d missingUnfinished=%d residentNotCreated=%d%n",
            config.scenario(), config.policy(), repeated, crossHost, wrongHost, overCapacity, missing, notCreated);
        if (repeated + crossHost + wrongHost + overCapacity + missing + notCreated != 0)
            throw new IllegalStateException("Invalid end-window placement; do not use these experiment metrics");
    }

    /** Evaluation-only export; the predictor never reads this future observation file. */
    private void exportForecastObservations() {
        final String directory = System.getProperty("coe619.forecastAuditDirectory");
        if (directory == null || config.policy() != Policy.LR) return;
        final Path output = Path.of(directory).resolve(config.scenario() + ".csv.gz");
        try {
            Files.createDirectories(output.getParent());
            try (var writer = new java.io.BufferedWriter(new java.io.OutputStreamWriter(
                new java.util.zip.GZIPOutputStream(Files.newOutputStream(output)), java.nio.charset.StandardCharsets.UTF_8))) {
                writer.write("kind,host,time,active,allocated_mips,capacity_mips\n");
                for (final Host host : hosts) {
                    for (final HostStateHistoryEntry entry : host.getStateHistory()) {
                        writer.write("cpu," + host.getId() + "," + entry.time() + "," + entry.active()
                            + "," + entry.allocatedMips() + "," + host.getTotalMipsCapacity() + "\n");
                    }
                    for (final PowerObservation entry : powerObservations.getOrDefault(host.getId(), List.of())) {
                        writer.write("power," + host.getId() + "," + entry.time() + "," + entry.active()
                            + ",0," + host.getTotalMipsCapacity() + "\n");
                    }
                }
            }
            final List<String> jobs = new ArrayList<>();
            // Vm.getStartTime can reset on allocation; it is not the original birth time.
            jobs.add("vm,last_allocation_start,finish,completed,length_mi_per_pe,vm_pes,vm_mips,host_pes,host_mips");
            for (int i = 0; i < vms.size(); i++) {
                final Vm vm = vms.get(i);
                final Cloudlet job = cloudletList.get(i);
                final boolean completed = job.getStatus() == Cloudlet.Status.SUCCESS && job.getFinishTime() <= config.durationSeconds();
                jobs.add(vm.getId() + "," + vm.getStartTime() + "," + (completed ? job.getFinishTime() : "")
                    + "," + completed + "," + job.getLength() + "," + VM_PES + "," + VM_MIPS + "," + HOST_PES + "," + HOST_MIPS);
            }
            Files.write(output.resolveSibling(config.scenario() + "-jobs.csv"), jobs);
        } catch (IOException ex) {
            throw new IllegalStateException("Cannot save forecast observations: " + output, ex);
        }
    }

    /**
     * Once per scheduling interval, compares each running VM's trace demand with the MIPS
     * its host actually allocated. Guarded so the cost is one pass over the VMs per interval,
     * not per clock tick.
     */
    private static boolean boundedWindow(){return Boolean.getBoolean("coe619.mixedJobs") || Boolean.getBoolean("coe619.exactWindow");}
    public record VmDemandPoint(double time, double fraction) { }
    private static final Map<Vm, List<VmDemandPoint>> researchVmDemand = new java.util.IdentityHashMap<>();
    public static List<VmDemandPoint> vmDemandObservations(Vm vm) {
        return List.copyOf(researchVmDemand.getOrDefault(vm, List.of()));
    }

    private void sampleDemand(final double now) {
        if (now < nextSample) {
            return;
        }
        nextSample += SCHEDULING_INTERVAL;
        final double sampleSeconds = boundedWindow()
            ? Math.max(0, Math.min(SCHEDULING_INTERVAL, config.durationSeconds() - now)) : SCHEDULING_INTERVAL;
        for (int i = 0; i < vms.size(); i++) {
            final Vm vm = vms.get(i);
            final Cloudlet c = cloudletList.get(i);
            if(System.getProperty("coe619.nominalCpuAuditDirectory")!=null && c.getStatus()==Cloudlet.Status.INEXEC) {
                boolean skipped=vm.getHost()==Host.NULL;
                double observedAt=simulation.clock();
                double rawAtListener=rawJobDemand(c,vm,now);
                double raw=rawJobDemand(c,vm,observedAt);
                double delivered=!skipped && vm.getHost().isActive() && vm.isCreated()?vm.getTotalCpuMipsUtilization(observedAt):0;
                double legacyDemand=vm.getCpuPercentRequested()*vm.getTotalMipsCapacity();
                double allocation=skipped?0:vm.getHost().getVmScheduler().getTotalAllocatedMipsForVm(vm);
                nominalCpuAudit.add(now+","+observedAt+","+vm.getId()+","+rawAtListener+","+raw+","+delivered+","+legacyDemand+","+allocation+","+sampleSeconds+","+vm.isInMigration()+","+skipped);
            }
            if (c.getStatus() != Cloudlet.Status.INEXEC || vm.getHost() == Host.NULL) {
                continue;
            }
            final double demand = Boolean.getBoolean("coe619.fluidCpu")?rawJobDemand(c,vm,simulation.clock()):vm.getCpuPercentRequested() * vm.getTotalMipsCapacity();
            if (Boolean.getBoolean("coe619.collectVmDemand")) {
                var points = researchVmDemand.computeIfAbsent(vm, ignored -> new ArrayList<>());
                double observedAt=simulation.clock();
                if (points.isEmpty() || observedAt - points.get(points.size()-1).time() >= SCHEDULING_INTERVAL - 1e-6) {
                    double observedDemand=Boolean.getBoolean("coe619.fluidCpu")?rawJobDemand(c,vm,observedAt):demand;
                    points.add(new VmDemandPoint(observedAt, observedDemand / vm.getTotalMipsCapacity()));
                    System.out.printf(Locale.ROOT,"VM_DEMAND_SAMPLE time=%s listener=%s vm=%d fraction=%s%n",observedAt,now,vm.getId(),observedDemand/vm.getTotalMipsCapacity());
                }
            }
            final double allocated = Boolean.getBoolean("coe619.fluidCpu")?vm.getTotalCpuMipsUtilization(simulation.clock()):vm.getHost().getVmScheduler().getTotalAllocatedMipsForVm(vm);
            if (Boolean.getBoolean("coe619.auditPower") && !vm.getHost().isActive() && demand > 1e-9 && allocated > 1e-9) {
                inactiveWorkSamples++;
                if (inactiveWorkSamples <= 8) {
                    System.out.printf(Locale.ROOT,
                        "POWER_INVARIANT time=%.3f host=%d vm=%d demand=%.3f allocated=%.3f%n",
                        now, vm.getHost().getId(), vm.getId(), demand, allocated);
                }
            }
            demandMipsSeconds += demand * sampleSeconds;
            unmetMipsSeconds += Math.max(0, demand - allocated) * sampleSeconds;
        }
    }

    private Result computeResult(final DatacenterSimple dc, final List<Cloudlet> cloudlets) {
        double energy = 0;
        double slatahSum = 0;
        int activeHosts = 0;
        double activeSeconds = 0;
        int inactiveCpuEntries = 0;
        final boolean boundedWindow = boundedWindow();
        for (final Host host : hosts) {
            // The framework exposes a LinkedList: indexed access would be quadratic.
            final List<HostStateHistoryEntry> h = new ArrayList<>(host.getStateHistory());
            if (Boolean.getBoolean("coe619.auditPower")) {
                for (final HostStateHistoryEntry entry : h) {
                    if (!entry.active() && entry.allocatedMips() > 1e-9) inactiveCpuEntries++;
                }
            }
            double active = 0;
            double saturated = 0;
            for (int i = 1; i < h.size(); i++) {
                final HostStateHistoryEntry prev = h.get(i - 1);
                final HostStateHistoryEntry curr = h.get(i);
                if (!prev.active()) {
                    continue;
                }
                final double dt = (boundedWindow ? Math.min(curr.time(), config.durationSeconds()) : curr.time()) - prev.time();
                if (dt <= 0) continue;
                final double uPrev = HostCpuUtilization.fractionOfCapacity(host, prev);
                final double uCurr = curr.active() ? HostCpuUtilization.fractionOfCapacity(host, curr) : uPrev;
                final double uEnd = boundedWindow && curr.time() > config.durationSeconds()
                    ? uPrev + (uCurr - uPrev) * dt / (curr.time() - prev.time()) : uCurr;
                double averageUtilization=Boolean.getBoolean("coe619.fluidCpu")?uPrev:(uPrev+uEnd)/2.0;
                if(averageUtilization>1+1e-9)throw new IllegalStateException("Recorded CPU work exceeded physical capacity: "+averageUtilization);
                energy += host.getPowerModel().getPower(Math.min(1,averageUtilization)) * dt;
                active += dt;
                if (uPrev >= SATURATION) {
                    saturated += dt;
                }
            }
            if (active > 0) {
                slatahSum += saturated / active;
                activeHosts++;
                activeSeconds += active;
            }
        }
        final double slatah = activeHosts > 0 ? slatahSum / activeHosts : 0;

        double pdmSum = 0;
        int pdmVms = 0;
        for (int i = 0; i < vms.size(); i++) {
            final Vm vm = vms.get(i);
            double requestedInstructions = 0;
            for (org.cloudsimplus.cloudlets.CloudletExecution cle : vm.getCloudletScheduler().getCloudletFinishedList()) {
                requestedInstructions += cle.getCloudlet().getTotalLength();
            }
            if (requestedInstructions <= 0) {
                requestedInstructions = vm.getTotalMipsCapacity() * vm.getTotalExecutionTime();
            }
            if (requestedInstructions > 0) {
                final double degraded = MIGRATION_PENALTY * vm.getTotalMipsCapacity()
                    * migrationTime.getOrDefault(vm, 0.0);
                pdmSum += degraded / requestedInstructions;
                pdmVms++;
            }
        }
        final double pdm = pdmVms > 0 ? pdmSum / pdmVms : 0;
        final double slav = slatah * pdm;
        final double energyKwh = energy / 3_600_000.0;
        double unmet = demandMipsSeconds > 0 ? unmetMipsSeconds / demandMipsSeconds : 0;
        if(Boolean.getBoolean("coe619.fluidCpu")) {
            double offered=0,delivered=0;long slices=0;
            for(Host host:hosts)try {
                offered+=(Double)host.getClass().getMethod("getOfferedMi").invoke(host);
                delivered+=(Double)host.getClass().getMethod("getDeliveredMi").invoke(host);
                slices+=(Long)host.getClass().getMethod("getPositiveSlices").invoke(host);
            } catch(ReflectiveOperationException ex){throw new IllegalStateException("Missing elapsed-work accounting",ex);}
            if(delivered>offered+Math.max(1e-6,offered*1e-12))throw new IllegalStateException("Delivered CPU exceeds offered work");
            double exactOffered=0,progress=0;
            for(Cloudlet job:cloudlets)try {
                if(job.getStatus()!=Cloudlet.Status.INEXEC)throw new IllegalStateException("Temporal study requires persistent executing jobs");
                exactOffered+=(Double)job.getUtilizationModelCpu().getClass().getMethod("offeredBetween",double.class,double.class).invoke(job.getUtilizationModelCpu(),job.getExecStartTime(),config.durationSeconds())*job.getPesNumber();
                progress+=job.getFinishedLengthSoFar()*job.getPesNumber();
            } catch(ReflectiveOperationException ex){throw new IllegalStateException("Missing offered-work integral",ex);}
            if(Math.abs(offered-exactOffered)>Math.max(.01,exactOffered*1e-10))throw new IllegalStateException("Unaccounted CPU interval: offered="+offered+" exact="+exactOffered);
            if(Math.abs(progress-delivered)>4.*slices+.01)throw new IllegalStateException("Job progress and delivered CPU disagree");
            unmet=offered>0?Math.max(0,offered-delivered)/offered:0;
            double energyFromWork=175*activeSeconds+75*delivered/(HOST_PES*(double)HOST_MIPS);
            if(Math.abs(energy-energyFromWork)>.1)throw new IllegalStateException("Energy and elapsed CPU work disagree: energy="+energy+" fromWork="+energyFromWork);
            System.out.printf(Locale.ROOT,"FLUID_WORK_AUDIT scenario=%s policy=%s offeredMI=%s deliveredMI=%s shortfall=%s positiveSlices=%d roundingBoundMI=%s energyFromWorkJ=%s exactOfferedMI=%s progressMI=%s%n",config.scenario(),config.policy(),offered,delivered,unmet,slices,4.*slices,energyFromWork,exactOffered,progress);
        }

        long predictions = 0;
        long triggers = 0;
        if (allocationPolicy instanceof PredictiveLinearRegressionPolicy lr) {
            predictions = lr.getPredictionCount();
            triggers = lr.getPredictiveTriggerCount();
        }

        final int finished = (int) broker.getCloudletFinishedList().stream()
            .filter(c -> c.getStatus() == Cloudlet.Status.SUCCESS)
            .filter(c -> !boundedWindow || c.getFinishTime() <= config.durationSeconds()).count();
        if (Boolean.getBoolean("coe619.auditPower")) {
            System.out.printf(Locale.ROOT, "POWER_HISTORY_AUDIT scenario=%s policy=%s inactiveCpuEntries=%d%n",
                config.scenario(), config.policy(), inactiveCpuEntries);
        }
        return new Result(config, energy, slatah, pdm, slav, energyKwh * slav, unmet, migrations,
            activeSeconds / 3600.0, broker.getVmCreatedList().size(), finished,
            simulation.clock(), predictions, triggers);
    }

    private DatacenterSimple createDatacenter() {
        for (int i = 0; i < config.hosts(); i++) {
            final List<Pe> pes = new ArrayList<>(HOST_PES);
            for (int j = 0; j < HOST_PES; j++) {
                pes.add(new PeSimple(HOST_MIPS));
            }
            final Host host;
            if(Boolean.getBoolean("coe619.fluidCpu")) {
                try {host=(Host)Class.forName("kfupm.coe619.FluidHost").getConstructor(long.class,long.class,long.class,List.class)
                    .newInstance((long)HOST_RAM,HOST_BW,HOST_STORAGE,pes);}
                catch(ReflectiveOperationException ex){throw new IllegalStateException("Prepare fluid host classes",ex);}
            } else host=new MigrationAwareHost(HOST_RAM,HOST_BW,HOST_STORAGE,pes);
            host.setRamProvisioner(new HostLocalResourceProvisioner(host.getRamProvisioner().getPmResource()));
            host.setBwProvisioner(new HostLocalResourceProvisioner(host.getBwProvisioner().getPmResource()));
            if(Boolean.getBoolean("coe619.fluidCpu")) {
                try {host.setVmScheduler((org.cloudsimplus.schedulers.vm.VmScheduler)Class.forName("kfupm.coe619.FluidVmScheduler").getConstructor().newInstance());}
                catch(ReflectiveOperationException ex){throw new IllegalStateException("Prepare fluid scheduler",ex);}
            } else host.setVmScheduler(new VmSchedulerTimeShared());
            host.setPowerModel(new PowerModelHostSimple(250, 175));
            host.setStateHistoryEnabled(true);
            if (config.idleShutdownSeconds() >= 0) {
                host.setIdleShutdownDeadline(config.idleShutdownSeconds());
            }
            hosts.add(host);
        }

        final DatacenterSimple dc;
        if(Boolean.getBoolean("coe619.fluidCpu")) {
            try {dc=(DatacenterSimple)Class.forName("kfupm.coe619.FluidDatacenter").getConstructor(CloudSimPlus.class,List.class).newInstance(simulation,hosts);}
            catch(ReflectiveOperationException ex){throw new IllegalStateException("Prepare fluid datacenter",ex);}
        } else dc=new DatacenterSimple(simulation,hosts);
        allocationPolicy = createPolicy(config.policy());
        // Diagnostic environment only: isolate forecasting from the CloudSim 8.0.0
        // underloaded-host immutable-map defect. Applies to every policy equally.
        if (Boolean.getBoolean("coe619.noUnderload")) {
            allocationPolicy.setUnderUtilizationThreshold(1e-9);
        }
        ((VmAllocationPolicyMigrationAbstract) allocationPolicy).setFindHostForVmFunction(
            (policy, vm) -> policy.getHostList().stream()
                .map(h -> (Host) h)
                .filter(h -> h.isSuitableForVm(vm))
                .findFirst());
        dc.setVmAllocationPolicy(allocationPolicy);
        if(Boolean.getBoolean("coe619.fluidCpu")) {
            hosts.get(hosts.size()-1).addOnUpdateProcessingListener(info->{
                if(cloudletList.isEmpty())return;
                if(simulation.clock()<1 && cloudletList.stream().anyMatch(job->job.getStatus()!=Cloudlet.Status.INEXEC && job.getStatus()!=Cloudlet.Status.SUCCESS))return;
                sampleDemand(simulation.clock());
            });
        }
        if (System.getProperty("coe619.forecastAuditDirectory") != null && config.policy() == Policy.LR) {
            for (final Host host : hosts) {
                final List<PowerObservation> events = new ArrayList<>();
                events.add(new PowerObservation(simulation.clock(), host.isActive()));
                powerObservations.put(host.getId(), events);
                host.addOnShutdownListener(info -> events.add(new PowerObservation(info.getTime(), false)));
                host.addOnStartupListener(info -> events.add(new PowerObservation(info.getTime(), true)));
            }
        }
        if (Boolean.getBoolean("coe619.noMigrations")) {
            dc.disableMigrations();
            System.out.printf(Locale.ROOT, "NO_MIGRATION_REFERENCE scenario=%s policyLabel=%s%n", config.scenario(), config.policy());
        }
        dc.setSchedulingInterval(SCHEDULING_INTERVAL);
        dc.addOnVmMigrationFinishListener(info -> {
            if(Boolean.getBoolean("coe619.fluidCpu") && !info.isMigrationSuccessful())
                throw new IllegalStateException("Fluid migration failed; this run is invalid");
            final Vm vm = info.getVm();
            final Double start = migrationStart.remove(vm);
            final Host source = migrationSource.remove(vm);
            if(Boolean.getBoolean("coe619.fluidCpu") && info.isMigrationSuccessful() && source!=null) {
                boolean stale=source.getVmsMigratingOut().contains(vm);
                source.removeVmMigratingOut(vm);
                System.out.printf(Locale.ROOT,"MIGRATION_ROSTER_REPAIR time=%s source=%d vm=%d removed=%s%n",info.getTime(),source.getId(),vm.getId(),stale);
            }
            if (info.isMigrationSuccessful() && allocationPolicy instanceof PredictiveLinearRegressionPolicy lr) {
                if (source != null) lr.resetAfterMigration(source, info.getTime());
                lr.resetAfterMigration(vm.getHost(), info.getTime());
            }
            if (info.isMigrationSuccessful() && start != null) {
                migrations++;
                migrationTime.merge(vm, info.getTime() - start, Double::sum);
                if (Boolean.getBoolean("coe619.predictorDiagnostics")) {
                    System.out.printf(Locale.ROOT,
                        "MIGRATION_AUDIT scenario=%s policy=%s vm=%d start=%.3f finish=%.3f source=%d destination=%d%n",
                        config.scenario(), config.policy(), vm.getId(), start, info.getTime(),
                        source == null ? -1 : source.getId(), vm.getHost().getId());
                }
            }
            trace("t=%.0f migrated VM %d -> host %d", info.getTime(), vm.getId(), info.getVm().getHost().getId());
        });
        if (TRACE) {
            for (final Host h : hosts) {
                h.addOnShutdownListener(e -> trace("t=%.0f host %d shut down", e.getTime(), e.getHost().getId()));
                h.addOnStartupListener(e -> trace("t=%.0f host %d started", e.getTime(), e.getHost().getId()));
            }
        }
        return dc;
    }

    static VmAllocationPolicyMigration createPolicy(final Policy policy) {
        if(policy==Policy.LR && System.getProperty("coe619.riskMode")!=null) {
            try {
                return (VmAllocationPolicyMigration)Class.forName("kfupm.coe619.ResearchRiskPolicy").getConstructor().newInstance();
            } catch(ReflectiveOperationException ex) {throw new IllegalStateException("Prepare the isolated research risk policy first",ex);}
        }
        return switch (policy) {
            case THR -> new VmAllocationPolicyMigrationStaticThreshold(
                new VmSelectionPolicyMinimumMigrationTime(), UPPER_THRESHOLD);
            case LR -> new PredictiveLinearRegressionPolicy(
                new VmSelectionPolicyMinimumMigrationTime(), UPPER_THRESHOLD, LR_WINDOW, SCHEDULING_INTERVAL);
            case IQR -> new VmAllocationPolicyMigrationDynamicUpperThresholdFirstFit(
                new VmSelectionPolicyMinimumMigrationTime(), IQR_SAFETY,
                new VmAllocationPolicyMigrationStaticThreshold(
                    new VmSelectionPolicyMinimumMigrationTime(), UPPER_THRESHOLD)) {
                @Override
                public double computeHostUtilizationMeasure(final Host host) {
                    final DescriptiveStatistics stats = new DescriptiveStatistics();
                    for (final HostStateHistoryEntry e : host.getStateHistory()) {
                        if (e.active()) {
                            stats.addValue(HostCpuUtilization.fractionOfCapacity(host, e));
                        }
                    }
                    if (stats.getN() < 2) {
                        throw new IllegalStateException("Insufficient active-host samples for IQR");
                    }
                    return stats.getPercentile(75) - stats.getPercentile(25);
                }

                @Override
                public double getOverUtilizationThreshold(final Host host) {
                    final double t = super.getOverUtilizationThreshold(host);
                    trace("t=%.0f host %d IQR threshold=%.3f", host.getSimulation().clock(), host.getId(), t);
                    return t;
                }
            };
        };
    }

    private void createVms() {
        if (Boolean.getBoolean("coe619.collectVmDemand")) researchVmDemand.clear();
        for (int i = 0; i < config.vms(); i++) {
            final Vm vm = new VmSimple(VM_MIPS, VM_PES);
            vm.setRam(VM_RAM).setBw(VM_BW).setSize(VM_STORAGE);
            vm.addOnMigrationStartListener(info -> {
                migrationStart.put(vm, info.getTime());
                migrationSource.put(vm, vm.getHost());
            });
            vms.add(vm);
        }
    }

    private List<Cloudlet> createCloudlets() {
        final List<Cloudlet> list = new ArrayList<>();
        for (int i = 0; i < config.traces().size(); i++) {
            final Path trace = config.traces().get(i);
            final long length = Boolean.getBoolean("coe619.mixedJobs") && i % 4 != 3
                ? 5_000_000 : config.cloudletLength();
            final Cloudlet c = new CloudletSimple(length, VM_PES);
            c.setUtilizationModelCpu(new UtilizationModelPlanetLab(trace.toString(), SCHEDULING_INTERVAL));
            if(Boolean.getBoolean("coe619.fluidCpu")) {
                final double[] held;
                try {held=java.util.Arrays.stream(Files.readString(trace).trim().split("\\s+")).mapToDouble(Double::parseDouble).map(v->v*VM_MIPS/100).toArray();}
                catch(IOException ex){throw new IllegalStateException("Cannot read held workload",ex);}
                if(held.length!=288 || java.util.Arrays.stream(held).anyMatch(v->v<0 || v>VM_MIPS))throw new IllegalStateException("Invalid held CPU trace");
                try {c.setUtilizationModelCpu((org.cloudsimplus.utilizationmodels.UtilizationModel)Class.forName("kfupm.coe619.FluidCpuModel").getConstructor(double[].class).newInstance((Object)held));}
                catch(ReflectiveOperationException ex){throw new IllegalStateException("Prepare the time-consistent research CPU model",ex);}
            }
            list.add(c);
        }
        return list;
    }

    /** Lists trace files in a directory in a stable (name-sorted) order. */
    public static List<Path> listTraces(final Path dir) {
        try (Stream<Path> s = Files.list(dir)) {
            return s.filter(Files::isRegularFile).sorted().toList();
        } catch (IOException e) {
            throw new IllegalStateException("Cannot list traces in " + dir, e);
        }
    }

}
