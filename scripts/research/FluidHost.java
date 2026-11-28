package kfupm.coe619;
import java.util.List;
import org.cloudsimplus.resources.Pe;
import org.cloudsimplus.vms.Vm;

/** CPU ownership stays at the source until RAM transfer finishes. */
public final class FluidHost extends ConsolidationExperiment.MigrationAwareHost {
    public FluidHost(long ram,long bw,long storage,List<Pe> pes){super(ram,bw,storage,pes);}
    @Override public void removeMigratingInVm(Vm vm) {
        // Incoming admission reserved disk space; finishVmMigration will allocate
        // the real resident next. Release the reservation before that allocation.
        if(getVmsMigratingIn().contains(vm) && !((org.cloudsimplus.resources.HarddriveStorage)getStorage()).getStorage().deallocateResource(vm.getStorage()))
            throw new IllegalStateException("Missing incoming disk reservation");
        super.removeMigratingInVm(vm);
    }
    @Override protected double updateVmProcessing(Vm vm,double time,double next) {
        if(vm.getHost()!=this || getVmsMigratingIn().contains(vm))return next;
        return super.updateVmProcessing(vm,time,next);
    }
    @Override public double getCpuMipsUtilization() {
        return getVmList().stream().filter(vm->vm.getHost()==this && vm.isCreated() && !getVmsMigratingIn().contains(vm))
            .mapToDouble(Vm::getTotalCpuMipsUtilization).sum();
    }
    @Override public double updateProcessing(double time) {
        double next=super.updateProcessing(time);
        if(getCpuMipsUtilization()>getTotalMipsCapacity()+1e-6)
            throw new IllegalStateException("Fluid CPU work exceeded physical capacity");
        return next;
    }
}
