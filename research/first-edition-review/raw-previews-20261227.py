"""Check the exported Lab107, Lab108 and Lab112 arrays without training or retaining untracked copies."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys

import numpy as np

SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
WEB = ROOT / 'docs/public'
PIN = 'acaf644ff4881656742969a9199bcdd0cc838836'
LAB = WEB / 'labs'
REVIEW = 'research/first-edition-review/'
CHECKS = {k: h for h, k in [line.split('  ', 1) for line in (LAB/'archive-checksums.txt').read_text('utf8').splitlines()]}


def sha(raw):
    return sha256(raw).hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def bundle(name):
    key = 'labs/' + name + '/' + name + '.zip'
    raw = (WEB / key).read_bytes()
    assert sha(raw) == CHECKS[key]
    return ZipFile(BytesIO(raw))


def denoising():
    folder = LAB/'learned-denoising'
    records = load(folder/'media.json')
    index = {r['id']: r for r in records}
    assert len(index) == len(records) == 38
    checked = {}
    for name, kind, shape in [('denoising-points', 'B1', (2048, 2)), ('denoising-stripes', 'B2', (960, 1, 16, 16))]:
        with bundle(name) as z:
            paths = [p for p in z.namelist() if p.endswith('/samples.npz')]
            assert len(paths) == 19
            for path in paths:
                job = path.split('/')[-2]
                assert kind in job and job not in checked
                entry = index[job]
                raw = z.read(path)
                with np.load(BytesIO(raw), allow_pickle=False) as values:
                    data = values['x0']
                    assert data.shape == shape and data.dtype == np.dtype('<f4')
                    limit = shape[0] if kind == 'B1' else 64
                    view = data[:limit]
                    file = (folder/(job+'.f32')).read_bytes()
                    assert file == view.tobytes(order='C') and sha(file) == entry['sha256']
                    assert len(file) == entry['bytes'] == view.size*4 and entry['slots'] == limit
                    note = dict(source=sha(raw), exported=sha(file), stored=len(data), shown=limit)
                    if kind == 'B1':
                        note['notFinite'] = int((~np.isfinite(view).all(1)).sum())
                        mask = ~np.isfinite(view).all(1) | (np.abs(view)>1.65).any(1)
                        note['outside'] = int(mask.sum())
                        assert note['outside'] == entry['outside_display']
                    else:
                        details = (folder/(job+'.json')).read_bytes()
                        assert sha(details) == entry['details_sha256']
                        keys = ('assignment','best_template','amplitude','rmse','margin','nearest_train_row','nearest_train_rmse')
                        rows = [{k: values[k][i].item() if np.isfinite(values[k][i]) else None for k in keys} for i in range(limit)]
                        assert rows == json.loads(details)
                        picture = (folder/(job+'.png')).read_bytes()
                        assert picture == z.read(path.removesuffix('samples.npz')+'first-64.png')
                        note.update(rows=sha(details), picture=sha(picture))
                    checked[job] = note
    assert set(checked)=={f.stem for f in folder.glob('*.f32')}
    return dict(jobs=checked, points=sum(v['shown'] for v in checked.values() if 'outside' in v),
                outside=sum(v.get('outside',0) for v in checked.values()),
                stripes=sum(v['shown'] for v in checked.values() if 'rows' in v))


def video():
    media = import_module('part16-video-media')
    folder = LAB / 'video-selection'
    description = load(folder/'media.json')
    original = ROOT/'labs/107-video-time-evidence/results/media-first-v1/B01.mkv'
    with bundle('video-time-evidence') as z:
        assert original.read_bytes() == z.read('video-time-evidence/'+original.relative_to(ROOT).as_posix())
    assert sha(original.read_bytes()) == description['source']
    with TemporaryDirectory(prefix='frame-check-') as tmp:
        dest = Path(tmp)/'rendered'
        media.main(dest)
        receipt = load(dest/'media.json')
        assert description == receipt
        for record in description['images'].values():
            assert (dest/record['file']).read_bytes() == (folder/record['file']).read_bytes()
        preview = folder/'B01-preview.mp4'
        assert preview.read_bytes()==(dest/preview.name).read_bytes()
        streams = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',preview]))['streams']
        only, = streams
        assert only['codec_type']=='video' and only['codec_name']=='h264'
        assert int(only['nb_frames']) == len(receipt['preview']['pts_ms']) == 13
    assert not dest.exists()
    return dict(source=description['source'], preview=description['preview'], images=len(description['images']),
                tool=sha(Path(media.__file__).read_bytes()), audioStreams=0, temporaryRemoved=True)

def motion():
    folder = LAB/'video-motion'
    source = ROOT/'labs/112-video-generation'
    sys.path.insert(0, str(source))
    reader = import_module('b_read_motion')
    index = load(folder/'index.json')
    results = reader.check()
    assert len(results) == len(index['clips']) == 144
    assert {p.stem for p in folder.glob('*.rgb')} == set(results) | set(index['targets'])
    prefix = REVIEW+'part16-lab112/'
    with bundle('video-motion') as ready:
        def member(name):
            return ready.read('video-motion/'+name)
        assert member('docs/public/labs/video-motion/index.json')==(folder/'index.json').read_bytes()
        for filename in ('b_read_motion.py','b_read_splits.py','results/b-data-family-v2/clips.jsonl'):
            assert member('labs/112-video-generation/'+filename)==(source/filename).read_bytes()
        for k in set(results) | set(index['targets']):
            assert member('docs/public/labs/video-motion/'+k+'.rgb')==(folder/(k+'.rgb')).read_bytes()
        selection = member(prefix+'selection-v1/selection.json')
        assert sha(selection)==json.loads(member(prefix+'selection-v1/COMMITTED.json'))['selection']
        checkpoints = json.loads(selection)['choices']
        assert index['choices']=={k:v['step'] for k,v in checkpoints.items()}
        for name, rec in checkpoints.items():
            key = prefix+'training-v1/'+name+'/step-%06d.pt'%rec['step']
            assert sha(member(key))==rec['checkpoint']

    # The archived generation logs and arrays are sparse. Read only the twelve
    # relevant groups from the author revision, without writing them to disk.
    groups, seen = {}, set()
    with subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as git:
        def fetch(path):
            git.stdin.write((PIN+':'+prefix+path+'\n').encode())
            git.stdin.flush()
            oid, kind, size = git.stdout.readline().split()
            assert kind==b'blob' and 0<int(size)<512*1024**2
            raw=git.stdout.read(int(size))
            assert len(raw)==int(size) and git.stdout.read(1)==b'\n'
            return raw

        assert fetch('selection-v1/selection.json') == selection
        for name, rec in checkpoints.items():
            for split in ['test','test_speed_ood']:
                location='held-v1/'+name+'/'+split+'--joint/'
                report=fetch(location+'report.json')
                assert sha(report)==json.loads(fetch(location+'COMMITTED.json'))['report']
                info=json.loads(report)
                log=fetch(location+'records.jsonl')
                archive=fetch(location+'clips.zip')
                assert info['log']==sha(log) and info['archive']==sha(archive)
                assert info['selection']==sha(selection) and info['checkpoint']==rec['checkpoint']
                keys=[]
                with ZipFile(BytesIO(archive)) as frames:
                    for line in log.splitlines():
                        record=json.loads(line)
                        if record['id'] not in index['targets']:
                            continue
                        assert record['split']==split and record['mode']=='joint' and record['status']=='ok'
                        assert record['run']==name and record['step']==rec['step']
                        key=name+'-'+str(record['seed'])+'-'+record['id']
                        assert key not in seen
                        keys.append(key)
                        seen.add(key)
                        entry=index['clips'][key]
                        raw=frames.read(record['file'])
                        assert sha(raw)==record['sha256']==entry['npy_sha256']
                        array=np.load(BytesIO(raw),allow_pickle=False)
                        assert array.dtype==np.uint8 and array.shape==(9,64,64,3)
                        assert array.tobytes()==(folder/(key+'.rgb')).read_bytes()
                        assert results[key]['success']==record['metrics']['task_success']
                        assert entry['frames']==[{k:f[k] for k in ('area','box','valid')}
                                                for f in record['metrics']['frame_details']]
                assert len(keys)==(16 if split=='test' else 8)
                groups[location]=dict(archive=info['archive'],rows=info['log'],verified=len(keys))
        git.stdin.close()
        assert git.wait()==0
    assert seen==set(results)
    areas=[f['area'] for item in results.values() for f in item['frames']]
    assert len(areas)==1152 and min(areas)==1 and max(areas)==15
    return dict(groups=groups,firstFrames=len(results),targets=len(index['targets']),
                minArea=min(areas),maxArea=max(areas),meetArea=sum(30<=x<=90 for x in areas),
                index=sha((folder/'index.json').read_bytes()), checkedFrames=8*len(results),
                valid=sum(x['valid'] for x in results.values()),success=sum(x['success'] for x in results.values()),
                reader=sha(Path(reader.__file__).read_bytes()))


def run():
    numbers=Counter(p.suffix for p in WEB.rglob('*') if p.suffix in {'.mp4','.f32','.rgb'})
    assert numbers=={'.mp4':1,'.f32':38,'.rgb':150}
    relevant=['denoising-points','denoising-stripes','video-motion','video-time-evidence']
    archives={k:CHECKS['labs/'+k+'/'+k+'.zip'] for k in relevant}
    result=dict(commit=PIN,files=dict(numbers),archives=archives,video=video(),denoising=denoising(),motion=motion())
    body=result['motion']
    print('Checked',dict(numbers),'valid',body['valid'],'success',body['success'])
    out=SELF.with_suffix('.json')
    # Preserve the scope of earlier checks when adding new metrics to the draft.
    assert result['denoising']['points']==38912 and result['denoising']['outside']==11350
    assert result['denoising']['stripes']==1216 and result['motion']['valid']==0
    if not out.exists():
        out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    assert load(out)==result


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    run()
