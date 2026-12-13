import pandas as pd,numpy as np,os,gc,json,sys,shutil,time
from pathlib import Path
lang=os.environ['LANG'];root=Path(os.environ.get('EPI_ROOT',Path(__file__).resolve().parents[1]));data=root/'data' if lang=='itwiki' else root/'data'/lang
outdir=data/'monthly_panel';outdir.mkdir(exist_ok=True)
months=[f'2024-{m:02d}' for m in range(1,13)]+[f'2025-{m:02d}' for m in range(1,7)];pre=months[:12]
def chunks(m):
 return pd.read_csv(data/f'clickstream-{lang}-{m}.tsv.gz',sep='\t',header=None,names=['prev','curr','type','n'],compression='gzip',quoting=3,chunksize=200000)
def read_retry(p):
 for attempt in range(10):
  try:return pd.read_pickle(p)
  except OSError as e:
   print('pickle read retry',p,attempt,str(e),flush=True);time.sleep(1)
 raise RuntimeError(f'Unable to read {p}')
def filter_month(m,sources):
 pieces=[]
 for part in chunks(m):
  q=part[part.type.eq('link')&part.prev.isin(sources)][['prev','curr','n']].copy()
  if len(q):pieces.append(q)
  del part,q
 d=pd.concat(pieces,ignore_index=True) if pieces else pd.DataFrame(columns=['prev','curr','n']);del pieces
 tmp=f'/tmp/fixed_{lang}_{m}.pkl';d.to_pickle(tmp)
 for attempt in range(6):
  try:
   shutil.copyfile(tmp,outdir/f'fixed_{m}.pkl')
   if os.path.getsize(outdir/f'fixed_{m}.pkl')==os.path.getsize(tmp):break
  except OSError as e:print('pickle copy retry',m,attempt,str(e),flush=True)
  gc.collect()
 else:raise RuntimeError(f'Unable to store {m}')
 print('saved',m,len(d),flush=True);return d
source_file=outdir/'baseline_sources.json'
if source_file.exists():
 sources=json.loads(source_file.read_text());print('loaded baseline sources',len(sources),flush=True)
else:
 annual=None;active=None
 for m in pre:
  monthly=None
  for part in chunks(m):
   s=part[part.type.eq('link')].groupby('prev').n.sum();monthly=s if monthly is None else monthly.add(s,fill_value=0);del part,s
  annual=monthly if annual is None else annual.add(monthly,fill_value=0)
  active=set(monthly[monthly>=1000].index) if active is None else active&set(monthly[monthly>=1000].index)
  print('baseline sources',m,flush=True);del monthly;gc.collect()
 sources=sorted(set(annual.sort_values(ascending=False).head(5000).index)&active)
 source_file.write_text(json.dumps(sources,ensure_ascii=False));del annual,active;gc.collect()
edge_months={}
for m in pre:
 p=outdir/f'fixed_{m}.pkl'
 d=read_retry(p) if p.exists() else filter_month(m,sources)
 for k in set(map(tuple,d[['prev','curr']].to_numpy())):edge_months[k]=edge_months.get(k,0)+1
 print('baseline edges',m,len(edge_months),flush=True);del d;gc.collect()
for m in months[12:]:
 if not (outdir/f'fixed_{m}.pkl').exists():filter_month(m,sources)
 else:print('saved earlier',m,flush=True)
keys={k for k,v in edge_months.items() if v>=9}
(outdir/'baseline_edges.json').write_text(json.dumps([list(k) for k in keys],ensure_ascii=False))
print('baseline persistent edges',len(keys),flush=True)
del edge_months,keys;gc.collect()
os.execv(sys.executable,[sys.executable,str(Path(__file__).resolve().with_name('finish_panel_from_pickle.py'))])
