"""Training-stage package only. Full neural search and website remain pending."""
from pathlib import Path
import hashlib,json,zipfile,shutil,re,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/144-proof-population';N=L/'neural';sys.path.insert(0,str(N))
from runtime import source_identity
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
evidence=N/'smoke-evidence';evidence.mkdir(exist_ok=False)
for name in ['g3','g1','resumed','v3','f3','rl1']:
 shutil.copyfile(R/'tmp/proof144-neural-v2'/name/'training.json',evidence/(name+'.json'))
shutil.copyfile(D/'recovery-check.json',evidence/'recovery.json');shutil.copyfile(D/'boundary-check.json',evidence/'boundaries.json')
for name in ['README.md','../training-design.md']:
 content=(N/name).read_text(encoding='utf8');assert len(re.findall(r'^## ',content,re.M))==8
assert (N/'README.md').read_text(encoding='utf8').count('<details>')==6
for p in N.rglob('*.json'):
 o=json.loads(p.read_text(encoding='utf8'))
 if 'context' in o:assert o['context']['source_sha256']==source_identity(),p
base=json.loads((R/'research/proof-population-core-v1/package-manifest.json').read_text(encoding='utf8'))
files=sorted({L/f['path'] for f in base['files']}|{p for p in N.rglob('*') if p.is_file()});assert all(p.suffix in {'.py','.md','.json','.jsonl','.txt'} for p in files)
manifest={'edition':'Lab144 neural training stage; online neural search/full lab/formal pages still pending','source_sha256':source_identity(),'model_parameters':279168,'files':[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]}
manifest_bytes=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode();archive=D/'lab144-training-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,data in [(p.relative_to(L).as_posix(),p.read_bytes()) for p in files]+[('PACKAGE-MANIFEST.json',manifest_bytes)]:
  i=zipfile.ZipInfo(name,(2026,10,23,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,data,compresslevel=9)
write(D/'package-manifest.json',manifest);write(D/'package-check.json',{'passed':True,'members':len(files)+1,'bytes':archive.stat().st_size,'sha256':sha(archive),'source_sha256':source_identity(),'contains_weights':False,'contains_upstream_or_dependencies':False,'scope':'Training stage only; outside execution checked separately'})
print({'members':len(files)+1,'bytes':archive.stat().st_size,'source':source_identity()})
