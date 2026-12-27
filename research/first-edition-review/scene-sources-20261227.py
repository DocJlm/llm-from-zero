"""Recompute every image position of Labs 154–155 from the recorded scene assets.
The supplied archives are data sources only. Import the renderer from the working source.
"""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import sys
import numpy as np
from PIL import Image

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PUBLIC=ROOT/'docs/public'
STARS='154-star-surface'
ROOM='155-doorway-world'
for name in [STARS,ROOM]:
    sys.path.insert(0,str(ROOT/'labs'/name))

from star3d_assets.gltf import load as load_star
from star3d_assets.spatial import TriangleIndex
from star3d_assets.assess import mesh_view
from star3d.render import EVAL_CAMERAS,EVAL_LIGHTS,to_srgb
from doorway_assets.reader import load as load_room
from doorway_assets.render import render_mesh, display


def sha(data):
    return sha256(data).hexdigest()


def read(file):
    return json.loads(file.read_bytes())


def pack(file):
    check=sha(file.read_bytes())
    assert check+'  '+file.relative_to(PUBLIC).as_posix() in (PUBLIC/'labs/archive-checksums.txt').read_text('utf8').splitlines()
    return check


class Inventory:
    def __init__(self,name):
        self.path=PUBLIC/'labs'/name
        self.local=ROOT/'labs'/name
        self.meta=read(self.path/'interactive/index.json')
        self.checks={}
        for line in (self.path/'SHA256SUMS.txt').read_text('utf8').splitlines():
            h,k=line.split('  ',1)
            if k.endswith('.png'):
                assert k not in self.checks
                self.checks[k]=h
        assert self.checks.keys()=={f.relative_to(self.path).as_posix() for f in self.path.rglob('*.png')}
        self.rows={}

    def check(self,link,array):
        path=PUBLIC/link.lstrip('/')
        rel=path.relative_to(self.path).as_posix()
        assert rel in self.checks and rel not in self.rows
        data=path.read_bytes()
        assert sha(data)==self.checks[rel] and array.dtype==np.uint8
        with Image.open(BytesIO(data))as pic:
            assert pic.mode=='RGB' and np.array_equal(np.asarray(pic),array),rel
        self.rows[rel]=sha(array.tobytes())
        return self.rows[rel]

    def report(self):
        assert self.rows.keys()==self.checks.keys()
        def signature(items):
            return sha(''.join(n+'\t'+items[n]+'\n' for n in sorted(items)).encode())
        return dict(count=len(self.rows),differentPixels=len(set(self.rows.values())),
                    files=signature(self.checks),decoded=signature(self.rows),
                    index=sha((self.path/'interactive/index.json').read_bytes()))


def star():
    lib=Inventory(STARS)
    meta=lib.meta
    assert meta['source_kind']=='analytic_exported_assets_not_model_predictions'
    assert [(v['azimuth'],v['elevation'])for v in meta['cameras']]==list(map(tuple,EVAL_CAMERAS))
    assert np.array_equal([r['direction']for r in meta['lights']],EVAL_LIGHTS)
    assert len(EVAL_CAMERAS)==10 and len(EVAL_LIGHTS)==4
    file=lib.path/'star-surface-workflow-v1.zip'
    digest=pack(file)
    report={}
    with ZipFile(file) as z:
        for mod in ['star3d_assets/gltf.py','star3d_assets/spatial.py','star3d_assets/assess.py','star3d/render.py']:
            assert z.read(STARS+'/'+mod)==(lib.local/mod).read_bytes()
        for v in meta['variants']:
            name=v['id']
            folder=STARS+'/results/asset-controls-v1/'+name+'/'
            prefix=folder+'L0/'
            source=z.read(prefix+'MANIFEST.json')
            assert (ROOT/'labs'/prefix/'MANIFEST.json').read_bytes()==source
            assert v['score']==json.loads(z.read(folder+'score.json'))
            assert v['score']['format_loaded'] and not v['score']['trained_model_quality_claim']
            with TemporaryDirectory(prefix='surface-source-')as tmp:
                stage=Path(tmp)
                (stage/'MANIFEST.json').write_bytes(source)
                table=json.loads(source)['files']
                for filename,h in table.items():
                    assert Path(filename).name==filename and filename not in ['.','..']
                    raw=z.read(prefix+filename)
                    assert sha(raw)==h
                    with (stage/filename).open('xb') as f:
                        f.write(raw)
                shape=load_star(stage/'asset.gltf')
            assert not stage.exists()
            tree=TriangleIndex(shape['vertices'],shape['faces'])
            for angles,links in zip(EVAL_CAMERAS,v['frames'],strict=True):
                frame=mesh_view(shape,tree,*angles)
                mask,values=frame['mask'],frame['values']
                colors={f'light-{j}':np.clip(to_srgb(h/(1+h)),0,1)for j,h in enumerate(frame['hdr'])}
                colors['albedo']=np.clip(to_srgb(values[:,:,:3]),0,1)
                for k,c in [('metal',3),('rough',4)]:
                    colors[k]=np.repeat(values[:,:,c:c+1],3,axis=2)
                colors['star']=np.where((values[:,:,5]>=.5)[...,None],np.array([1,.75,.15]),0)
                assert links.keys()==colors.keys()
                for key,a in colors.items():
                    pixels=np.rint(a*255).astype(np.uint8)
                    pixels[~mask]=[18,24,31]
                    lib.check(links[key],pixels)
            report[name]={'manifest':sha(source),'triangles':len(shape['faces']),'files':len(table)}
            print(name,len(lib.rows),flush=True)
    assert len(lib.rows)==400 and len(report)==5
    return dict(**lib.report(),archive=digest,variants=report,temporaryRemoved=True)


