"""Research supplement R1. Offline, standard library only. Run via reproduce.py."""
import csv
import json
import math
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NIGHT = ROOT.parents[1] / 'results/2026-12-23-m4-max'
AM = ROOT / 'evidence/energy'
sys.path.insert(0, str(AM))
from analyze import NS, ORDER, comparison, envelope, integral
from fixed import read_csv, fixed
from replay import align, main as reconstruction

def check(condition, label):
    if not condition:
        raise ValueError(label)

def read(path):
    return json.loads(path.read_text())

def csvout(folder, name, rows):
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (folder / (name + '.csv')).open('w', newline='') as output:
        writer = csv.DictWriter(output, keys, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def energy_row(row, intervals, rec):
    rid = row['request_id']
    e = rec['requests'][rid]
    width, low, series, high, longest = align(intervals)
    check(width >= 0 and all(0 < int(i['interval_end_ns']) - int(i['interval_start_ns']) <= 250000000 for i in intervals), rid)
    a, c, b = [int(row[k+'_ns']) for k in ('submit','first_chunk','complete')]
    before, after = e['idle_pre_w'], e['idle_post_w']
    idle = (before + after)/2
    result = {k:e[k] for k in ('net_j','gross_j','net_w','pre_only_j','post_only_j','baseline_drift_w','idle_pre_w','idle_post_w')}
    result.update(width_ms=width/1e6, longest_ms=longest/1e6, frames=len(series))
    for label, stamp in [('front', c), ('minus', c-longest), ('plus', c+longest)]:
        for part, x, y in [('first', a, stamp), ('rest', stamp, b)]:
            gross = integral(series, x, y)[0]
            result[label+'_'+part+'_j'] = gross - idle*(y-x)/NS
            if label == 'front':
                result[part+'_w'] = gross*NS/(y-x) - idle
        check(abs(result[label+'_first_j']+result[label+'_rest_j']-e['net_j'])<1e-8, rid+' additivity')
    for key in ('left','right','earlier','later'):
        # Recompute with the actual interval length, including both idle baselines.
        from analyze import energy
        shift = {'earlier':-longest,'later':longest}.get(key,0)
        source = {'left':low,'right':high}.get(key,series)
        shifted = [dict(v, interval_start_ns=v['interval_start_ns']+shift,
                        interval_end_ns=v['interval_end_ns']+shift) for v in source]
        result[key+'_j'] = energy(shifted, row)['net_j']
    return result

def derive(folder):
    night = fixed(NIGHT)
    check(night==read(NIGHT/'fixed-work.json'), 'overnight replay')
    import contextlib
    with contextlib.chdir(AM):
        am = reconstruction()
    check(am==read(AM/'results.json'), 'morning replay')
    controls=read(ROOT/'evidence/controls.json')
    answers=read(NIGHT/'unscored-answers.json')
    powers=read_csv(AM/'power.csv')
    check(len(powers)==4595,'frame count')
    profiles, ledger, samples, pairrows, stats = [], [], [], [], []
    raw, by_key = {}, {}
    for phase,path in [('latency',NIGHT),('energy',AM)]:
        rows=read_csv(path/'requests.csv')
        check(len(rows)==(24 if phase=='latency' else 20),phase)
        for i,r in enumerate(rows):
            arm=r['arm']
            key=(phase,i//4+1,i%4+1)
            rid=r['request_id']
            check(rid==f'{phase}-{key[1]}-{key[2]}-{arm}' and ORDER[i//4][i%4]==arm, rid)
            check(all(r[k]=='1' for k in ('scored','completed','qualified')) and r['quality_pass']=='0',rid)
            check(r['input_ids']=='16000' and r['output_ids']=='128' and r['output_sha256']==answers[arm]['sha256'], rid)
            check(not r['first_id_ns'] and not r['last_id_ns'] and not r['native_prefill_ns'],rid)
            a,c,b=[int(r[k+'_ns']) for k in ('submit','first_chunk','complete')]
            data=dict(wall_s=(b-a)/NS,chunk_s=(c-a)/NS,remaining_s=(b-c)/NS,
                      ttft_s=float(r['native_reported_ttft_s']),prefill_tps=float(r['native_prefill_tps']),decode_tps=float(r['native_decode_tps']))
            if phase=='energy':
                check(am['original_analysis']['requests'][rid]['energy_unavailable']=='gap/overlap in sampler coverage',rid)
                for side in ('pre','post'):
                    check(int(r[side+'_end_ns'])-int(r[side+'_start_ns'])>=10*NS,rid)
                extra=energy_row(r,[v for v in powers if v['request_id']==rid],am)
                profiles.append(dict(request_id=rid,arm=arm,**extra))
                data.update(extra)
            raw[rid]=r
            by_key[key]=(r,data)
            samples.append(dict(request_id=rid,phase=phase,block=key[1],order=ORDER[key[1]-1],position=key[2],arm=arm,**data))
    for phase in ('latency','energy'):
        for block,order in enumerate(ORDER,1):
            for pos,arm in enumerate(order,1):
                rid=f'{phase}-{block}-{pos}-{arm}'
                r=raw.get(rid)
                ctrl=controls.get(rid)
                item=dict(request_id=rid,phase=phase,order=order,position=pos,block=block,arm=arm,attempted=int(bool(ctrl)),
                          recorded=int(bool(r)),fixed_work=int(bool(r)),qualified_energy=0,
                          exploratory_energy=int(phase=='energy' and bool(r)))
                if ctrl:
                    warm=ctrl['warm_ns']
                    drift=ctrl['canary']['ns']/ctrl['canary']['baseline']-1
                    check(2<=len(warm)<=6 and max(warm[-2:])/min(warm[-2:])<=1.01 and abs(drift)<=.05,rid)
                    item.update(warmups=len(warm),stable=1,canary_pct=100*drift,
                                gate_seconds=ctrl['cpu-idle'][1],rescore_gate_seconds=ctrl['pre-score-idle'][1])
                if r:
                    check(ctrl['clock_markers']==[1,1] and ctrl['placement']['eligible'],rid)
                    item.update(input_ids=r['input_ids'],output_ids=r['output_ids'],output='truncated',finish=r['stop_reason'],
                                energy_reason='coverage rejected' if phase=='energy' else 'unsampled')
                else:
                    item['energy_reason']='password required before scoring' if ctrl else 'skipped after failure'
                ledger.append(item)
    check(len(controls)==45 and len(ledger)==48,'inventory')
    for phase in ('latency','energy'):
        metrics=['wall_s','chunk_s','remaining_s','ttft_s','prefill_tps','decode_tps']
        if phase=='energy':
            metrics+=['net_j','gross_j','net_w','left_j','right_j','earlier_j','later_j','pre_only_j','post_only_j',
                      'front_first_j','front_rest_j','minus_first_j','minus_rest_j','plus_first_j','plus_rest_j','first_w','rest_w']
        for metric in metrics:
            lookup='decode_tps' if metric.endswith('_tps') else 'wall_s'
            cells={k:(r,{lookup:v[metric]}) for k,(r,v) in by_key.items() if k[0]==phase}
            comp=comparison(cells,lookup,phase,fixed=True)
            if metric=='wall_s' and phase=='latency':check(comp==night['latency'],'primary')
            if metric=='net_j':check(comp==am['posthoc']['paired'],'energy')
            for arm in 'AB':
                vals=[v[lookup] for r,v in cells.values() if r['arm']==arm]
                stats.append(dict(phase=phase,metric=metric,arm=arm,**envelope(vals)))
            record=dict(phase=phase,metric=metric,ratio='B/A' if lookup=='decode_tps' else 'A/B',
                        **comp['summary'],lo95=comp['ci95'][0],hi95=comp['ci95'][1],direction=comp['direction'])
            for k in ('ABBA','BAAB'):record[k]=comp['order'][k]['median']
            for label,key in [('block','blocks'),('omit','leave_one_out')]:
                for j,x in enumerate(comp[key],1):record[label+str(j)]=x
            pairrows.append(record)
    matched=[]
    for (phase,i,j),(r,v) in by_key.items():
        if phase=='energy':
            ref=by_key['latency',i,j][1]
            matched.append(dict(request_id=r['request_id'],arm=r['arm'],sampled_s=v['wall_s'],unsampled_s=ref['wall_s'],
                                delta_ms=1000*(v['wall_s']-ref['wall_s']),ratio=v['wall_s']/ref['wall_s']))
    for name,rows in [('ledger',ledger),('requests',samples),('statistics',stats),('paired',pairrows),('matched',matched),('exploratory',profiles)]:
        csvout(folder,name,rows)
    med={(r['phase'],r['metric'],r['arm']):r['median'] for r in stats}
    summary={}
    for phase in ('latency','energy'):
        def ab(k):return [med[phase,k,a] for a in 'AB']
        x,y=ab('chunk_s')
        u,v=ab('decode_tps')
        summary[phase+'_proxy_ids']=1+(x-y)/(1/v-1/u)
    def share(k):
        def gap(metric):return med['energy',metric,'A']-med['energy',metric,'B']
        return gap(k)/gap('net_j')
    summary['front_share']={k:share(k+'_first_j') for k in ('front','minus','plus')}
    summary['matched']={arm:{k:envelope([r[k] for r in matched if r['arm']==arm]) for k in ('ratio','delta_ms')} for arm in 'AB'}
    summary['drift_ns']=envelope([r['drift_ns'] for r in controls.values() if r.get('drift_ns')!=None])
    for k in ('width_ms','longest_ms','baseline_drift_w'):
        summary[k]=envelope([r[k] for r in profiles])
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return samples,pairrows,stats
