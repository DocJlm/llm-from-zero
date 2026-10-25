from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-world-geometry-v1'
pin=json.loads((D/'repository-pin.json').read_text('utf8'))['commit']
tree=json.loads((R/'.references/hunyuan-world-primary-v1/tree.json').read_text('utf8'))
files={r['path']:r for r in tree['tree'] if r['type']=='blob'}
targets=['hyworld2/worldrecon/hyworldmirror/models/layers/attention.py','hyworld2/worldrecon/hyworldmirror/models/layers/block.py',
 'hyworld2/worldrecon/hyworldmirror/models/utils/camera_utils.py','hyworld2/worldrecon/hyworldmirror/utils/save_utils.py']
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[]
for rel in targets:
    url=f'https://raw.githubusercontent.com/Tencent-Hunyuan/HY-World-2.0/{pin}/{rel}'
    out=C/'HY-World-2.0'/rel
    if out.exists():raw=out.read_bytes()
    else:
        with opener.open(url,timeout=60) as res:raw=res.read(1024*1024+1)
    assert len(raw)<=1024*1024
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==files[rel]['sha']
    out.parent.mkdir(parents=True,exist_ok=True)
    if not out.exists():out.write_bytes(raw)
    rows.append({'path':out.relative_to(R).as_posix(),'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
       'git_blob':files[rel]['sha'],'line_count':len(raw.decode('utf8').splitlines()),'reading':'downloaded_not_read'})
url='https://pytorch3d.org/docs/cameras'
rows.append({'path':None,'url':url,'bytes':None,'sha256':None,'git_blob':None,
 'cache_status':'direct HTTP download returned403 in acquire-extra-v1; no bypass or retry of denied URL',
 'reading':'official page read through web tool: Camera Coordinate Systems, Interfacing with Renderer and PerspectiveCameras sections; not whole HTML or linked material',
 'web_read_date':'2026-10-25','web_line_ranges':[[35,53],[69,106]]})
with (D/'acquisition-extra-v1.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'downloaded':len(rows),'source_reading_credit_from_download':0}))
