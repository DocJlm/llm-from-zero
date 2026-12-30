"""Match the reader's three ZIPs to displayed images without extracting or loading a checkpoint.
Requires NumPy and Pillow. The 2054 panel uses one original array via the local Git object store.
"""
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import subprocess
from zipfile import ZipFile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT/'docs/public'
CACHE = ROOT/'docs/.vitepress'
REVIEW = 'research/first-edition-review/'
C = REVIEW+'part16-c-native/'
D = REVIEW+'part16-conditional-diffusion/'
MODEL = '267b167dc01f0e4e61923ea244e8b988f84deb80'
LAB = 'labs/109-latent-image-generation/results/materials-first-v1/'
NAMES = ['cifar-native-sampling', 'conditional-ddim', 'ddim-step-pairs']


def sha(raw):
    return sha256(raw).hexdigest()


def lines(raw):
    return [json.loads(line) for line in raw.splitlines()]


def load(raw):
    return np.load(BytesIO(raw), allow_pickle=False)


def rgb(raw):
    with Image.open(BytesIO(raw)) as im:
        assert im.format == 'PNG' and im.mode == 'RGB'
        return np.asarray(im)


def read_input(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        rel = path.relative_to(ROOT).as_posix()
        # A tracked file deliberately excluded in the author's sparse checkout.
        # Never substitute another version for a deleted or modified working file.
        if not (ROOT/'.git').exists() or path.is_symlink():
            raise
        marker = subprocess.check_output(['git','ls-files','-t','-z','--',rel],cwd=ROOT)
        if marker != ('S '+rel+'\0').encode():
            raise
        return subprocess.check_output(['git','cat-file','blob',':'+rel],cwd=ROOT)


def pack(name, stack):
    folder = NAMES[1] if name == NAMES[2] else name
    path = WEB/'labs'/folder/(name+'.zip')
    raw = read_input(path)
    digest = sha(raw)
    assert digest+'  '+path.relative_to(WEB).as_posix() in (WEB/'labs/archive-checksums.txt').read_text('utf8').splitlines()
    z = stack.enter_context(ZipFile(BytesIO(raw)))
    assert len(z.namelist()) == len(set(z.namelist()))
    assert all(k.startswith(name+'/') for k in z.namelist())
    return z, digest


def asset(index, subdir, name):
    key = 'labs/'+subdir+'/'+name
    raw = (WEB/key).read_bytes()
    assert key not in index
    index[key] = sha(raw)
    return raw


def cifar(z, index):
    def get(name):
        return z.read(NAMES[0]+'/'+name)
    links = json.loads(get(REVIEW+'part16-c-inputs.json'))
    weights, = [r for r in links if r['file'].endswith('.safetensors')]
    assert '/google/ddpm-cifar10-32/resolve/'+MODEL+'/' in weights['url']
    lesson = json.loads(get(C+'lesson.json'))
    routes = {}
    for route, count in [('ddpm1000',1000), ('ddim100',100), ('ddim50',50)]:
        job = C+'samples/C02-'+route+'/'
        plan = json.loads(get(job+'plan.json'))
        assert plan['weights'] == weights['sha256']
        times = list(range(999, -1, -(1000//count)))
        dest = times[1:]+[-1]
        selected = [999,799,599,399,199,times[-1]]
        for i in range(4):
            folder = job+f'slot-{i:02}/'
            info = lesson['routes'][route][i]
            report = json.loads(get(folder+'report.json'))
            trace = json.loads(get(folder+'trace.json'))
            assert [r['t'] for r in trace] == times and [r['target'] for r in trace] == dest
            assert info['slot'] == report['slot'] == i and info['seed'] == report['seed'] == 119000000+i
            assert info['times'] == selected and report['model_calls'] == count
            for k in ('states.npz','image.png','trace.json'):
                assert report['files'][k] == sha(get(folder+k))
            with load(get(folder+'states.npz')) as arrays:
                keys = {'final'} | {f'{field}_{t}' for field in ('state','clean') for t in selected}
                assert set(info['frames']) == keys
                for field in sorted(keys):
                    x = arrays[field]
                    assert x.shape == (1,3,32,32) and x.dtype == np.float32 and np.isfinite(x).all()
                    if field.startswith('state_'):
                        t = int(field[6:])
                        expected = report['initial_sha256'] if t == 999 else trace[dest.index(t)]['state_sha256']
                        assert sha(x.tobytes()) == expected
                    meta = info['frames'][field]
                    assert meta['file'] == f'{route}-{i}-{field}.png'
                    shown = asset(index,'cifar-chains',meta['file'])
                    # Lab108 clips and rounds in the saved single precision.
                    generated = np.rint(np.clip(x[0]/2+.5,0,1).transpose(1,2,0)*255).astype(np.uint8)
                    assert meta['pixel_sha256'] == sha(generated.tobytes())
                    assert np.array_equal(rgb(shown), generated)
                    if field == 'final':
                        assert np.array_equal(x,arrays[f'clean_{times[-1]}'])
                        assert np.array_equal(rgb(get(folder+'image.png')),generated)
                        assert report['raw_sha256'] == sha(x.tobytes())
        routes[route] = selected
    return routes


def batch_scores(images, library, radius):
    """Use all 384 distances. Preserve the stable tie order and the original threshold."""
    rows = []
    for x in images:
        distances = np.sqrt(np.mean((library-x)**2, axis=(1,2,3)))
        first, second = np.argsort(distances, kind='stable')[:2]
        a,b = float(distances[first]),float(distances[second])
        verdict = 'tie' if b-a <= 1e-12 else 'in' if a <= radius else 'out'
        rows.append((int(first),a,int(second),b,verdict))
    return rows


def compact(record):
    i,a,j,b,result = record
    # Rounded numbers are for reading only. Never infer a cutoff or tie from them.
    return [i,round(a,9),j,round(b,9),result]


def full_record(record, row, meta, requested):
    i,a,_,b,result = record
    assert row['requested'] == requested and row['completed'] and row['finite'] and row['bounded']
    assert row['nearest'] == meta[i]['id'] and row['variant'] == i%16
    assert row['tied'] == (result=='tie') and row['accepted'] == (result=='in')
    assert row['matched'] == (result=='in' and meta[i]['condition_id']==requested)
    assert abs(row['distance']-a) <= 1e-12 and abs(row['runner_up']-b) <= 1e-12


def check_job(z, stem, job, info, conditions, radius):
    folder = stem+'/'+D+'samples/'+job+'/'
    plan = z.read(folder+'plan.json')
    report = json.loads(z.read(folder+'report.json'))
    assert report['plan_sha256'] == sha(plan) and report['job']==job
    assert report['status']=='complete' and report['planned']==report['completed']==3072
    spec=json.loads(plan)
    assert spec['radius']==radius and spec['job']['id']==job
    meta=spec['job']
    key = 'Z-'+meta['route'] if meta['group']=='Z' else (
        f"S-{meta['route']}-101-n{meta['steps']}-s{meta['cfg_scale']}-r{meta['sampling_seed']}")
    assert key == job and meta['seed']==101 and meta['slots']==3072
    details=[meta[k]for k in ('route','steps','cfg_scale','sampling_seed')]
    if info:
        assert info['settings']==details
    records=[]
    for i,cid in enumerate(conditions):
        prefix=folder+cid+'/'
        receipt=json.loads(z.read(prefix+'receipt.json'))
        raw=z.read(prefix+'slots.jsonl')
        assert receipt['files']['slots.jsonl']==sha(raw) and receipt['condition']==i and receipt['requested']==cid
        rows=lines(raw)
        assert [row['slot'] for row in rows]==list(range(128*i,128*(i+1)))
        assert all(row['requested']==cid for row in rows)
        records.append((raw,receipt,rows[:4]))
    return details, records


def check_tile(canvas, xy, pixels):
    x,y=xy
    assert np.array_equal(canvas[y:y+160,x:x+160], np.repeat(np.repeat(pixels,5,0),5,1))


def panels(get, other, index, library, refs, radius):
    # These two teaching figures are also copied byte-for-byte into their own ZIPs.
    for slot,fetch in [(2054,get),(2210,other)]:
        file = f'slot-{slot}.png'
        assert asset(index,'conditional-ddim',file)==fetch('docs/public/labs/conditional-ddim/'+file)
    folder = D+'samples/S-VQ-101-n16-s1-r11/c2s0p0/'
    receipt = json.loads(get(folder+'receipt.json'))
    row = lines(get(folder+'slots.jsonl'))[6]
    assert row['slot']==2054 and row['accepted'] and not row['matched']
    raw = subprocess.check_output(['git','show','HEAD:'+folder+'outputs.npz'],cwd=ROOT)
    assert sha(raw)==receipt['files']['outputs.npz']
    with load(raw) as a:
        x=a['image'][6].transpose(1,2,0).astype(np.float64)/2+.5
    full_record(batch_scores([x],library/255,radius)[0],row,refs,'c2s0p0')
    positions={r['id']:r['library_row'] for r in refs}
    canvas=rgb(get('docs/public/labs/conditional-ddim/slot-2054.png'))
    for i,tile in enumerate([library[positions['B/c2s0p0/v06']],np.rint(x*255).astype(np.uint8),library[positions[row['nearest']]]]):
        check_tile(canvas,(28+i*212,43),tile)
    meta=json.loads(other(D+'step-example.json'))
    assert meta['slot']==2210 and meta['radius']==radius and meta['steps']==[16,64]
    with load(other(D+'step-example.npz')) as a:
        ref=a['reference_uint8']
        assert np.array_equal(ref,library[positions[meta['reference']]])
        images=a['images_chw'].transpose(0,2,3,1).astype(np.float64)/2+.5
    canvas=rgb(other('docs/public/labs/conditional-ddim/slot-2210.png'))
    check_tile(canvas,(19,36),ref)
    colors=np.array([[245,245,244],[207,219,232],[125,170,198],[56,112,157],[15,56,98]],np.uint8)
    for i,(steps,x) in enumerate(zip(meta['steps'],images,strict=True)):
        f=D+f'samples/S-VQ-101-n{steps}-s1-r22/c2s0p1/slots.jsonl'
        r=lines(other(f))[2210%128]
        assert r==meta['scored_rows'][i] and r['slot']==2210
        full_record(batch_scores([x],library/255,radius)[0],r,refs,'c2s0p1')
        error=np.sqrt(np.mean((x-ref/255)**2,axis=2))
        check_tile(canvas,(228+i*207,36),np.rint(x*255).astype(np.uint8))
        check_tile(canvas,(228+i*207,252),colors[np.digitize(error,[.01,.025,.05,.1])])
    return dict(slot2054=sha(raw),slot2210=sha(other(D+'step-example.npz')),tiles=8)


def galleries(bundles,index):
    def get(f):
        return bundles[1].read(NAMES[1]+'/'+f)
    def other(f):
        return bundles[2].read(NAMES[2]+'/'+f)
    images=load(get(LAB+'evaluation-library.npy'))
    refs=lines(get(LAB+'evaluation-library.jsonl'))
    radius=json.loads(get(LAB+'scorer-contract.json'))['acceptance_radius']
    assert images.shape==(384,32,32,3) and images.dtype==np.uint8 and len(refs)==384
    example=panels(get,other,index,images,refs,radius)
    for i,(picture,ref) in enumerate(zip(images,refs,strict=True)):
        assert ref['library_row']==i and ref['variant']==i%16
        assert ref['id']==f"B/{refs[i//16*16]['condition_id']}/v{i%16:02}"
        assert ref['pixel_sha256']==sha(picture.tobytes())
    base='docs/public/labs/conditional-ddim/'
    lesson=json.loads(get(base+'lesson.json'))
    steps=json.loads(other(base+'steps.json'))
    assert lesson['radius']==radius and steps['conditions']==lesson['conditions']
    assert get(base+'lesson.json')==read_input(ROOT/base/'lesson.json')
    assert other(base+'steps.json')==read_input(ROOT/base/'steps.json')
    conditions=[c['id']for c in lesson['conditions']]
    assert conditions==[row['condition_id']for row in refs[::16]]
    assert len(set(conditions))==24
    for i,cid in enumerate(conditions):
        ref=images[i*16:i*16+4].transpose(1,0,2,3).reshape(32,128,3)
        assert sha(ref.tobytes())==lesson['conditions'][i]['target_sha256']
        assert np.array_equal(rgb(asset(index,'conditional-ddim',cid+'-target.png')),ref)
    cells={v['job']:v['cells'] for route in lesson['routes'].values() for v in route.values()}
    pairs={job for p in steps['pairs'] for job in p['jobs']}
    assert len(cells)==24 and len(pairs)==32 and len(pairs.intersection(cells))==20
    jobs={}
    rows={}
    count=Counter()
    hashes={}
    library=images.astype(np.float64)/255
    for number,expected in [(1,set(cells)),(2,pairs)]:
        z=bundles[number]
        prefix=NAMES[number]+'/'+D+'sample-galleries/'
        assert sorted(k[len(prefix):]for k in z.namelist()if k.startswith(prefix))==sorted(k+'.npz'for k in expected)
        for job in sorted(expected):
            raw=z.read(prefix+job+'.npz')
            settings, shards=check_job(z,NAMES[number],job,jobs.get(job),conditions,radius)
            # Compare both indexing and values when a run appears in both downloads.
            identity=[sha(raw)]+[sha(s[0])for s in shards]
            if job in jobs:
                assert hashes[job]==identity
                jobs[job]['archives'].append(number)
                continue
            hashes[job]=identity
            jobs[job]=dict(settings=settings,archives=[number])
            rows[job]=[]
            with load(raw) as arrays:
                assert set(arrays.files)=={'first_four'}
                four=arrays['first_four']
            assert four.shape==(24,4,3,32,32) and four.dtype==np.float32
            assert np.isfinite(four).all() and four.min()>=-1 and four.max()<=1
            for i,cid in enumerate(conditions):
                name=job+'-'+cid+'.png'
                shown=rgb(asset(index,'conditional-ddim',name))
                assert shown.shape==(32,128,3)
                decoded=shown.reshape(32,4,32,3).transpose(1,0,2,3)
                x=four[i].transpose(0,2,3,1).astype(np.float64)/2+.5
                assert np.array_equal(decoded,np.rint(x*255).astype(np.uint8)),name
                if job in cells:
                    assert sha(shown.tobytes())==cells[job][cid]['strip_sha256']
                before=batch_scores(x,library,radius)
                after=batch_scores(decoded.astype(np.float64)/255,library,radius)
                for a,b,row in zip(before,after,shards[i][2],strict=True):
                    full_record(a,row,refs,cid)
                    count['slots']+=1
                    count['distanceChanged']+=int(abs(a[1]-b[1])>1e-12)
                    count['firstChanged']+=int(a[0]!=b[0])
                    count['bothUniqueChanged']+=int(a[0]!=b[0] and 'tie' not in (a[-1],b[-1]))
                    count['tiesBefore']+=int(a[-1]=='tie')
                    count['tiesAfter']+=int(b[-1]=='tie')
                    count['acceptedBefore']+=int(a[-1]=='in')
                    count['acceptedAfter']+=int(b[-1]=='in')
                    count['acceptanceChanged']+=int((a[-1]=='in')!=(b[-1]=='in'))
                    count['matchedBefore']+=int(a[-1]=='in' and a[0]//16==i)
                    count['matchedAfter']+=int(b[-1]=='in' and b[0]//16==i)
                    rows[job].append([compact(a),compact(b)])
            print(job, count['slots'],flush=True)
    assert len(jobs)==36 and count['slots']==3456
    return jobs,rows,lesson['conditions'],radius,example,count


def run():
    index={}
    with ExitStack() as stack:
        bundles,checks=zip(*(pack(n,stack) for n in NAMES))
        routes=cifar(bundles[0],index)
        jobs,rows,conditions,radius,example,count=galleries(bundles,index)
    names={p.relative_to(WEB).as_posix() for k in ('cifar-chains','conditional-ddim')
           for p in (WEB/'labs'/k).rglob('*.png')}
    assert names==set(index) and len(names)==1046
    inventory=sha(''.join(f'{k}\t{index[k]}\n'for k in sorted(index)).encode())
    details=('\n'.join(['{',',\n'.join('  '+json.dumps(key)+': '+json.dumps(value,separators=(',',':'))
              for key,value in sorted(rows.items())),'}'])+'\n').encode()
    summary=dict(archives=[dict(name=n+'.zip',sha256=h)for n,h in zip(NAMES,checks,strict=True)],
                 inventory=inventory,scores=sha(details),radius=radius,counts=dict(count),
                 conditions=[dict(id=c['id'],label=c['label'])for c in conditions],
                 jobs=jobs,chains=routes)
    proof=dict(archives=summary['archives'],inventory=inventory,scores=sha(details),weightsRevision=MODEL,
               slots=count,panels=example,positions=len(names),distinct=len(set(index.values())),
               templates=384,composites=2,chains=156,targets=24,galleries=864,
               example514=rows['S-KL-101-n16-s1-r11'][18])
    pretty=lambda obj:(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    return [(CACHE/'diffusion-images.json',pretty(summary)),(CACHE/'diffusion-scores.json',details),
            (ROOT/REVIEW/'diffusion-pixels-20261227.json',pretty(proof))]


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser=ArgumentParser()
    parser.add_argument('--write',action='store_true')
    write=parser.parse_args().write
    outputs=run()
    for path,raw in outputs:
        if write:
            path.write_bytes(raw)
        assert path.read_bytes()==raw,path
        print(path.name,len(raw),sha(raw))
    print(json.loads(outputs[-1][1])['slots'])
