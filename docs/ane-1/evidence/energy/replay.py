"""Run from the extracted evidence directory. Uses only Python's standard library."""
import json,statistics,math,sys
from pathlib import Path
from fixed import fixed,read_csv
from analyze import energy,comparison,NS,envelope
def require(x):
 if not x:raise ValueError("inconsistent record")
def load(p):return json.loads(Path(p).read_text())
def align(rows):
 bounds=[];offset=0;lengths=[]
 for r in rows:
  e=int(r['interval_end_ns']);n=e-int(r['interval_start_ns'])
  require(0<n<=250000000)
  lengths.append(n);offset+=n;bounds.append(e-offset)
 low=max(bounds);high=min(bounds)+NS-1
 require(low<=high)
 def rebuild(t):
  answer=[]
  for row,n in zip(rows,lengths):
   answer.append(dict(row,interval_start_ns=t,interval_end_ns=t+n));t+=n
  return answer
 return high-low,rebuild(low),rebuild((high+low)//2),rebuild(high),max(lengths)
def main():
 path=Path('.')
 official=fixed(path)
 require(official['observations']==20 and not official['by_arm']['energy']['A']['net_j'] and not official['by_arm']['energy']['B']['net_j'])
 meta=load('audit.json')
 req=read_csv(path/'requests.csv');power=read_csv(path/'power.csv')
 require(len(req)==20 and len(power)==4595)
 cells={};aud={};scenarios={}
 for r in req:
  rid=r['request_id'];arm=r['arm'];key=('energy',int(r['block']),int(r['position']))
  rows=[x for x in power if x['request_id']==rid]
  require(len(rows)==meta[rid]['frames'])
  require(all((int(x['interval_end_ns'])+meta[rid]['offset_ns'])%NS==0 for x in rows))
  width,left,mid,right,longest=align(rows)
  require(int(r["pre_start_ns"])-right[0]["interval_start_ns"]>0 and left[-1]["interval_end_ns"]>int(r["post_end_ns"]))
  meas=energy(mid,r)
  for name,series,shift in [('mid',mid,0),('left',left,0),('right',right,0),('earlier',mid,-longest),('later',mid,longest)]:
   shifted=[dict(v,interval_start_ns=v['interval_start_ns']+shift,interval_end_ns=v['interval_end_ns']+shift) for v in series]
   result=energy(shifted,r)
   scenarios.setdefault(name,{})[key]=(r,dict(net_j=result['net_j']))
  cells[key]=(r,meas)
  aud[rid]=dict(origin_width_ms=width/1e6,longest_ms=longest/1e6,**meas)
 def summary(c):
  return dict(by_arm={a:envelope([v['net_j'] for row,v in c.values() if row['arm']==a]) for a in 'AB'},paired=comparison(c,'net_j','energy',fixed=True))
 return dict(original_analysis=official,posthoc=summary(cells),sensitivity={k:summary(v) for k,v in scenarios.items() if k!='mid'},requests=aud)
if __name__=='__main__':print(json.dumps(main(),indent=2,allow_nan=False))
