package kfupm.coe619;

import java.util.*;
import org.cloudsimplus.cloudlets.Cloudlet;
import org.cloudsimplus.schedulers.MipsShare;
import org.cloudsimplus.schedulers.vm.VmSchedulerTimeShared;
import org.cloudsimplus.utilizationmodels.UtilizationModel;
import org.cloudsimplus.vms.*;

/** Research fluid CPU pool: up to2:1 nominal CPU, hard physical processing budget. */
public final class FluidVmScheduler extends VmSchedulerTimeShared {
    public static void restoreTransferFlags(org.cloudsimplus.allocationpolicies.migration.VmAllocationPolicyMigrationAbstract policy) {
        for(var host:policy.getDatacenter().getHostList())for(Vm vm:host.getVmsMigratingOut()) {
            long destinations=policy.getDatacenter().getHostList().stream().filter(h->h.getVmsMigratingIn().contains(vm)).count();
            if(vm.getHost()!=host || destinations!=1)
                throw new IllegalStateException("Unpaired migration roster for VM"+vm.getId());
            // Framework restoreAllocation recreates every resident through a
            // non-migration path and clears this flag even while RAM is in flight.
            vm.setInMigration(true);
        }
    }
    public static void refreshAfterPlanning(Map<Vm,org.cloudsimplus.hosts.Host> moves,
            org.cloudsimplus.allocationpolicies.migration.VmAllocationPolicyMigrationAbstract policy) {
        double now=policy.getDatacenter().getSimulation().clock();
        for(var host:policy.getDatacenter().getHostList()) {
            // findHostForVm has already started an empty destination. The actual
            // incoming migration is registered only after this map is returned.
            double deadline=host.getIdleShutdownDeadline();
            if(moves.containsValue(host))host.setIdleShutdownDeadline(-1);
            try { host.updateProcessing(now); }
            finally { host.setIdleShutdownDeadline(deadline); }
        }
    }
    public static double rawDemand(Vm vm,double time) {
        double sum=0;
        for(var execution:vm.getCloudletScheduler().getCloudletExecList()) {
            Cloudlet job=execution.getCloudlet();
            var model=job.getUtilizationModelCpu();
            double perPe=model instanceof FluidCpuModel held?held.desiredAt(time):model.getUtilization(time);
            if(model.getUnit()!=UtilizationModel.Unit.ABSOLUTE)perPe*=vm.getMips();
            sum+=perPe*job.getPesNumber();
        }
        return sum;
    }
    private Set<Vm> residents() {
        Set<Vm> set=Collections.newSetFromMap(new IdentityHashMap<>());
        set.addAll(getHost().getVmList());set.addAll(getHost().getVmsMigratingIn());return set;
    }
    @Override protected boolean isSuitableForVmInternal(Vm vm,MipsShare ignored) {
        double nominal=0;
        for(Vm other:residents().stream().sorted(Comparator.comparingLong(Vm::getId)).toList())if(other!=vm)nominal+=other.getTotalMipsCapacity();
        return vm.getPesNumber()<=getHost().getWorkingPesNumber() && vm.getMips()<=getPeCapacity()
            && nominal+vm.getTotalMipsCapacity()<=2*getHost().getTotalMipsCapacity()+1e-9;
    }
    @Override public boolean allocatePesForVmInternal(Vm vm,MipsShare share) {
        if(!isSuitableForVmInternal(vm,share))return false;
        ((VmSimple)vm).setAllocatedMips(new MipsShare(share));return true;
    }
    @Override public MipsShare getAllocatedMips(Vm vm) {
        if(getHost().getVmsMigratingIn().contains(vm) || vm.isCreated() && vm.getHost()!=getHost())
            return new MipsShare(vm.getPesNumber(),0);
        double now=getHost().getSimulation().clock(),activeDemand=0,bootNominal=0;
        for(Vm other:residents().stream().sorted(Comparator.comparingLong(Vm::getId)).toList()) {
            if(getHost().getVmsMigratingIn().contains(other) || other.isCreated() && other.getHost()!=getHost())continue;
            if(other.getCloudletScheduler().getCloudletExecList().isEmpty())bootNominal+=other.getTotalMipsCapacity();
            else activeDemand+=rawDemand(other,now);
        }
        double capacity=getHost().getTotalMipsCapacity();
        double allocation;
        if(vm.getCloudletScheduler().getCloudletExecList().isEmpty())
            allocation=bootNominal>0?Math.min(vm.getTotalMipsCapacity(),Math.max(0,capacity-activeDemand)*vm.getTotalMipsCapacity()/bootNominal):0;
        else allocation=rawDemand(vm,now)*Math.min(1,capacity/Math.max(1e-12,activeDemand));
        if(getHost().getVmsMigratingOut().contains(vm))allocation*=1-getVmMigrationCpuOverhead();
        return new MipsShare(vm.getPesNumber(),Math.min(vm.getMips(),allocation/vm.getPesNumber()));
    }
    @Override public double getTotalAvailableMips() {
        double allocated=residents().stream().mapToDouble(this::getTotalAllocatedMipsForVm).sum();
        return Math.max(0,getHost().getTotalMipsCapacity()-allocated);
    }
}
