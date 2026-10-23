from pathlib import Path
import json,hashlib,zipfile,tempfile,subprocess,sys,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/145-expert-cache'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
dirs=['configs','data-v2','data-check-v2','routing-check-v1','cache-check-v2','model-check-v1','owner-check-v1','train-full-v2','train-paused-v2','train-resumed-v2','generate-full-v2','generate-paused-v2','generate-resumed-v2','score-v2','recovery-check-v1','reference-check-v1','estimate-v1']
paths=[p for p in L.iterdir() if p.is_file() and (p.suffix in ['.py','.md'] or p.name=='.gitignore')]
for dirname in dirs:paths.extend(p for p in (L/dirname).rglob('*') if p.is_file() and p.suffix in ['.json','.jsonl'])
paths=sorted(set(paths));records=[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in paths]
for p in paths:
 if p.suffix=='.py':ast.parse(p.read_text(encoding='utf8'),filename=str(p))
bundle={'schema':'lab145-distribution-v1','scope':'Original code/data and accepted CPU evidence; no tensors/dependencies/upstream files','files':records}
zip_path=D/'lab145-expert-cache-v1.zip';assert not zip_path.exists()
with zipfile.ZipFile(zip_path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in paths:
  info=zipfile.ZipInfo('145-expert-cache/'+p.relative_to(L).as_posix(),date_time=(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
 info=zipfile.ZipInfo('145-expert-cache/MANIFEST.json',date_time=(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,(json.dumps(bundle,ensure_ascii=False,indent=2)+'\n').encode())
target=Path(tempfile.mkdtemp(prefix='llm145-portable-')).resolve();external=target/'145-expert-cache'
with zipfile.ZipFile(zip_path) as z:
 for info in z.infolist():
  dest=(target/info.filename).resolve();assert dest.is_relative_to(target) and not dest.exists();dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(info))
assert read(external/'MANIFEST.json')==bundle
for row in records:assert sha(external/row['path'])==row['sha256'] and (external/row['path']).stat().st_size==row['bytes']
write(D/'package-manifest.json',{'passed':True,'zip_path':zip_path.relative_to(R).as_posix(),'zip_bytes':zip_path.stat().st_size,'zip_sha256':sha(zip_path),'members':len(records)+1,'external_directory':str(external),'files':records})
commands=[]
blocker="import sys,runpy,importlib.abc,os;sys.path.insert(0,os.getcwd());exec('class Block(importlib.abc.MetaPathFinder):\\n def find_spec(self,fullname,path=None,target=None):\\n  if fullname.split(\".\")[0] in [\"torch\",\"numpy\"]: raise RuntimeError(\"Forbidden neural import: \"+fullname)');sys.meta_path.insert(0,Block());sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name='__main__');assert 'torch' not in sys.modules and 'numpy' not in sys.modules"
def run(name,script,args,neural=False,expected=0):
 cmd=[sys.executable,'-B','-X','utf8']+([script] if neural else ['-c',blocker,script])+args
 result=subprocess.run(cmd,cwd=external,capture_output=True);(D/(name+'.portable.log')).write_bytes(result.stdout+result.stderr);entry={'label':name,'script':script,'arguments':args,'neural_imports_blocked':not neural,'exit_code':result.returncode,'expected':expected};commands.append(entry);write(D/'portability-progress.json',{'commands':commands,'external_directory':str(external)});assert result.returncode==expected,(name,result.stdout[-1500:],result.stderr[-2500:])
run('build','build-data.py',['--out','outside-data'])
run('data','check-data.py',['--data','outside-data','--out','outside-data-check'])
run('routing','check-routing.py',['--out','outside-routing'])
run('reference','check-reference.py',['--out','outside-reference'])
run('estimate','estimate.py',['--out','outside-estimate'])
run('frozen-score','evaluate.py',['--data','outside-data','--samples','generate-full-v2/samples.json','--out','outside-frozen-score'])
pairs=[('data-v2/'+p.name,'outside-data/'+p.name) for p in (L/'data-v2').iterdir() if p.is_file()]+[('data-check-v2/results.json','outside-data-check/results.json'),('routing-check-v1/results.json','outside-routing/results.json'),('reference-check-v1/results.json','outside-reference/results.json'),('estimate-v1/estimates.json','outside-estimate/estimates.json'),('score-v2/results.json','outside-frozen-score/results.json')]
for original,new in pairs:assert (L/original).read_bytes()==(external/new).read_bytes(),original
before={p.name:sha(p) for p in (external/'outside-data').iterdir() if p.is_file()};run('overwrite','build-data.py',['--out','outside-data'],expected=1);assert before=={p.name:sha(p) for p in (external/'outside-data').iterdir() if p.is_file()}
run('train','train.py',['--data','outside-data','--out','outside-train','--updates','1','--batch','2'],neural=True)
run('generate','generate.py',['--data','outside-data','--out','outside-generate','--checkpoint','outside-train/checkpoint.pt','--limit','2','--max-new','2'],neural=True)
run('live-score','evaluate.py',['--data','outside-data','--samples','outside-generate/samples.json','--out','outside-live-score'])
sys.path.insert(0,str(L));import checkpoint
a=checkpoint.load(L/'recovery-check-v1/isolated-training/checkpoint.pt','training145-v1');b=checkpoint.load(external/'outside-train/checkpoint.pt','training145-v1');assert checkpoint.tree_identity(a)==checkpoint.tree_identity(b)
result={'passed':True,'commands':commands,'external_directory':str(external),'package_members_verified':len(records)+1,'same_byte_outputs':[{'source':x,'external':y,'sha256':sha(external/y)} for x,y in pairs],'overwrite_refused_previous_bytes_preserved':True,'training_payload_exact':True,'training_model_sha256':b['model_sha256'],'training_summary':read(external/'outside-train/summary.json'),'generation_summary':read(external/'outside-generate/summary.json'),'live_score':read(external/'outside-live-score/results.json'),'new_dependencies':0,'temporary_directory_removed':False}
write(D/'portability-check.json',result);print({'passed':True,'members':len(records)+1,'commands':len(commands),'same_bytes':len(pairs),'training_payload_exact':True})
