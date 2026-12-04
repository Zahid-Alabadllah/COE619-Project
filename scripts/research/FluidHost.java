package kfupm.coe619;
import java.util.*;
import org.cloudsimplus.resources.Pe;
import org.cloudsimplus.vms.Vm;
import org.cloudsimplus.schedulers.MipsShare;

/** CPU ownership stays at the source until RAM transfer finishes. */
public final class FluidHost extends ConsolidationExperiment.MigrationAwareHost {
    private record WorkSlice(double time,MipsShare allocation,double demand,Map<FluidCpuModel,Double> models,double hostDemand,boolean copying) { }
    private final Map<Vm,WorkSlice> work=new IdentityHashMap<>();
    private double offeredMi,deliveredMi;
    private long positiveSlices;
    public FluidHost(long ram,long bw,long storage,List<Pe> pes){super(ram,bw,storage,pes);}
    public double getOfferedMi(){return offeredMi;}
    public double getDeliveredMi(){return deliveredMi;}
    public long getPositiveSlices(){return positiveSlices;}
    @Override public boolean addVmMigratingOut(Vm vm) {
        boolean added=super.addVmMigratingOut(vm);
        if(added)updateProcessing(getSimulation().clock());
        return added;
    }
    @Override public boolean removeVmMigratingOut(Vm vm) {
        if(vm.getHost()==this && getDatacenter().getHostList().stream().anyMatch(h->h.getVmsMigratingIn().contains(vm))) {
            // Native speculative restoration clears the VM flag before asking
            // its scheduler to reallocate it. The RAM transfer is still live.
            vm.setInMigration(true);
            return false;
        }
        boolean removed=super.removeVmMigratingOut(vm);
        if(removed)updateProcessing(getSimulation().clock());
        return removed;
    }
    @Override public void removeMigratingInVm(Vm vm) {
        // Incoming admission reserved disk space; finishVmMigration will allocate
        // the real resident next. Release the reservation before that allocation.
        if(getVmsMigratingIn().contains(vm) && !((org.cloudsimplus.resources.HarddriveStorage)getStorage()).getStorage().deallocateResource(vm.getStorage()))
            throw new IllegalStateException("Missing incoming disk reservation");
        super.removeMigratingInVm(vm);
    }
    @Override protected double updateVmProcessing(Vm vm,double time,double next) {
        if(vm.getHost()!=this || getVmsMigratingIn().contains(vm))return next;
        var models=vm.getCloudletScheduler().getCloudletExecList().stream()
            .map(c->c.getCloudlet().getUtilizationModelCpu()).filter(FluidCpuModel.class::isInstance)
            .map(FluidCpuModel.class::cast).distinct().toList();
        // Non-temporal constant fixtures retain the native path. Study jobs all
        // use FluidCpuModel and remain alive for the exact observation window.
        if(models.isEmpty())return super.updateVmProcessing(vm,time,next);
        if(models.size()!=1 || vm.getCloudletScheduler().getCloudletExecList().size()!=1)
            throw new IllegalStateException("Temporal study expects one trace job per VM: vm="+vm.getId()+" models="+models.size()+" jobs="+vm.getCloudletScheduler().getCloudletExecList().size());
        WorkSlice previous=work.getOrDefault(vm,new WorkSlice(time,new MipsShare(vm.getPesNumber(),0),0,Map.of(),0,false));
        double dt=time-previous.time();
        if(dt < -1e-9)throw new IllegalStateException("CPU processing time went backwards");
        if(dt>0) {
            double mappedDemand=previous.models().values().stream().mapToDouble(Double::doubleValue).sum()*vm.getPesNumber();
            if(Math.abs(mappedDemand-previous.demand())>1e-6)
                throw new IllegalStateException("Cached desired CPU disagrees with model: vm="+vm.getId()+" raw="+previous.demand()+" model="+mappedDemand);
            for(var entry:previous.models().entrySet()) {
                double middle=entry.getKey().desiredAt(previous.time()+dt/2);
                if(Math.abs(middle-entry.getValue())>1e-7)
                    throw new IllegalStateException("Missed CPU boundary host="+getId()+" vm="+vm.getId()+" previous="+previous.time()+" now="+time+" cached="+entry.getValue()+" middle="+middle);
            }
            if(Boolean.getBoolean("coe619.feedbackHeadroom") && getDatacenter().getVmAllocationPolicy() instanceof ResearchRiskPolicy
                && dt>10 && !previous.copying() && previous.hostDemand()>getTotalMipsCapacity()+1e-6
                && previous.demand()>previous.allocation().totalMips()+1e-6)
                ResearchRiskPolicy.reportSustainedShortage(this,vm,previous.time(),time,previous.hostDemand());
            offeredMi+=previous.demand()*dt;
            deliveredMi+=Math.min(previous.demand(),previous.allocation().totalMips())*dt;
            positiveSlices++;
            if(System.getProperty("coe619.nominalCpuAuditDirectory")!=null)
                System.out.printf(Locale.ROOT,"FLUID_WORK_SLICE host=%d vm=%d job=%d from=%s to=%s demand=%s allocation=%s%n",getId(),vm.getId(),vm.getCloudletScheduler().getCloudletExecList().get(0).getCloudlet().getId(),previous.time(),time,previous.demand(),previous.allocation().totalMips());
        }
        for(var model:models)model.beginElapsed(previous.models().getOrDefault(model,0.));
        try {vm.updateProcessing(time,new MipsShare(previous.allocation()));}
        finally {for(var model:models)model.endElapsed();}
        MipsShare current=getVmScheduler().getAllocatedMips(vm);
        double delay=vm.updateProcessing(time,new MipsShare(current)); // No elapsed time; refresh current observation.
        Map<FluidCpuModel,Double> demands=new IdentityHashMap<>();
        for(var model:models)demands.put(model,model.desiredAt(time));
        work.put(vm,new WorkSlice(time,new MipsShare(current),FluidVmScheduler.rawDemand(vm,time),demands,
            getVmList().stream().filter(v->v.getHost()==this && !getVmsMigratingIn().contains(v)).mapToDouble(v->FluidVmScheduler.rawDemand(v,time)).sum(),getVmsMigratingOut().contains(vm)));
        return delay>0?Math.min(delay,next):next;
    }
    @Override public double getCpuMipsUtilization() {
        return getVmList().stream().filter(vm->vm.getHost()==this && vm.isCreated() && !getVmsMigratingIn().contains(vm))
            .mapToDouble(Vm::getTotalCpuMipsUtilization).sum();
    }
    @Override public double updateProcessing(double time) {
        work.keySet().removeIf(vm->{
            boolean stale=vm.getHost()!=this || !getVmList().contains(vm);
            if(stale && time>work.get(vm).time()+1e-6 && work.get(vm).demand()>0)
                throw new IllegalStateException("Dropping elapsed work slice host="+getId()+" vm="+vm.getId()+" owner="+vm.getHost().getId()+" now="+time+" previous="+work.get(vm).time());
            return stale;
        });
        double next=super.updateProcessing(time);
        if(getCpuMipsUtilization()>getTotalMipsCapacity()+1e-6)
            throw new IllegalStateException("Fluid CPU work exceeded physical capacity");
        return next;
    }
}
