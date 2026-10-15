"""Publish selected already verified CPU traces as teaching data, no new model computation."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/100-visual-language-connectors'
RUN=LAB/'results/development-v1'
OUT=ROOT/'docs/.vitepress/theme/data/connector-examples.json'
REPORT=ROOT/'research/connector-example-export-v1.json'
def read(p):return json.loads(p.read_text('utf-8'))
def ident(p,base=ROOT):
 b=p.read_bytes();return dict(path=p.relative_to(base).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def verify(row,base=ROOT):
 got=ident(base/row['path'],base);assert all(got[k]==row[k] for k in ['path','bytes','sha256'])
def save(p,v):
 with p.open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
assert not OUT.exists() and not REPORT.exists()
acceptance=read(ROOT/'research/connector-cpu-acceptance-v1.json')
for row in acceptance['artifacts']:verify(row)
manifest={x['path']:x for x in read(RUN/'manifest.json')['files']}
cases=read(LAB/'cases.json')['cases']
modes=dict(projection=['P01','P02','P03'],query=['Q01','Q02','Q03','Q04','Q05','Q06'],
           resampler=['R01','R02','R03','R04','R05','R06'],gates=['G01','G02','G03','G04','G05','G06'],
           media=['M01','M02','M03','M04','M05','M06'],labels=['D01','D02','D03','S01','S02'])
export={}
for ids in modes.values():
 for cid in ids:
  name=f'cases/{cid}/trace.json';verify(manifest[name],RUN)
  trace=read(RUN/name);assert trace['status']=='complete'
  verify(trace['input']);fixture=read(ROOT/trace['input']['path'])
  export[cid]=dict(id=cid,label=next(x['description'] for x in cases if x['case_id']==cid),
    route=trace['route'],input=fixture['data'],result=trace['result'],
    source=ident(RUN/name),input_identity=trace['input'])
save(OUT,dict(scope='original fixed CPU arrays and saved results, not pretrained visual features or quality',
              modes=modes,cases=export,source_report=ident(RUN/'report.json')))
save(REPORT,dict(status='verified_saved_trace_export',data=ident(OUT),cases=len(export),
                 modes={k:len(v) for k,v in modes.items()},source=ident(Path(__file__)),new_model_execution=False))
print(json.dumps(dict(data=ident(OUT),cases=len(export)),ensure_ascii=False))
