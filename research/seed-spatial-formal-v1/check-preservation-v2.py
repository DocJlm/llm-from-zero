from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def check(rows):
 for row in rows:
  b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
 return len(rows)
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
start=read(D/'start.json');append=['docs/zh-cn/'+x+'.md' for x in start['append_only_docs']]+[x+'/README.md' for x in start['Lab_roots']]
for rel in append:assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes()),rel
rows=read(D/'lab-root-preservation.json');exact=check([x for x in rows if x['path'] not in append]);assert len(rows)==45 and exact==43
index=git('ls-files','-s','-z','--',*start['Lab_roots']);assert index==(D/'old-lab-index.bin').read_bytes()
assert set(git('diff','--name-only','--',*start['Lab_roots']).decode().splitlines())=={x+'/README.md' for x in start['Lab_roots']}
sources=[]
for name,keys in [('seed-spatial-primary-v1',['primary_sources','derived_files']),('seed-spatial-code-v1',['primary_sources','connector_responses'])]:
 m=read(R/f'research/manifests/{name}.json');sources.append({'manifest':name,'records':check(sum([m[k] for k in keys],[]))})
assert [x['records'] for x in sources]==[199,39]
excluded=set(append+['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'])
locks={}
for name,lock in [('table-reader-font-v1','formal-lock'),('seed-audio-formal-v1','formal-lock'),('seed-spatial-primary-v1','check-lock'),('seed-spatial-code-v1','check-lock')]:
 locks[name]=check([x for x in read(R/f'research/{name}/{lock}.json')['files'] if x['path'] not in excluded])
assert locks=={'table-reader-font-v1':41,'seed-audio-formal-v1':37,'seed-spatial-primary-v1':58,'seed-spatial-code-v1':30}
rel='docs/.vitepress/theme/index.js';raw=(R/rel).read_bytes();extra=''.join("\n    app.component('"+n+"', defineAsyncComponent(() => import('./components/"+n+".vue')))" for n in ['SpatialCameraLab','SpatialEvaluationLab']).encode()
assert raw==(D/'before'/rel).read_bytes()
page=(R/'docs/zh-cn/papers/depth-anything-3.md').read_text('utf8')
assert 'import SpatialCameraLab from' in page and 'import SpatialEvaluationLab from' in page
assert not git('ls-files','--','.references').strip()
out={'passed':True,'sources':sources,'old_locks_rehashed':locks,'old_Lab_root_files':45,'old_Lab_root_exact':43,'old_Lab_READMEs_append_only':2,'old_Lab_index_records':6381,'ignored_weights_rehashed':False,'append_only':append,'theme_index_unchanged':True,'route_local_widget_imports':True,'upstream_snapshots_untracked':True}
with (D/'preservation-check-v2.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False))
