"""Recheck existing forecast modes after shared median-summation correction."""
import sys,csv,gzip,subprocess,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from evaluate_blend_selector import select as original
from evaluate_regularized_blend import select as cautious

def main():
 root=Path(__file__).resolve().parents[2];results=[]
 for cohort,skip,mode,model in [('blend_frozen_holdout',2,'original',original),('rnd_regularized_august',1,'cautious',cautious)]:
  with gzip.open(root/f'results/predictor_investigation/{cohort}/normalized_vm_cpu.csv.gz','rt') as f:rows=list(csv.reader(f))[1:]
  count=0;maximum=0.
  for row in rows:
   values=list(map(float,row[skip:]));p=root/'target/blend-parity/compat-input.txt';p.write_text('\n'.join(map(str,values)))
   command=['C:/Users/zahed/.jdk/jdk-25.0.2/bin/java.exe','-cp',str(root/'target/blend-parity'),'kfupm.coe619.CpuForecastBlend',str(p)]
   if mode=='cautious':command.append('cautious')
   for line in subprocess.check_output(command,text=True).splitlines():
    t,pred=line.split(',');maximum=max(maximum,abs(float(pred)-model(values,int(t))));count+=1
  results.append(dict(mode=mode,predictions=count,max_difference=maximum,passed=maximum<1e-10))
 p=root/'results/predictor_investigation/fluid_cpu/lad_shared_helper_compatibility.json';p.write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results));assert all(r['passed'] for r in results)
if __name__=='__main__':main()
