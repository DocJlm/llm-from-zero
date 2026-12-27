"""Trace the 62 non-archive PNGs outside the conditional sampler and the two scene labs.
Render only into an isolated folder. This never starts training or downloads a dataset.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile
import json
import os
import subprocess
import sys
import numpy as np
from PIL import Image

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
WEB=ROOT/'docs/public'
WHEEL='matplotlib-3.11.1-cp313-cp313-win_amd64.whl'
WHEEL_SHA='68408341f2312836fbbdf6b3c78047f65b2d8752f5fd221c3e72d348f5b34f8b'
RUN='research/reading/'
CHECKED='research/first-edition-review/'
FONT=Path('C:/Windows/Fonts/msyh.ttc')


def digest(data):
    return sha256(data).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def pixels(path):
    with Image.open(path)as img:
        return np.asarray(img.convert('RGBA'))


def source_inventory():
    records=read(ROOT/'docs/.vitepress/media-packs.json')
    hits={h for values in records['archives'].values()for h in values}
    groups=defaultdict(Counter)
    extra={}
    for pic in sorted(WEB.rglob('*.png')):
        key=pic.relative_to(WEB).as_posix()
        lab=key.split('/')[1]
        if lab in ('cifar-chains','conditional-ddim'):
            group='diffusion'
        elif lab in ('154-star-surface','155-doorway-world'):
            group='scenes'
        elif lab.split('-')[0] in {'133','141','142','143','150','151','152','153'}:
            group='credited'
        else:
            group='other'
        h=digest(pic.read_bytes())
        groups[group]['positions']+=1
        groups[group]['directZipCopy']+=int(h in hits)
        if group=='other' and h not in hits:
            extra[key]=h
    assert sum(v['positions'] for v in groups.values())==1958 and len(extra)==62
    return groups,extra


def placement(folder,name,data):
    f=folder/name
    assert f.resolve().is_relative_to(folder)
    f.parent.mkdir(exist_ok=True,parents=True)
    with f.open('xb')as stream:
        stream.write(data)
    return f


def temp_wheel(folder,env):
    assert sys.platform=='win32' and sys.version_info[:2]==(3,13)
    with urlopen('https://pypi.org/pypi/matplotlib/3.11.1/json',timeout=30) as src:
        info=json.load(src)
    item,=[x for x in info['urls'] if x['filename']==WHEEL]
    assert item['digests']['sha256']==WHEEL_SHA and item['url'].startswith('https://files.pythonhosted.org/')
    with urlopen(item['url'],timeout=60) as src:
        raw=src.read(item['size']+1)
    assert digest(raw)==WHEEL_SHA and len(raw)==item['size']
    wheel=placement(folder,WHEEL,raw)
    subprocess.run([sys.executable,'-B','-m','pip','--disable-pip-version-check','install','--quiet',
        '--target',folder/'mpl','--no-index','--no-compile','--no-deps','--no-cache-dir',wheel],
        cwd=folder,env=env,check=True)
    env['PYTHONPATH']=str(folder/'mpl')
    check=subprocess.check_output([sys.executable,'-B','-c','import matplotlib;print(matplotlib.__version__)'],
                                  cwd=folder,env=env)
    assert check.strip()==b'3.11.1'
    return item['size']


def plot_inputs():
    basic=['labs/11-regularization/regularization.py','labs/12-torch-basics/torch_basics.py',
           'labs/13-modules-and-training/modules_training.py','labs/14-deepseek-mechanisms/mechanisms.py',
           'labs/15-batches-loss-optimization/batches_loss_optimization.py',
           'labs/16-validation-checkpoints/validation_checkpoints.py',
           'labs/39-pretraining-stability/outputs/cpu-two-backends-20260920/report.json',
           'labs/42-gemini-evaluation/results/reference-v3.json']
    basic+=[RUN+s+'/report.json' for s in ('torch-foundations-run-20260919','torch-checkpoints-run-20260919',
        'torch-modules-run-20260919','torch-optimization-run-20260919','deepseek-mechanisms-run-20260919',
        'mimo-v2-lab19-run','math-foundations-evaluation-run-20260919')]
    basic+=['labs/30-first-lm-training/outputs/formal-20260920/'+k for k in ('evaluation.csv','sha256.json')]
    basic+=['labs/41-architecture-scaling/runs/2026-09-20-cpu-v1/'+k for k in ('report.json','surface.csv')]
    for group in ('classification-multiclass','gradients','regularization'):
        name=RUN+'math-foundations-'+group+'-run-20260919'
        basic+=[name+'/'+p.name for p in sorted((ROOT/name).iterdir())if p.suffix in {'.csv','.json'}]
    return basic


def paint(folder):
    data={}
    env=dict(os.environ,MPLBACKEND='Agg',MPLCONFIGDIR=str(folder/'mpl-config'),PYTHONDONTWRITEBYTECODE='1',
             PYTHONUTF8='1',TEMP=str(folder),TMP=str(folder),PYTHONPATH='')
    data['wheelBytes']=temp_wheel(folder,env)
    data['font']=digest(FONT.read_bytes())
    data['wheelSHA256']=WHEEL_SHA
    args={'plot-evaluation-splits':[RUN+'math-foundations-evaluation-run-20260919/report.json'],
          'plot-regularization':[RUN+'math-foundations-regularization-run-20260919'],
          'plot-xor-representation':[RUN+'torch-foundations-run-20260919/report.json']}
    inputs={}
    for name in plot_inputs():
        raw=subprocess.check_output(['git','show','HEAD:'+name],cwd=ROOT) if not (ROOT/name).is_file() else (ROOT/name).read_bytes()
        placement(folder,name,raw)
        inputs[name]=digest(raw)
    data['inputs']=inputs
    out=folder/'docs/public/images'
    for g in ('math','training','architecture-scaling','claude','gemini','deepseek-v3','neural-networks','mimo'):
        (out/g).mkdir(exist_ok=True,parents=True)
    figures={}
    scripts={}
    failures=[]
    for program in sorted((ROOT/'research').glob('plot-*.py')):
        file=program.relative_to(ROOT)
        raw=program.read_bytes()
        scripts[file.as_posix()]=digest(raw)
        placement(folder,file,raw)
        runs=[args.get(program.stem,[])]
        if program.stem in ('plot-architecture-scaling','plot-gemini-evaluation'):
            runs.append(['--suffix=-v2'])
        for options in runs:
            proc=subprocess.run([sys.executable,'-B',file,*options],cwd=folder,env=env,capture_output=True)
            if proc.returncode:
                print(program.name,proc.stderr.decode('utf8','replace')[-400:],flush=True)
                failures.append(program.name)
                continue
            for png in sorted(out.rglob('*.png')):
                key=png.relative_to(folder/'docs/public').as_posix()
                if key in figures:
                    continue
                ref=WEB/key
                x,y=pixels(png),pixels(ref)
                match=np.array_equal(x,y)
                figures[key]=dict(script=file.as_posix(),exactPixels=match,sha256=digest(png.read_bytes()),
                    sameBytes=png.read_bytes()==ref.read_bytes(),dimensions=list(x.shape[:2]),
                    pixelsDifferent=int(np.any(x!=y,axis=-1).sum())if x.shape==y.shape else None)
            print(program.name,len(figures),flush=True)
    print('early plots',len(figures),'matching pixels',sum(r['exactPixels']for r in figures.values()),'errors',failures,flush=True)
    if failures:
        raise ValueError(failures)
    assert len(figures)==25
    data.update(figures=figures,programs=scripts)
    return data


def read_pack(name):
    table=(WEB/'labs/archive-checksums.txt').read_text('utf8').splitlines()
    (code,path),=[line.split('  ',1) for line in table if line.endswith('/'+name+'.zip')]
    assert digest((WEB/path).read_bytes())==code
    return ZipFile(WEB/path)


def first():
    folder=WEB/'labs/first-reconstruction'
    meta=read(folder/'lesson.json')
    result={}
    pack='first-stage-reconstruction'
    with read_pack(pack) as z:
        for split,item in meta.items():
            n=len(item['rows'])
            assert n%12==0
            for label,info in item['images'].items():
                if label=='input':
                    key='labs/109-latent-image-generation/results/materials-first-v1/'+split+'.npy'
                    images=np.load(BytesIO(z.read(pack+'/'+key)),allow_pickle=False)
                else:
                    route,mode=label.split('-')
                    key=CHECKED+f'part16-first-stage/evaluation/AR-{route}-101/{split}-{mode}.npz'
                    with np.load(BytesIO(z.read(pack+'/'+key)),allow_pickle=False)as cache:
                        x=cache['reconstruction']
                    images=np.rint(np.clip(x/2+.5,0,1).transpose(0,2,3,1)*255).astype(np.uint8)
                assert images.shape==(n,32,32,3) and images.dtype==np.uint8
                assert info['cols']==12 and [digest(a.tobytes())for a in images]==info['slot_sha256']
                path=folder/info['file']
                with Image.open(path)as source:
                    assert source.mode=='RGB'
                    unpacked=np.asarray(source).reshape(-1,32,12,32,3).transpose(0,2,1,3,4).reshape(n,32,32,3)
                assert np.array_equal(images,unpacked)
                result[path.relative_to(WEB).as_posix()]=dict(rows=n,source=key)
    assert len(result)==24 and sum(r['rows']for r in result.values())==3072
    return result


def details():
    result={}
    for row in read(ROOT/'research/resolution-lab-supplement-v1/report.json')['crops']:
        name=row['image_id']+('' if row['route']=='original' else '-'+row['route'])+'.png'
        source=WEB/'images/resolution'/name
        target=source.parent/Path(row['file']['path']).name
        assert digest(target.read_bytes())==row['file']['sha256']
        x,y,u,v=row['crop_bbox']
        assert np.array_equal(pixels(source)[y:v,x:u],pixels(target))
        result[target.relative_to(WEB).as_posix()]=dict(base=name,crop=[x,y,u,v])
    for row in read(ROOT/'labs/114-multimodal-evidence/results/bundle-v1/catalog.json')['views']:
        if row['view_id'] not in ('page-01-context','page-01-number'):
            continue
        step=row['transform']
        assert step['resample']=='NEAREST'
        source=WEB/'labs/114-evidence/page-01.png'
        target=source.parent/Path(row['path']).name
        assert digest(source.read_bytes())==row['source_sha256']
        assert digest(target.read_bytes())==row['identity']['sha256']
        x,y,u,v=step['crop']
        w,h=step['resize']
        ix=x+(np.arange(w)*2+1)*(u-x)//(2*w)
        iy=y+(np.arange(h)*2+1)*(v-y)//(2*h)
        l,t,r,b=step['pad']
        sub=pixels(source)[iy[:,None],ix[None,:],:3]
        observed=np.pad(sub,((t,b),(l,r),(0,0)),constant_values=255)
        assert np.array_equal(observed,pixels(target)[:,:,:3])
        assert digest(observed.tobytes())==row['identity']['decoded']['payload_sha256']
        result[target.relative_to(WEB).as_posix()]=dict(base=source.name,**step)
    assert len(result)==10
    return result


def denoising(folder):
    import importlib
    import matplotlib
    assert matplotlib.__version__=='3.10.8'
    tool=importlib.import_module('part16-denoising-media')
    traces={}
    for task,pack in [('B1','denoising-points'),('B2','denoising-stripes')]:
        with read_pack(pack)as z:
            for seed in (101,202,303):
                rel=f'train/B01-{task}-{seed}/trace.jsonl'
                raw=z.read(pack+'/'+CHECKED+'part16-denoising-record/'+rel)
                assert len(raw.splitlines())%100==0
                placement(folder,rel,raw)
                traces[rel]=dict(steps=len(raw.splitlines()),sha256=digest(raw))
    tool.curves(folder,folder,['B1','B2'])
    plots={}
    for t in ['B1','B2']:
        name=t+'-training.png'
        target=WEB/'labs/learned-denoising'/name
        other=folder/name
        plots[target.relative_to(WEB).as_posix()]=dict(exactPixels=np.array_equal(pixels(target),pixels(other)),
                                                       sameBytes=target.read_bytes()==other.read_bytes(),sha256=digest(other.read_bytes()))
    return dict(traces=traces,plots=plots,program=digest(Path(tool.__file__).read_bytes()))


def legacy(plots):
    # Unversioned PNGs are historical. Compare their saved bytes first, then the current programs' pixels.
    expected={'images/architecture-scaling/fixed-compute.png':('architecture-scaling','course/09-modern-architectures/scaling-laws'),
              'images/gemini/routing.png':('gemini-evaluation','papers/gemini-1')}
    assert {k for k,v in plots.items() if not v['exactPixels']}==expected.keys()
    records={}
    for old,(kind,article) in expected.items():
        new=old[:-4]+'-v2.png'
        assert plots[new]['exactPixels'] and plots[old]['sha256']==plots[new]['sha256']
        text=(ROOT/'docs/zh-cn'/(article+'.md')).read_text('utf8')
        assert '](/'+new[:-4]+'.svg)' in text
        assert '](/'+old[:-4]+'.svg)' not in text
        output={}
        for suffix in ('','-v2'):
            source=ROOT/'research'/(kind+'-plot-provenance'+suffix+'.json')
            report=read(source)
            known={k['path']:k['sha256'] for k in report['outputs']}
            for ext in ('png','svg'):
                name='docs/public/'+old[:-4]+suffix+'.'+ext
                assert digest((ROOT/name).read_bytes())==known[name]
                output[name]=known[name]
            if kind=='architecture-scaling':
                for row in report['sources']:
                    assert digest((ROOT/row['path']).read_bytes())==row['sha256']
                assert (digest((ROOT/plots[old]['script']).read_bytes())==report['script_sha256'])==bool(suffix)
            else:
                assert digest((ROOT/report['source']).read_bytes())==report['sha256']
        records[old]=dict(article=article,displayed=new[:-4]+'.svg',known=output)
    return records


def main():
    groups,extra=source_inventory()
    art='images/foundations/training-and-inference-v1.png'
    note=ROOT/'research/illustrations-training-inference-review.md'
    assert extra[art].upper() in note.read_text('utf8')
    assert (WEB/art).stat().st_size==1517495
    assert pixels(WEB/art).shape==(1024,1536,4)
    result=dict(inventory=groups,targets=extra,illustration=art,illustrationNote=digest(note.read_bytes()),
        prompt=digest((ROOT/'research/illustrations-training-inference-prompt.txt').read_bytes()),
        program=digest(SELF.read_bytes()),atlases=first(),crops=details())
    with TemporaryDirectory(prefix='plot-review-')as folder:
        tmp=Path(folder)
        os.environ['MPLCONFIGDIR']=str(tmp/'local')
        result['curves']=denoising(tmp)
        result['early']=paint(tmp)
    assert not tmp.exists()
    result['released']=True
    plots=result['curves']['plots'] | result['early']['figures']
    assert len(plots)==27
    result['legacy']=legacy(plots)
    assert {art,*plots,*result['atlases'],*result['crops']}==extra.keys()
    print('plots',len(plots),'match',sum(v['exactPixels']for v in plots.values()))
    raw=(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
    out=SELF.with_suffix('.json')
    if sys.argv[1:]==['--save']:
        with out.open('xb')as f:
            f.write(raw)
    assert out.read_bytes()==raw
    print('covered',len(extra),digest(raw))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    main()
