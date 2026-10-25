from pathlib import Path
import difflib, json, hashlib
D=Path(__file__).resolve().parent
C=D.parents[1]/'.references/hunyuan-3d-code-v1'
pairs=[
 ('Hunyuan3D-2.1/hy3dshape/hy3dshape/models/conditioner.py',1,274,'Hunyuan3D-2/hy3dgen/shapegen/models/conditioner.py',1,None),
 ('Hunyuan3D-2.1/hy3dshape/hy3dshape/models/autoencoders/attention_blocks.py',1,716,'Hunyuan3D-2/hy3dgen/shapegen/models/autoencoders/attention_blocks.py',1,None),
 ('Hunyuan3D-2/hy3dgen/shapegen/schedulers.py',1,321,'Hunyuan3D-2.1/hy3dshape/hy3dshape/schedulers.py',1,321),
 ('Hunyuan3D-2/hy3dgen/shapegen/models/autoencoders/volume_decoders.py',1,182,'Hunyuan3D-2.1/hy3dshape/hy3dshape/models/autoencoders/volume_decoders.py',1,182),
]
rows=[]
for ap,a,b,bp,c,d in pairs:
    al=(C/ap).read_text('utf8').splitlines();bl=(C/bp).read_text('utf8').splitlines()
    if d is None:d=len(bl)
    diff=list(difflib.unified_diff(al[a-1:b],bl[c-1:d],fromfile=ap,tofile=bp,lineterm=''))
    row={'baseline':ap,'baseline_range':[a,b],'target':bp,'target_range':[c,d], 'baseline_sha256':hashlib.sha256((C/ap).read_bytes()).hexdigest(),'target_sha256':hashlib.sha256((C/bp).read_bytes()).hexdigest(),'diff':diff}
    rows.append(row)
    print(json.dumps({k:v for k,v in row.items() if k!='diff'},ensure_ascii=False))
    print('\n'.join(diff) if diff else 'EXACT RANGE TEXT MATCH')
(D/'geometry-range-differences.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
