package kfupm.coe619;
import java.util.List;
import java.util.ArrayDeque;
import org.cloudsimplus.core.CloudSimPlus;
import org.cloudsimplus.core.events.SimEvent;
import org.cloudsimplus.hosts.Host;
import org.cloudsimplus.datacenters.DatacenterSimple;
import org.cloudsimplus.vms.Vm;
import java.util.Map;

/** Refresh fluid allocations after arrivals, before another event advances time. */
public final class FluidDatacenter extends DatacenterSimple {
    private record ReplayMove(long vm, long source, long target) {}
    private final ArrayDeque<ReplayMove> replay = new ArrayDeque<>();
    private ReplayMove inFlight;
    private boolean replayStarted;
    private boolean startupCheckScheduled;
    private double pendingOverloadReview=Double.POSITIVE_INFINITY;
    private double nextTraceBoundary=Double.POSITIVE_INFINITY;
    public FluidDatacenter(CloudSimPlus sim,List<Host> hosts){super(sim,hosts);}
    @Override protected boolean finishVmMigration(SimEvent event,boolean ack) {
        @SuppressWarnings("unchecked") var move=(Map.Entry<Vm,Host>)event.getData();
        Vm vm=move.getKey();Host source=vm.getHost(),target=move.getValue();
        boolean handled=super.finishVmMigration(event,ack);
        if(!vm.isCreated() || vm.getHost()!=target)throw new IllegalStateException("Temporal migration failed");
        source.removeVmMigratingOut(vm);
        source.updateProcessing(getSimulation().clock());
        // Seed the destination interval immediately after ownership changes;
        // waiting for the next periodic tick discards the intervening work.
        target.updateProcessing(getSimulation().clock());
        if (inFlight != null && vm.getId() == inFlight.vm() && target.getId() == inFlight.target()) {
            inFlight = null;
            startReplayMove();
        }
        if(Boolean.getBoolean("coe619.postTransferReview") && isMigrationsEnabled()) {
            double highest=getHostList().stream().filter(Host::isActive).mapToDouble(ConsolidationExperiment::rawExecutingCpuFraction).max().orElse(0);
            if(highest>1+1e-9 && !Double.isFinite(pendingOverloadReview)) {
                double delay=getSimulation().getMinTimeBetweenEvents()+1e-6;
                pendingOverloadReview=getSimulation().clock()+delay;
                schedule(delay,org.cloudsimplus.core.CloudSimTag.VM_UPDATE_CLOUDLET_PROCESSING);
                System.out.printf(java.util.Locale.ROOT,"POST_TRANSFER_REVIEW time=%s due=%s raw_fraction=%s%n",getSimulation().clock(),pendingOverloadReview,highest);
            }
        }
        return handled;
    }
    @Override public void processEvent(SimEvent event) {
        if(event.getTag()==org.cloudsimplus.core.CloudSimTag.VM_UPDATE_CLOUDLET_PROCESSING && getSimulation().clock()>=pendingOverloadReview-1e-7)
            pendingOverloadReview=Double.POSITIVE_INFINITY;
        if(event.getTag()==org.cloudsimplus.core.CloudSimTag.VM_UPDATE_CLOUDLET_PROCESSING
                && getSimulation().clock()>=nextTraceBoundary-1e-7) {
            // Native cloudlet work uses endpoint utilization. Integrate the old
            // held interval first, then refresh every VM to the new reading.
            updateHostsProcessing();
            nextTraceBoundary+=300;
            if(nextTraceBoundary<=86400)schedule(nextTraceBoundary-getSimulation().clock(),org.cloudsimplus.core.CloudSimTag.VM_UPDATE_CLOUDLET_PROCESSING);
        }
        super.processEvent(event);
        if (!replayStarted && getVmAllocationPolicy() instanceof PredictiveLinearRegressionPolicy
                && event.getTag() == org.cloudsimplus.core.CloudSimTag.VM_UPDATE_CLOUDLET_PROCESSING) {
            String specification = System.getProperty("coe619.transferReplay", "");
            if (!specification.isEmpty()) {
                String[] parts = specification.split(",");
                if (getSimulation().clock() >= Double.parseDouble(parts[0])) {
                    replayStarted = true;
                    for (int i = 1; i < parts.length; i++) {
                        String[] ids = parts[i].split("/");
                        replay.add(new ReplayMove(Long.parseLong(ids[0]), Long.parseLong(ids[1]), Long.parseLong(ids[2])));
                    }
                    startReplayMove();
                }
            }
        }
        if(event.getTag()==org.cloudsimplus.core.CloudSimTag.CLOUDLET_SUBMIT || event.getTag()==org.cloudsimplus.core.CloudSimTag.CLOUDLET_SUBMIT_ACK) {
            updateHostsProcessing();
            if(!startupCheckScheduled) {
                startupCheckScheduled=true;
                schedule(getSimulation().getMinTimeBetweenEvents(),org.cloudsimplus.core.CloudSimTag.VM_UPDATE_CLOUDLET_PROCESSING);
                nextTraceBoundary=300*(Math.floor(getSimulation().clock()/300)+1);
                schedule(nextTraceBoundary-getSimulation().clock(),org.cloudsimplus.core.CloudSimTag.VM_UPDATE_CLOUDLET_PROCESSING);
            }
        }
    }

    private void startReplayMove() {
        ReplayMove move = replay.poll();
        if (move == null) {
            System.out.println("TRANSFER_REPLAY completed time=" + getSimulation().clock());
            return;
        }
        Host source = getHostList().stream().filter(h -> h.getId() == move.source()).findFirst().orElseThrow();
        Host target = getHostList().stream().filter(h -> h.getId() == move.target()).findFirst().orElseThrow();
        Vm vm = source.getVmList().stream().filter(v -> v.getId() == move.vm()).findFirst().orElseThrow();
        double now = getSimulation().clock();
        double projected = ConsolidationExperiment.rawExecutingCpuFraction(target)
                + ConsolidationExperiment.rawVmDemand(vm, now) / target.getTotalMipsCapacity();
        if (!source.isActive() || !target.isActive() || vm.isInMigration() || !target.isSuitableForVm(vm)
                || !source.getVmsMigratingIn().isEmpty() || !target.getVmsMigratingIn().isEmpty()
                || !source.getVmsMigratingOut().isEmpty() || !target.getVmsMigratingOut().isEmpty()
                || projected > 0.95 + 1e-9) {
            throw new IllegalStateException("Transfer replay rejected: " + move + " projected=" + projected);
        }
        inFlight = move;
        requestVmMigration(vm, target);
        if (!target.getVmsMigratingIn().contains(vm)) throw new IllegalStateException("Transfer replay not admitted: " + move);
        System.out.printf("TRANSFER_REPLAY started time=%s vm=%d source=%d target=%d%n",
                now, move.vm(), move.source(), move.target());
    }
}
