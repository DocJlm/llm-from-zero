from pathlib import Path
import concurrent.futures,datetime,hashlib,json,shutil,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-world-geometry-v1'
C.mkdir(exist_ok=False)
P=R/'research/hunyuan-world-primary-v1';oldcache=R/'.references/hunyuan-world-primary-v1'
pin=json.loads((P/'repository-pin.json').read_text('utf8'));tree=json.loads((oldcache/'tree.json').read_text('utf8'))
def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
save(D/'start.json',{'parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
    'previous_goal_turn':'progress','started_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'adopted world coordinates/priors/resolution code, original CPU checks and complete experiment protocol; no full pretrained runs'})
save(D/'repository-pin.json',pin)
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,p)
(D/'candidates').mkdir()
for p in (P/'candidates').glob('*.md'):shutil.copyfile(p,D/'candidates'/p.name)
shutil.copyfile(P/'run-command.py',D/'run-command.py')
files={r['path']:r for r in tree['tree'] if r['type']=='blob'}
targets=['hyworld2/worldgen/src/pointcloud.py','hyworld2/worldrecon/pipeline.py',
 'hyworld2/worldrecon/hyworldmirror/models/utils/geometry.py','hyworld2/worldrecon/hyworldmirror/models/utils/grid.py',
 'hyworld2/worldrecon/hyworldmirror/models/utils/priors.py','hyworld2/worldrecon/hyworldmirror/utils/geometry.py',
 'hyworld2/worldrecon/hyworldmirror/utils/inference_utils.py','hyworld2/worldrecon/hyworldmirror/models/models/worldmirror.py',
 'hyworld2/worldrecon/hyworldmirror/models/models/visual_transformer.py']
def fetch(rel):
    row=files[rel];url=f'https://raw.githubusercontent.com/Tencent-Hunyuan/HY-World-2.0/{pin["commit"]}/{rel}'
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with opener.open(url,timeout=60) as response:raw=response.read(2*1024*1024+1)
    assert len(raw)<=2*1024*1024
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['sha']
    out=C/'HY-World-2.0'/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(raw)
    return {'path':out.relative_to(R).as_posix(),'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
      'git_blob':row['sha'],'line_count':len(raw.decode('utf8').splitlines()),'reading':'downloaded_not_read'}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
save(D/'acquisition-v1.json',rows)
print(json.dumps({'downloaded':len(rows),'reading_credit':0,'weights':0}))
