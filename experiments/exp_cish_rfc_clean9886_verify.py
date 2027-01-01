"""Re-run R391 on a well-formed RFC Editor index and cross-check with full-tree parsing."""
from pathlib import Path
from xml.etree import ElementTree as ET
import gzip,hashlib,runpy,sys,calendar,collections,re,tempfile,json,time
start=time.perf_counter()
base=Path(__file__).resolve().parent
fn='RFC_R381_Codex-GPT-6_20261223.xml'
source=Path(sys.argv[1]); target=Path(sys.argv[2]); xml=source.read_bytes()
if source.suffix=='.gz':xml=gzip.decompress(xml)
x=ET.fromstring(xml)
docs=x.findall('{*}rfc-entry')
idx={r.findtext('{*}doc-id'):r for r in docs}
assert len(idx)==len(docs)
mon={m:i for i,m in enumerate(calendar.month_name) if m}
dt={k:(int(v.findtext('{*}date/{*}year')),mon[v.findtext('{*}date/{*}month')]) for k,v in idx.items()}
obs=collections.defaultdict(set)
for k,v in idx.items():
    for tag in ['updates','obsoletes']:
        for e in v.findall('{*}'+tag+'/{*}doc-id'):
            if e.text in idx and dt[e.text]<dt[k]:obs[e.text,dt[k][0]].add(k)
exact={(i,t):int(any(obs.get((i,j)) for j in range(t+1,t+4))) for (i,t),s in obs.items() if len(s)>1 and 1995<=t<=2022}
old=base.parent.parent/'patent/overnight_ideation_20261221'/fn
raw=old.read_text(encoding='utf8')
orig=re.findall('<rfc-entry>.*?</rfc-entry>',raw,re.S)
old_ids=[re.search(r'<doc-id>(RFC\d+)',z)[1] for z in orig]
orig_counts=collections.Counter(old_ids)
R=next(base.glob('CISH*R391*.py'))
f=runpy.run_path(str(R))
with tempfile.TemporaryDirectory() as d:
    (Path(d)/fn).write_bytes(xml)
    rows,bad=f['rfc_rows'](Path(d))
assert not bad and exact=={(r[1],r[0]):r[-1] for r in rows}
pre=json.loads(next(base.glob('RFC独立来源分母*R393*.json')).read_text(encoding='utf8'))
oldset={(r['target'],r['year']):r['y'] for r in pre['rows'] if r['unique']>=2}
z={'url':'https://www.rfc-editor.org/rfc-index.xml','index_digest':hashlib.sha256(xml).hexdigest(),'R391_sha':hashlib.sha256(R.read_bytes()).hexdigest(),
   'index_count':len(docs),'earliest_latest':(min(dt.values()),max(dt.values())),'old_fragments':len(orig),'old_ids':len(orig_counts),
   'old_doubled_ids':sum(k==2 for k in orig_counts.values()),'new_not_in_old':len(set(idx)-set(old_ids)),
   'old_not_in_new':len(set(old_ids)-set(idx)),'new_surge':len(exact.keys()-oldset.keys()),'lost_surge':len(oldset.keys()-exact.keys()),
   'common_changed_outcome':sum(exact[k]!=oldset[k] for k in exact.keys()&oldset.keys()),'n_surge':len(exact)}
for scope,disj in [('rolling',False),('purged',True)]:
    summary=f['experiment'](rows,range(2019,2023),3,disj);pred=[]
    for year in range(2019,2023):
        te=[r for r in rows if r[0]==year]; tids={r[1] for r in te}
        tr=[r for r in rows if r[0]+3<=year and (not disj or r[1] not in tids)]
        for r,p,q in zip(te,f['fit_predict'](tr,te,False),f['fit_predict'](tr,te,True)):
            pred.append(dict(rfc=r[1],year=year,y=r[-1],base=p,added=q))
    summary['calls']=len(pred)
    for k in ('base','added'):
        summary[k+'_threshold_0.5']={'fp':sum(r[k]>=.5 and not r['y'] for r in pred),'fn':sum(r[k]<.5 and r['y'] for r in pred)}
    summary['predictions']=pred;z[scope]=summary
z['elapsed']=time.perf_counter()-start
target.open('x',encoding='utf8').write(json.dumps(z,indent=2))
print({k:v for k,v in z.items() if k not in ('rolling','purged')})
for k in ('rolling','purged'):print({a:b for a,b in z[k].items() if a not in ('predictions','by_year')})
