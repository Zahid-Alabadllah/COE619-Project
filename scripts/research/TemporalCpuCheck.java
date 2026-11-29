package kfupm.coe619;
import java.util.*;
import org.cloudsimplus.core.CloudSimPlus;
import org.cloudsimplus.brokers.DatacenterBrokerSimple;
import org.cloudsimplus.cloudlets.CloudletSimple;
import org.cloudsimplus.resources.PeSimple;
import org.cloudsimplus.vms.VmSimple;
import org.cloudsimplus.utilizationmodels.*;

/** Known interval integrals: rising/falling load, contention, zero wakeup and migration. */
public final class TemporalCpuCheck {
    public static void main(String[] args)throws Exception {
        boolean fixed=args.length>0 && args[0].equals("fixed");
        String pattern=args.length>1?args[1]:"rise";
        int count=pattern.equals("contention")?2:1;
        double initial=pattern.equals("fall")?1500:pattern.equals("zero")?0:500;
        double later=pattern.equals("fall")||pattern.equals("copy")||pattern.equals("migration")?500:1500;
        double end=pattern.equals("contention")||pattern.equals("zero")?600:300;
        var sim=new CloudSimPlus();var broker=new DatacenterBrokerSimple(sim);
        var host=new FluidHost(8192,20000,1000000,List.of(new PeSimple(2000)));
        host.setVmScheduler(new FluidVmScheduler());
        var target=new FluidHost(8192,20000,1000000,List.of(new PeSimple(2000)));
        target.setVmScheduler(new FluidVmScheduler());
        for(var h:List.of(host,target)) {
            h.setRamProvisioner(new HostLocalResourceProvisioner(h.getRamProvisioner().getPmResource()));
            h.setBwProvisioner(new HostLocalResourceProvisioner(h.getBwProvisioner().getPmResource()));
        }
        var dc=new FluidDatacenter(sim,pattern.equals("migration")?List.of(host,target):List.of(host));dc.setSchedulingInterval(300);
        var vms=new ArrayList<org.cloudsimplus.vms.Vm>();
        var jobs=new ArrayList<org.cloudsimplus.cloudlets.Cloudlet>();
        for(int i=0;i<count;i++) {
            var vm=new VmSimple(i,2000,1).setRam(2048).setBw(1000).setSize(10000);vms.add(vm);
            UtilizationModel cpu=new UtilizationModelAbstract(UtilizationModel.Unit.ABSOLUTE){
                @Override protected double getUtilizationInternal(double time){return time<300?initial:later;}
            };
            if(fixed) {
                double[] values=new double[288];Arrays.fill(values,later/2000);values[0]=initial/2000;
                cpu=(UtilizationModel)Class.forName("kfupm.coe619.FluidCpuModel").getConstructor(double[].class,double.class,double.class).newInstance(values,2000.,0.);
            }
            jobs.add(new CloudletSimple(1000000000,1).setUtilizationModelCpu(cpu));
        }
        broker.submitVmList(vms);broker.submitCloudletList(jobs);sim.startSync();
        if(pattern.equals("copy")) {
            advance(sim,host,100);host.addVmMigratingOut(vms.get(0));
            advance(sim,host,200);host.removeVmMigratingOut(vms.get(0));
        }
        if(pattern.equals("migration")) {
            advance(sim,host,100);
            if(vms.get(0).getHost()!=host)throw new AssertionError("Unexpected fixture initial placement");
            dc.requestVmMigration(vms.get(0),target);
        }
        advance(sim,host,end);
        if(pattern.equals("migration"))target.updateProcessing(sim.clock());
        double start=jobs.get(0).getExecStartTime();
        double offered=count*(initial*(300-start)+later*(end-300));
        double expected=pattern.equals("contention")?count*(initial*(300-start)+1000*(end-300)):offered;
        if(pattern.equals("copy"))expected-=5000;
        if(pattern.equals("migration"))expected-=50*(2048./(20000*.5/8));
        double actual=jobs.stream().mapToDouble(c->c.getFinishedLengthSoFar()).sum();
        double offeredLedger=host.getOfferedMi()+(pattern.equals("migration")?target.getOfferedMi():0);
        double deliveredLedger=host.getDeliveredMi()+(pattern.equals("migration")?target.getDeliveredMi():0);
        if(pattern.equals("migration") && vms.get(0).getHost()!=target)throw new AssertionError("Migration did not complete");
        System.out.printf(Locale.ROOT,"TEMPORAL_CHECK pattern=%s time=%.6f start=%.6f expectedMI=%.3f actualMI=%.3f offeredLedger=%.3f deliveredLedger=%.3f%n",pattern,sim.clock(),start,expected,actual,offeredLedger,deliveredLedger);
        sim.abort();
        if(fixed) {
            if(Math.abs(actual-expected)>5*count || Math.abs(offeredLedger-offered)>.01 || Math.abs(deliveredLedger-expected)>.01)
                throw new AssertionError("Elapsed work did not match its known interval integral");
            System.out.println("PASS:time-consistent "+pattern+" work and continuous ledger.");
        } else {
            if(actual<2*expected)throw new AssertionError("Expected old-model temporal overdelivery was not reproduced");
            System.out.println("CONFIRMED:old fluid model applies the new demand retrospectively.");
        }
    }
    private static void advance(CloudSimPlus sim,FluidHost host,double until) {
        while(sim.clock()<until)sim.runFor(until-sim.clock());
        host.updateProcessing(sim.clock());
    }
}
