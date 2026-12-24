"""Run with python3 -B from the extracted ANE-1 energy evidence directory. Output columns are Metal, Core AI, followed by one paired ratio per metric. Exploratory only."""
from statistics import median as med,mean
import csv,json
power=list(csv.DictReader(open('power.csv')))
results=json.load(open('results.json'))
D={'A':[],'B':[]}
for r in csv.DictReader(open('requests.csv')):
 name=r['request_id']
 x=[p for p in power if p['request_id']==name]
 lo=[]; t=0; intervals=[]
 for p in x:
  end=int(p['interval_end_ns']);dur=end-int(p['interval_start_ns']);intervals.append((t,t+dur,[float(p[k+'_w']) for k in ('cpu','gpu','ane')]))
  t+=dur;lo.append(end-t)
 o=(max(lo)+min(lo)+999999999)//2
 def watts(st,en):
  a=int(r[st+'_ns'])-o;b=int(r[en+'_ns'])-o
  return [sum(max(0,min(b,v)-max(a,u))*w[i] for u,v,w in intervals)/(b-a) for i in range(3)]
 idle=[(a+b)/2 for a,b in zip(watts('pre_start','pre_end'),watts('post_start','post_end'))]
 out={k:float(r['native_'+k]) for k in ('reported_ttft_s','prefill_tps','decode_tps')}
 for tag,a,b in [('full','submit','complete'),('front','submit','first_chunk'),('rest','first_chunk','complete')]:
  s=(int(r[b+'_ns'])-int(r[a+'_ns']))/1e9
  gross=watts(a,b)
  w=[g-h for g,h in zip(gross,idle)]
  out.update({tag+'_s':s,tag+'_J':sum(w)*s,tag+'_W':sum(w),tag+'_grossJ':sum(gross)*s})
  for i,label in enumerate(('cpu','gpu','ane')):out[tag+'_'+label+'_W']=w[i]
 assert abs(out['full_J']-results['requests'][name]['net_j'])<1e-7
 D[r['arm']].append(out)
for k in D['A'][0]:print(k,*[round(med(x[k] for x in g),4) for g in D.values()])
import math
def estimate(k):
 return med(math.sqrt(math.prod(x[k] for x in D['A'][i:i+2])/math.prod(x[k] for x in D['B'][i:i+2])) for i in range(0,10,2))
for k in ['full_J','front_J','rest_J','full_grossJ','full_s']:
 print(k,estimate(k))
A,B=[{k:med(x[k] for x in g) for k in g[0]} for g in D.values()]
print('estimated fraction of median energy difference to first chunk',(A['front_J']-B['front_J'])/(A['full_J']-B['full_J']))
print('projected crossover IDs',1+(A['front_s']-B['front_s'])/(1/B['decode_tps']-1/A['decode_tps']))
