package kfupm.coe619;
import java.util.*;
import org.cloudsimplus.core.CloudSimPlus;
import org.cloudsimplus.brokers.DatacenterBrokerSimple;
import org.cloudsimplus.cloudlets.CloudletSimple;
import org.cloudsimplus.resources.PeSimple;
import org.cloudsimplus.vms.VmSimple;
import org.cloudsimplus.utilizationmodels.*;

/** A CPU rise at300s must not create extra work in the preceding interval. */
public final class TemporalCpuCheck {
    public static void main(String[] args)throws Exception {
        var sim=new CloudSimPlus();var broker=new DatacenterBrokerSimple(sim);
        var host=new FluidHost(8192,20000,1000000,List.of(new PeSimple(2000)));
        host.setVmScheduler(new FluidVmScheduler());
        var dc=new FluidDatacenter(sim,List.of(host));dc.setSchedulingInterval(300);
        var vm=new VmSimple(0,2000,1).setRam(2048).setBw(1000).setSize(10000);
        UtilizationModel cpu=new UtilizationModelAbstract(UtilizationModel.Unit.ABSOLUTE){
            @Override protected double getUtilizationInternal(double time){return time<300?500:1500;}
        };
        if(args.length>0 && args[0].equals("fixed")) {
            double[] values=new double[288];Arrays.fill(values,.75);values[0]=.25;
            cpu=(UtilizationModel)Class.forName("kfupm.coe619.FluidCpuModel").getConstructor(double[].class,double.class,double.class).newInstance(values,2000.,0.);
        }
        var job=new CloudletSimple(1000000000,1).setUtilizationModelCpu(cpu);
        broker.submitVmList(List.of(vm));broker.submitCloudletList(List.of(job));
        sim.startSync();while(sim.clock()<300)sim.runFor(300-sim.clock());host.updateProcessing(sim.clock());
        double expected=500*(300-job.getExecStartTime());double actual=job.getFinishedLengthSoFar();
        System.out.printf(Locale.ROOT,"TEMPORAL_CHECK time=%.6f start=%.6f expectedMI=%.3f actualMI=%.3f%n",sim.clock(),job.getExecStartTime(),expected,actual);
        sim.abort();
        if(args.length>0 && args[0].equals("fixed")) {
            if(Math.abs(actual-expected)>5)throw new AssertionError("Elapsed work used the new CPU reading instead of past demand");
            System.out.println("PASS:CPU rise does not rewrite preceding work.");
        } else {
            if(actual<2*expected)throw new AssertionError("Expected old-model temporal overdelivery was not reproduced");
            System.out.println("CONFIRMED:old fluid model applies the new demand retrospectively.");
        }
    }
}
