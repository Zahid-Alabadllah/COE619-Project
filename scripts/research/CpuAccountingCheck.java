package kfupm.coe619;

import org.cloudsimplus.core.CloudSimPlus;
import org.cloudsimplus.brokers.DatacenterBrokerSimple;
import org.cloudsimplus.vms.VmSimple;
import org.cloudsimplus.cloudlets.CloudletSimple;
import org.cloudsimplus.schedulers.MipsShare;
import org.cloudsimplus.utilizationmodels.UtilizationModelDynamic;

/** Framework API regression: raw demand must not shrink with the granted CPU share. */
public final class CpuAccountingCheck {
    public static void main(String[] args) {
        var sim=new CloudSimPlus();
        var broker=new DatacenterBrokerSimple(sim);
        var vm=new VmSimple(1000,2);vm.setBroker(broker);
        var job=new CloudletSimple(1000000,2);
        job.setVm(vm);job.setBroker(broker);
        job.setUtilizationModelCpu(new UtilizationModelDynamic(.5));
        var scheduler=vm.getCloudletScheduler();
        scheduler.updateProcessing(0,new MipsShare(2,900));
        scheduler.cloudletSubmit(job);
        double raw=job.getUtilizationModelCpu().getUtilization(0)*vm.getTotalMipsCapacity();
        double requested=vm.getCpuPercentRequested()*vm.getTotalMipsCapacity();
        double delivered=vm.getTotalCpuMipsUtilization(0);
        if(Math.abs(raw-1000)>1e-9 || Math.abs(requested-900)>1e-9 || Math.abs(delivered-900)>1e-9)
            throw new AssertionError("Unexpected framework CPU semantics: "+raw+","+requested+","+delivered);
        double legacyShortfall=Math.max(0,requested-1800);
        double correctedShortfall=Math.max(0,raw-delivered);
        if(legacyShortfall!=0 || correctedShortfall!=100)throw new AssertionError("Shortfall fixture failed");
        System.out.println("PASS: 50% CPU job on a 2000MIPS VM requests1000MIPS of nominal work.");
        System.out.println("PASS: granting1800MIPS reduces both requested-API and delivered work to900MIPS.");
        System.out.println("PASS: legacy comparison reports0 shortfall; raw demand minus delivered work reports100MIPS.");
    }
}
