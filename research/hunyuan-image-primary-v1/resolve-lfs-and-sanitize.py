from pathlib import Path
import runpy,json,urllib.parse,hashlib
D=Path(__file__).resolve().parent;R=D.parents[1];C=R/'.references/hunyuan-image-primary-v1'
api=runpy.run_path(str(D/'acquire-intake.py'))
# Retain stable requested URLs and redirect host/path, never transient signed queries.
changed=[]
def clean(obj):
    if isinstance(obj,dict):
        if 'final_url' in obj:
            parts=urllib.parse.urlsplit(obj['final_url'])
            if parts.query:
                obj['final_url']=urllib.parse.urlunsplit((parts.scheme,parts.netloc,parts.path,'',''))
                obj['redirect_query_omitted']=True
        for value in obj.values():clean(value)
    elif isinstance(obj,list):
        for value in obj:clean(value)
for p in sorted(D.glob('acquisition*.json')):
    before=p.read_bytes();obj=json.loads(before);clean(obj)
    after=(json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf8')
    if before!=after:
        p.write_bytes(after);changed.append(p.name)
sha='307df8801d176740dafb67b2872c831cb9362cf9'
targets=[(f'image21/lfs-assets/demo_case{i}.png',f'https://media.githubusercontent.com/media/Tencent-Hunyuan/HunyuanImage-2.1/{sha}/assets/demo_case{i}.png') for i in (5,6)]
rows=api['batch'](targets)
for i,row in zip((5,6),rows):
    assert 'error' not in row,row
    lines=(C/f'image21/assets/demo_case{i}.png').read_text().splitlines()
    oid=lines[1].split('sha256:')[1];size=int(lines[2].split()[1])
    assert row['sha256']==oid and row['bytes']==size
    row['lfs_pointer']=f'.references/hunyuan-image-primary-v1/image21/assets/demo_case{i}.png'
    row['lfs_oid_and_size_verified']=True
api['save']('acquisition-lfs.json',{'sources':rows,'sanitized_acquisition_files':changed,'reason':'Omit temporary signed redirect queries; stable URLs and content hashes retained.'})
