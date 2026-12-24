"""Verify R1 from a clean checkout. No device APIs or writes to the source tree."""
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from derive import ROOT, NIGHT, AM, derive, read, check
from figures import draw

REPO = ROOT.parents[1]

def run(cwd, *args):
    return subprocess.check_output([sys.executable,'-B',*args],cwd=cwd)

def validate_links():
    for p in [REPO/'README.md',REPO/'METHODOLOGY.md',*ROOT.glob('*.md')]:
        for target in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if target.startswith(('https://','http://')):
                continue
            name,_,fragment=target.partition('#')
            dest=(p.parent/name).resolve() if name else p
            check(dest.is_relative_to(REPO) and dest.exists(),str(dest))
            if fragment:
                headings=re.findall(r'^#+ (.*)$',dest.read_text(),re.M)
                check(fragment in [re.sub(r'[^\w -]','',v.lower()).replace(' ','-') for v in headings],target)

def main():
    check(sys.version_info[:2]==(3,11),'Use CPython 3.11 for exact replay')
    for line in (ROOT/'inputs.sha256').read_text().splitlines():
        pin,name=line.split('  ',1)
        check(hashlib.sha256((REPO/name).read_bytes()).hexdigest()==pin,name)
    check(run(REPO,'-I','analysis/fixed.py',str(NIGHT))==(NIGHT/'fixed-work.json').read_bytes(),'night byte identity')
    check(run(AM,'replay.py')==(AM/'results.json').read_bytes(),'energy byte identity')
    check(run(AM,'-I',str(HERE/'decomp.py'))==(HERE/'astra-local.txt').read_bytes(),'reviewer replay')
    different=[]
    for a,b in zip((HERE/'astra-local.txt').read_text().splitlines(),(HERE/'analysis-results.txt').read_text().splitlines(),strict=True):
        for x,y in zip(a.split(),b.split(),strict=True):
            if x!=y:different.append(abs(float(x)-float(y)))
    check(len(different)==4 and max(different)==5.329070518200751e-15,'reviewer delta changed')
    with tempfile.TemporaryDirectory() as t:
        out=Path(t)
        rows,pairs,stats=derive(out)
        draw(out,rows,pairs,stats)
        for p in out.iterdir():
            dest=ROOT/('figures' if p.suffix=='.svg' else 'tables')/p.name
            check(p.read_bytes()==dest.read_bytes(),p.name)
            if p.suffix=='.svg':
                tree=ET.parse(p)
                check(tree.getroot().tag.endswith('svg') and tree.find('{*}desc') is not None,p.name)
        check(len(list(out.iterdir()))==10,'generated files')
        check(len(rows)==44 and len(stats)==58 and len(pairs)==29,'summary rows')
        ledger=list(csv.DictReader((out/'ledger.csv').open()))
        check(len(ledger)==48 and sum(int(x['attempted']) for x in ledger)==45,'attempts')
        check(sum(int(x['qualified_energy']) for x in ledger)==0,'energy status')
        labels=[(x['phase'],x['block'],x['position'],x['arm']) for x in ledger]
        check(labels==[tuple(x.values()) for x in csv.DictReader((REPO/'schema/planned-order.csv').open())],'order')
        med={(v['phase'],v['metric'],v['arm']):v['median'] for v in stats}
        ratio={(v['phase'],v['metric']):v for v in pairs}
        for filename in (REPO/'README.md',ROOT/'REPORT.md'):
            text=filename.read_text()
            wall=ratio['latency','wall_s']
            for number in [f"{100*(1-wall['median']):.2f}%",f"{ratio['energy','net_j']['median']:.2f}×",
                           *(f"{wall[k]:.5f}" for k in ('median','lo95','hi95'))]:
                check(number in text,number)
            for arm in 'AB':
                for k,fmt in [('wall_s','.3f'),('chunk_s','.3f'),('prefill_tps',',.0f'),('decode_tps','.2f')]:
                    value=format(med['latency',k,arm],fmt)
                    check(value in text,value)
            check('zero qualified energy observations' in text.lower(),filename)
        report=(ROOT/'REPORT.md').read_text()
        for arm in 'AB':
            for metric,fmt in [('net_j','.2f'),('net_w','.2f'),('gross_j','.2f'),('wall_s','.3f'),('chunk_s','.3f')]:
                number=format(med['energy',metric,arm],fmt)
                check(number in report,number)
        for row in rows:
            if row['phase']=='energy':
                for col,src in [('net_j','net_j'),('net_w','net_w'),('gross_j','gross_j')]:
                    check(row[col]==read(AM/'results.json')['requests'][row['request_id']][src],col)
        print('Verified 48 planned cells, 45 attempts, 44 recorded, 24 primary, zero qualified energy.')
    validate_links()
    print('Exact night and morning replay, reviewer delta, three SVGs, seven tables, headline rounding and local links passed.')

if __name__=='__main__':main()
