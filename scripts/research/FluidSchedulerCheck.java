package kfupm.coe619;

import java.util.*;
import org.cloudsimplus.core.CloudSimPlus;
import org.cloudsimplus.datacenters.DatacenterSimple;
import org.cloudsimplus.brokers.DatacenterBrokerSimple;
import org.cloudsimplus.hosts.HostSimple;
import org.cloudsimplus.resources.PeSimple;
import org.cloudsimplus.vms.*;
import org.cloudsimplus.cloudlets.CloudletSimple;
import org.cloudsimplus.utilizationmodels.*;

/** Admission and fair-sharing fixtures use real framework cloudlet execution. */
public final class FluidSchedulerCheck {
    static final class DemandModel extends UtilizationModelAbstract {
        double current=100;
        DemandModel(){super(UtilizationModel.Unit.ABSOLUTE);}
        @Override protected double getUtilizationInternal(double time){return current;}
    }
    static void near(double actual,double expected) {
        if(Math.abs(actual-expected)>1e-7)throw new AssertionError(actual+" != "+expected);
    }
    public static void main(String[] args) {
        var sim=new CloudSimPlus();var broker=new DatacenterBrokerSimple(sim);
        var pes=new ArrayList<org.cloudsimplus.resources.Pe>();for(int i=0;i<8;i++)pes.add(new PeSimple(1000));
        var host=new FluidHost(32768,20000,1000000,pes);
        host.setRamProvisioner(new HostLocalResourceProvisioner(host.getRamProvisioner().getPmResource()));
        host.setBwProvisioner(new HostLocalResourceProvisioner(host.getBwProvisioner().getPmResource()));
        var scheduler=new FluidVmScheduler();host.setVmScheduler(scheduler);
        new DatacenterSimple(sim,List.of(host));
        List<Vm> vms=new ArrayList<>();List<DemandModel> models=new ArrayList<>();
        for(int i=0;i<8;i++) {
            Vm vm=new VmSimple(i,1000,2).setRam(2048).setBw(1000).setSize(10000);vm.setBroker(broker);
            if(!host.createVm(vm).fully())throw new AssertionError("Admission failed for VM"+i);
            vms.add(vm);
            var model=new DemandModel();
            models.add(model);
            var job=new CloudletSimple(1000000,2);job.setVm(vm);job.setBroker(broker);job.setUtilizationModelCpu(model);
            vm.getCloudletScheduler().updateProcessing(0,scheduler.getAllocatedMips(vm));
            vm.getCloudletScheduler().cloudletSubmit(job);
        }
        Vm ninth=new VmSimple(9,1000,2).setRam(2048).setBw(1000).setSize(10000);
        if(host.createVm(ninth).fully())throw new AssertionError("Exceeded2:1nominal CPU bound");
        for(Vm vm:vms)vm.updateProcessing(0,scheduler.getAllocatedMips(vm));
        near(vms.stream().mapToDouble(Vm::getTotalCpuMipsUtilization).sum(),1600);
        System.out.println("PASS:8VMs/16vCPUs fit8physical cores at2:1; ninth rejected. Low demand executes1600MIPS.");
        for(var model:models)model.current=1000;
        for(Vm vm:vms) {
            near(scheduler.getAllocatedMips(vm).totalMips(),1000);
            vm.updateProcessing(0,scheduler.getAllocatedMips(vm));
            near(vm.getTotalCpuMipsUtilization(),1000);
        }
        near(vms.stream().mapToDouble(Vm::getTotalCpuMipsUtilization).sum(),8000);
        System.out.println("PASS:16000MIPS desired work is shared fairly as1000MIPS/VM; physical total stays8000.");
        for(var model:models)model.current=250;
        for(Vm vm:vms)vm.updateProcessing(0,scheduler.getAllocatedMips(vm));
        near(vms.stream().mapToDouble(Vm::getTotalCpuMipsUtilization).sum(),4000);
        System.out.println("PASS:after demand falls, all4000MIPS of desired work is served without artificial double scaling.");
        var targetPes=new ArrayList<org.cloudsimplus.resources.Pe>();for(int i=0;i<8;i++)targetPes.add(new PeSimple(1000));
        var target=new FluidHost(32768,20000,1000000,targetPes);
        target.setVmScheduler(new FluidVmScheduler());
        target.setRamProvisioner(new HostLocalResourceProvisioner(target.getRamProvisioner().getPmResource()));
        target.setBwProvisioner(new HostLocalResourceProvisioner(target.getBwProvisioner().getPmResource()));
        new DatacenterSimple(sim,List.of(target));
        Vm moving=vms.get(0);host.addVmMigratingOut(moving);
        if(!target.addMigratingInVm(moving))throw new AssertionError("Incoming migration admission failed");
        host.updateProcessing(0);target.updateProcessing(0);
        near(moving.getTotalCpuMipsUtilization(),450);
        near(target.getCpuMipsUtilization(),0);
        near(target.getVmScheduler().getAllocatedMips(moving).totalMips(),0);
        if(moving.getHost()!=host)throw new AssertionError("CPU owner changed before transfer completion");
        System.out.println("PASS:RAM-transfer destination executes0CPU; source retains ownership with10%work penalty.");
        var repairPolicy=new org.cloudsimplus.allocationpolicies.migration.VmAllocationPolicyMigrationStaticThreshold(
            new org.cloudsimplus.selectionpolicies.VmSelectionPolicyMinimumMigrationTime(),.8);
        repairPolicy.setDatacenter(new DatacenterSimple(sim,List.of(host,target)));
        moving.setInMigration(false); // Reproduce restoreAllocation's flag clearing.
        scheduler.allocatePesForVm(moving);
        if(!host.getVmsMigratingOut().contains(moving) || !moving.isInMigration())
            throw new AssertionError("Speculative reallocation cleared a live transfer roster");
        System.out.println("PASS:speculative resource reallocation preserves a paired live transfer.");
        FluidVmScheduler.restoreTransferFlags(repairPolicy);
        if(!moving.isInMigration())throw new AssertionError("Live transfer flag was not restored");
        System.out.println("PASS:paired source/destination rosters restore an in-flight migration flag.");
        long reservedDisk=target.getStorage().getAllocatedResource();
        for(int i=0;i<150;i++) {
            target.removeMigratingInVm(moving);
            if(!target.addMigratingInVm(moving))throw new AssertionError("Repeated incoming admission failed");
            near(target.getStorage().getAllocatedResource(),reservedDisk);
        }
        System.out.println("PASS:150 incoming reservation cycles do not leak disk capacity.");
        var emptyPes=new ArrayList<org.cloudsimplus.resources.Pe>();for(int i=0;i<8;i++)emptyPes.add(new PeSimple(1000));
        var waiting=new FluidHost(32768,20000,1000000,emptyPes);
        waiting.setVmScheduler(new FluidVmScheduler());waiting.setIdleShutdownDeadline(0);
        repairPolicy.setDatacenter(new DatacenterSimple(sim,List.of(waiting)));
        waiting.setActive(true);
        FluidVmScheduler.refreshAfterPlanning(Map.of(moving,waiting),repairPolicy);
        if(!waiting.isActive())throw new AssertionError("Pending destination was powered off before migration registration");
        near(waiting.getIdleShutdownDeadline(),0);
        FluidVmScheduler.refreshAfterPlanning(Map.of(),repairPolicy);
        if(waiting.isActive())throw new AssertionError("Truly empty host did not shut down");
        System.out.println("PASS:pending destination remains on; a truly empty host still shuts down; deadline restored.");
    }
}
