package kfupm.coe619;
import java.util.*;
/** Research-only causal L1 blend; regular five-minute CPU fractions. */
public final class CpuForecastBlend {
 private CpuForecastBlend(){}
 static double ar(double[] v,int t){
  if(System.getProperty("coe619.riskMode","").equals("blend_lad"))return CpuLadModel.forecast(v,t);
  int start=Math.max(0,t-20),n=t-start;if(n<10)return v[t];
  double mx=0,my=0;for(int j=start;j<t;j++){mx+=v[j];my+=v[j+1];}mx/=n;my/=n;
  double xx=0,xy=0;for(int j=start;j<t;j++){xx+=(v[j]-mx)*(v[j]-mx);xy+=(v[j]-mx)*(v[j+1]-my);}
  return Math.max(0,Math.min(1,my+xy/(xx+1e-6)*(v[t]-mx)));
 }
 public static double predict(double[] v){return predict(v,false);}
 public static double predict(double[] v,boolean cautious){
  int t=v.length-1,start=Math.max(20,t-20);if(t-start<10)return v[t];
  List<double[]> pairs=new ArrayList<>();double sum=0;
  for(int j=start;j<t;j++){double delta=ar(v,j)-v[j];if(Math.abs(delta)>1e-12){double w=Math.abs(delta);pairs.add(new double[]{(v[j+1]-v[j])/delta,w});sum+=w;}}
  if(pairs.isEmpty())return v[t];
  if(cautious){double squares=0;for(double[] p:pairs)squares+=p[1]*p[1];double prior=Math.sqrt(squares);pairs.add(new double[]{0,prior});sum+=prior;}
  pairs.sort(Comparator.<double[]>comparingDouble(p->p[0]).thenComparingDouble(p->p[1]));
  sum=0;for(double[] p:pairs)sum+=p[1];
  double total=0,weight=0;for(double[] p:pairs){total+=p[1];if(total>=sum/2-(System.getProperty("coe619.riskMode","").equals("blend_lad")?1e-12*Math.max(1,sum):0)){weight=Math.max(0,Math.min(1,p[0]));break;}}
  return v[t]+weight*(ar(v,t)-v[t]);
 }
 public static void main(String[] args)throws Exception{
  double[] v=java.nio.file.Files.readString(java.nio.file.Path.of(args[0])).lines().filter(s->!s.isBlank()).mapToDouble(Double::parseDouble).toArray();
  for(int t=0;t<v.length-1;t++)System.out.println(t+","+predict(Arrays.copyOf(v,t+1),args.length>1 && args[1].equals("cautious")));
 }
}
