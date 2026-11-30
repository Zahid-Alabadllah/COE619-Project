package kfupm.coe619;
import java.util.*;
/** Research-only exact LAD AR1 on at most20 resolved pairs. */
public final class CpuLadModel {
 private CpuLadModel(){}
 private static final Map<List<Double>,Double> cache=new LinkedHashMap<>(4096,.75f,true){
  @Override protected boolean removeEldestEntry(Map.Entry<List<Double>,Double> e){return size()>4096;}
 };
 public static double forecast(double[] v,int t){
  int start=Math.max(0,t-20),n=t-start;if(n<10)return v[t];
  List<Double> key=new ArrayList<>();for(int j=start;j<=t;j++)key.add(v[j]);
  Double saved=cache.get(key);if(saved!=null)return saved;
  TreeSet<Double> slopes=new TreeSet<>();slopes.add(0.);
  for(int i=start;i<t;i++)for(int j=i+1;j<t;j++){
   double dx=v[i]-v[j];if(Math.abs(dx)>1e-12){double s=(v[i+1]-v[j+1])/dx;slopes.add(s==0?0.:s);}
  }
  double bestCost=Double.POSITIVE_INFINITY,bestSlope=0,bestIntercept=0;List<double[]> fits=new ArrayList<>();
  for(double slope:slopes){
   double[] residuals=new double[n];for(int j=0;j<n;j++)residuals[j]=v[start+j+1]-slope*v[start+j];
   Arrays.sort(residuals);double intercept=n%2==0?(residuals[n/2-1]+residuals[n/2])/2:residuals[n/2];
   double cost=0;for(int j=start;j<t;j++)cost+=Math.abs(v[j+1]-intercept-slope*v[j]);
   fits.add(new double[]{slope,intercept,cost});
   if(cost<bestCost || cost==bestCost && Math.abs(slope)<Math.abs(bestSlope)){bestCost=cost;bestSlope=slope;bestIntercept=intercept;}
  }
  double chosenSlope=Double.POSITIVE_INFINITY;
  for(double[] f:fits)if(f[2]<=bestCost+1e-12 && Math.abs(f[0])<Math.abs(chosenSlope)){chosenSlope=f[0];bestSlope=f[0];bestIntercept=f[1];}
  double value=Math.max(0,Math.min(1,bestIntercept+bestSlope*v[t]));cache.put(List.copyOf(key),value);return value;
 }
 public static void main(String[] args)throws Exception{
 double[] v=java.nio.file.Files.readString(java.nio.file.Path.of(args[0])).lines().filter(x->!x.isBlank()).mapToDouble(Double::parseDouble).toArray();
 for(int t=0;t<v.length-1;t++)System.out.println(t+","+forecast(v,t));
 }
}
