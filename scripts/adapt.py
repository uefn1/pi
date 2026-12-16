#!/usr/bin/env python3
import argparse,json,math
from itertools import combinations
p=argparse.ArgumentParser()
for name,kw in [("--state",{"default":"state.json"}),("--initial",{"type":int,"default":1000}),("--target-seconds",{"type":int,"default":1200}),("--max-runs",{"type":int,"default":0}),("--elapsed",{"type":float,"default":0}),("--completed-digits",{"type":int,"default":0})]: p.add_argument(name,**kw)
a=p.parse_args()
try:
 with open(a.state,encoding="utf-8") as f: state=json.load(f)
except (FileNotFoundError,json.JSONDecodeError): state={}
if state.get("radix")!=16: state={"radix":16,"digits":0,"runs":0,"samples":[]}
samples=state.get("samples",[])
if a.elapsed>0 and a.completed_digits>0:
 samples.append([a.completed_digits,a.elapsed]);samples=samples[-30:]
 state.update(radix=16,digits=a.completed_digits,runs=int(state.get("runs",0))+1,samples=samples,last_measured_digits=a.completed_digits,last_elapsed=a.elapsed,last_success=True)
if a.max_runs and int(state.get("runs",0))>=a.max_runs: raise SystemExit("stop=max_runs")
if int(state.get("digits",0))==0: target=max(1,a.initial)
else:
 pts=[(math.log(int(n)),math.log(float(t))) for n,t in samples if n>0 and t>0 and math.isfinite(float(t))]
 if len(pts)<2: target=max(1,int(state.get("last_measured_digits",a.initial)))
 else:
  slopes=sorted((y2-y1)/(x2-x1) for (x1,y1),(x2,y2) in combinations(pts,2) if x1!=x2)
  alpha=min(1.6,max(.8,slopes[len(slopes)//2])) if slopes else 1.0
  intercept=sorted(y-alpha*x for x,y in pts)[len(pts)//2]
  residual=sorted(y-(intercept+alpha*x) for x,y in pts);bias=max(0,residual[min(len(residual)-1,math.ceil(.8*len(residual))-1)])
  target=max(1,int(math.exp((math.log(max(1,a.target_seconds*.9))-intercept-bias)/alpha)))
  prev=int(state.get("last_measured_digits",state.get("digits",0)))
  if prev: target=min(target,max(1,int(prev*1.5)))
  state["model"]={"method":"Theil-Sen log-log regression","alpha":alpha,"sample_count":len(pts),"predicted_digits":target}
with open(a.state,"w",encoding="utf-8") as f: json.dump(state,f,indent=2)
print(f"next_digits={target}")
open("next_digits.txt","w").write(str(target))