def room():
    lib=Inventory(ROOM)
    meta=lib.meta
    assert meta['layout_pairs']==1 and meta['size']==[96,64]
    cams=[c['id']for c in meta['views']]
    assert cams==['C0','C1']+[f'N{i:02d}'for i in range(12)]
    sources={r['asset']:r for r in read(lib.path/'asset-map.json')if r['asset'].endswith('.png')}
    assert len(sources)==126
    file=lib.path/'doorway-evaluation-v1.zip'
    digest=pack(file)
    with ZipFile(file)as z:
        prefix=ROOM+'/data-diagnostic-v1/'
        raw=z.read(prefix+'truth/index.json')
        assert raw==(ROOT/'labs'/prefix/'truth/index.json').read_bytes()
        labels=json.loads(raw)
        pair=sorted([k for k in labels['worlds']if k['split']=='test'],key=lambda k:k['branch'])
        assert len(pair)==2 and pair[0]['group']==pair[1]['group']
        for item,v in zip(pair,meta['truths'],strict=True):
            assert item['branch']==v['branch'] and item['world']==v['world']
            with np.load(BytesIO(z.read(prefix+item['target'])),allow_pickle=False)as arrays:
                data=arrays['rgb']
                for view in cams:
                    lib.check(v['frames'][view],data[labels['camera_ids'].index(view)])
    def truth(i,view):
        return lib.rows[f'interactive/images/truth{i}/{view}.png']
    assert truth(0,'C0')==truth(1,'C0') and truth(0,'C1')!=truth(1,'C1')
    file=lib.path/'doorway-assets-v1.zip'
    assets=pack(file)
    with ZipFile(file)as z:
        for m in ['doorway_assets/render.py','doorway_assets/reader.py','doorway_assets/spatial.py','doorway_world/cameras.py']:
            assert z.read(m)==(lib.local/m).read_bytes()
    controls=lib.local/'results/asset-controls-v1'
    counts=Counter()
    models={}
    for v in meta['variants']:
        key=v['id']
        block=controls/'assets'/key
        asset=load_room(block)
        renders=read(controls/'renders'/key/'renders.json')
        assert renders['scene_sha256']==sha((block/'scene.json').read_bytes())
        assert [r['id']for r in renders['views']]==cams
        is_model=v['source_kind']=='diagnostic_model'
        assert is_model==(key in ['M_dual0','M_dual1'])
        score=key+('-truth'+str(v['truth_branch'])if is_model else '')+'.json'
        assert v['score']==read(controls/'scores'/score)
        if is_model:
            pred=read(block/'scene.json')['model_prediction']
            assert pred['input_images']==2 and pred['kind']=='M'
            models[key]=dict(branch=pred['branch'],truth=v['truth_branch'],scene=renders['scene_sha256'])
        for view in renders['views']:
            name=view['id']
            i=labels['camera_ids'].index(name)
            assert np.array_equal(view['K'],labels['K']) and np.array_equal(view['c2w'],labels['c2w'][i])
            link=v['frames'][name]
            rel=link.removeprefix('/labs/'+ROOM+'/')
            source=sources.pop(rel)
            assert source['sha256']==lib.checks[rel]
            assert (ROOT/source['source']).read_bytes()==(lib.path/rel).read_bytes()
            pixels=display(render_mesh(asset['mesh'],view['K'],view['c2w'])['linear_rgb'])
            lib.check(link,pixels)
            counts[v['source_kind']]+=1
        print(key,len(lib.rows),flush=True)
    assert not sources and len(lib.rows)==154
    assert counts=={'analytic_control':98,'diagnostic_model':28}
    return dict(**lib.report(),evaluation=digest,assets=assets,truth=28,
                viewsBySource=counts,modelInputs=models)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    result=dict(stars=star(),doorway=room(),driver=sha(SELF.read_bytes()))
    raw=(json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
    path=SELF.with_suffix('.json')
    if sys.argv[1:]==['--save']:
        with path.open('xb')as f:
            f.write(raw)
    assert path.read_bytes()==raw
    print('verified',result['stars']['count']+result['doorway']['count'])
