package kfupm.coe619;
import java.util.List;
import org.cloudsimplus.core.CloudSimPlus;
import org.cloudsimplus.core.events.SimEvent;
import org.cloudsimplus.hosts.Host;
import org.cloudsimplus.datacenters.DatacenterSimple;

/** Refresh fluid allocations after arrivals, before another event advances time. */
public final class FluidDatacenter extends DatacenterSimple {
    private boolean startupCheckScheduled;
    public FluidDatacenter(CloudSimPlus sim,List<Host> hosts){super(sim,hosts);}
    @Override public void processEvent(SimEvent event) {
        super.processEvent(event);
        if(event.getTag()==org.cloudsimplus.core.CloudSimTag.CLOUDLET_SUBMIT || event.getTag()==org.cloudsimplus.core.CloudSimTag.CLOUDLET_SUBMIT_ACK) {
            updateHostsProcessing();
            if(!startupCheckScheduled) {
                startupCheckScheduled=true;
                schedule(getSimulation().getMinTimeBetweenEvents(),org.cloudsimplus.core.CloudSimTag.VM_UPDATE_CLOUDLET_PROCESSING);
            }
        }
    }
}
