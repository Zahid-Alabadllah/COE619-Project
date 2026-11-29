package kfupm.coe619;
import java.util.List;
import org.cloudsimplus.core.CloudSimPlus;
import org.cloudsimplus.core.events.SimEvent;
import org.cloudsimplus.hosts.Host;
import org.cloudsimplus.datacenters.DatacenterSimple;
import org.cloudsimplus.vms.Vm;
import java.util.Map;

/** Refresh fluid allocations after arrivals, before another event advances time. */
public final class FluidDatacenter extends DatacenterSimple {
    private boolean startupCheckScheduled;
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
        return handled;
    }
    @Override public void processEvent(SimEvent event) {
        if(event.getTag()==org.cloudsimplus.core.CloudSimTag.VM_UPDATE_CLOUDLET_PROCESSING
                && getSimulation().clock()>=nextTraceBoundary-1e-7) {
            // Native cloudlet work uses endpoint utilization. Integrate the old
            // held interval first, then refresh every VM to the new reading.
            updateHostsProcessing();
            nextTraceBoundary+=300;
            if(nextTraceBoundary<=86400)schedule(nextTraceBoundary-getSimulation().clock(),org.cloudsimplus.core.CloudSimTag.VM_UPDATE_CLOUDLET_PROCESSING);
        }
        super.processEvent(event);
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
}
