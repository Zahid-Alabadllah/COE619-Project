package kfupm.coe619;
import java.util.Arrays;
import org.cloudsimplus.utilizationmodels.UtilizationModel;
import org.cloudsimplus.utilizationmodels.UtilizationModelAbstract;

/** Current demand stays observable; elapsed execution temporarily uses past demand. */
public final class FluidCpuModel extends UtilizationModelAbstract {
    private final double[] values;
    private final double epoch;
    private double elapsedDemand=Double.NaN;
    public FluidCpuModel(double[] absoluteMipsPerPe){this(absoluteMipsPerPe,0);}
    private FluidCpuModel(double[] values,double epoch) {
        super(UtilizationModel.Unit.ABSOLUTE);
        if(values.length!=288 || Arrays.stream(values).anyMatch(v->!Double.isFinite(v)||v<0))
            throw new IllegalArgumentException("Expected288 finite nonnegative CPU readings");
        this.values=values.clone();this.epoch=epoch;
    }
    public FluidCpuModel(double[] fractions,double capacity,double epoch) {
        this(Arrays.stream(fractions).map(v->v*capacity).toArray(),epoch);
        if(capacity<=0 || Arrays.stream(fractions).anyMatch(v->v>1))throw new IllegalArgumentException("Invalid CPU fractions");
    }
    public double desiredAt(double time) {
        return values[(int)(Math.floor(Math.max(0,time-epoch)/300)%values.length)];
    }
    public double offeredBetween(double start,double end) {
        if(start<epoch || end<start || end>epoch+values.length*300)
            throw new IllegalArgumentException("Offered-work interval is outside this trace");
        double total=0;
        for(int i=0;i<values.length;i++)total+=Math.max(0,Math.min(end,epoch+(i+1)*300)-Math.max(start,epoch+i*300))*values[i];
        return total;
    }
    void beginElapsed(double demand) {
        if(Double.isFinite(elapsedDemand))throw new IllegalStateException("Nested elapsed CPU phase");
        elapsedDemand=demand;
    }
    void endElapsed(){elapsedDemand=Double.NaN;}
    @Override protected double getUtilizationInternal(double time) {
        return Double.isFinite(elapsedDemand)?elapsedDemand:desiredAt(time);
    }
}
