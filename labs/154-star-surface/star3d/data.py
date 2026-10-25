"""Generate original data with separate public conditions and private truth."""
from pathlib import Path
import numpy as np
from PIL import Image
from .geometry import generate_object,identity
from .render import render_object,to_srgb,LIGHTS
from .io import write_json,load_json,digest,source_signature,confined

PROFILES={'diagnostic':{'train':8,'val':4,'test':4,'ood':4},
          'cpu':{'train':256,'val':64,'test':64,'ood':64},
          'gpu':{'train':2048,'val':256,'test':256,'ood':256}}

def near_duplicate(a,b):
    keys=['a','b','c','r','h'];scale=np.array([.10,.12,.08,.04,.02])
    # The discrete and star parameters must agree, as required by protocol v1.
    if any(a[k]!=b[k] for k in a if k not in keys):return False
    return np.linalg.norm(np.array([a[k]-b[k] for k in keys])/scale)<.02

def make_plan(profile):
    counts=PROFILES[profile];rng=np.random.default_rng(np.random.SeedSequence([271828,list(PROFILES).index(profile)]))
    seen={};rows=[]
    for split,count in counts.items():
        for i in range(count):
            domain=('thickness' if i<count//2 else 'star_size') if split=='ood' else None
            for _ in range(10000):
                obj=generate_object(rng,domain);oid=identity(obj)
                if oid not in seen and not any(prev['split']!=split and near_duplicate(obj,prev['parameters']) for prev in rows):break
            else:raise RuntimeError('Could not generate disjoint object')
            seen[oid]=True;rows.append({'object_id':oid,'split':split,'domain':domain or 'in_distribution','parameters':obj})
    return rows

def build(root,profile='diagnostic',size=64):
    root=Path(root)
    if root.exists():raise FileExistsError(root)
    if size!=64:raise ValueError('Protocol v1 uses 64px conditions; change protocol before changing size')
    root.mkdir(parents=True);rows=make_plan(profile);public=[]
    write_json(root/'truth/objects.json',{'objects':rows})
    angles=sorted(set([0,45]+list(range(0,360,60))))
    for i,row in enumerate(rows):
        oid=row['object_id'];truth=root/'truth'/oid;truth.mkdir(parents=True)
        renders={}
        for az in angles:
            data=render_object(row['parameters'],az,size=size);renders[az]=data
            np.savez_compressed(truth/f'view-{az}.npz',**data)
        conditions={}
        for az in [0,45]:
            high=render_object(row['parameters'],az,size=256)
            hdr=high['hdr'].reshape(2,64,4,64,4,3).mean((2,4))
            coverage=high['mask'].reshape(64,4,64,4).mean((1,3))
            conditions[az]={'hdr':hdr,'mask':coverage>=.5}
            np.savez_compressed(truth/f'condition-{az}.npz',hdr=hdr,coverage=coverage)
        for li in range(2):
            dest=root/'public'/oid/f'L{li}';dest.mkdir(parents=True)
            meta={'version':1,'size':size,'width':2.2,'light':LIGHTS[li].tolist()+[1.0],'views':[]}
            for vi,az in enumerate([0,45]):
                data=renders[az];hdr=conditions[az]['hdr'][li]
                png=np.round(to_srgb(hdr/(1+hdr))*255).astype('uint8')
                Image.fromarray(png).save(dest/f'image-{vi}.png')
                Image.fromarray(conditions[az]['mask'].astype('uint8')*255).save(dest/f'mask-{vi}.png')
                meta['views'].append({'image':f'image-{vi}.png','mask':f'mask-{vi}.png','camera':data['camera'].tolist()})
            write_json(dest/'input.json',meta)
        public.append({k:row[k] for k in ['object_id','split','domain']})
        print(f'generated {i+1}/{len(rows)} {row["split"]}',flush=True)
    files={p.relative_to(root).as_posix():digest(p) for p in sorted(root.rglob('*')) if p.is_file()}
    manifest={'version':1,'profile':profile,'size':size,'condition_source_resolution':256,'seed':271828,'counts':PROFILES[profile],
              'source_signature':source_signature(),'objects':public,'files':files,'complete_generation':True}
    write_json(root/'manifest.json',manifest)
    return manifest

def verify(root):
    root=Path(root);m=load_json(root/'manifest.json')
    for rel,sha in m['files'].items():
        if digest(confined(root,rel))!=sha:raise ValueError('Dataset hash mismatch: '+rel)
    if len({x['object_id'] for x in m['objects']})!=len(m['objects']):raise ValueError('Duplicate object')
    return m

