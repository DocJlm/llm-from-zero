from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/16-multimodal/video-generation.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from tempfile import TemporaryDirectory
from part16_public import public_files
import subprocess,sys,shlex
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='e8175985c67ca3e3d21d4577dc2f1d34c0fe4342'
packages=['docs/public/labs/seed-video/seed-video-v1.zip','docs/public/labs/video-motion/video-motion.zip']
def get(i):
 p=packages[i]
 b=git(pin,p)
 assert sha(b)+'  '+p[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
 return ZipFile(BytesIO(b))

lab='labs/112-video-generation/'
public='docs/public/labs/video-motion/'
f=HERE/'part16-motion-replay-20261230.json'
cpu=read(f)
assert cpu['pin']==pin and cpu['driver']==digest(f.with_suffix('.py')) and cpu['released']
assert cpu['clips']==144 and cpu['model_calls']==4608 and not cpu['training_updates']
cases=read(ROOT/'docs/.vitepress/theme/data/video-generation-examples.json')
for v in cases['sources']:
    assert digest(ROOT/v['path'])==v['sha256'] and (ROOT/v['path']).stat().st_size==v['bytes']
archives=[]
assets={k:v for k,v in cpu['inputs'].items() if k.startswith(public)}
assert len(assets)==151
for k,b in public_files(pin,assets):assert assets[k]==sha(b)
blocks=re.findall('^'+chr(96)*3+r'powershell\n(.*?)\n'+chr(96)*3,page,re.S|re.M)
assert len(blocks)==3
assert blocks==['python -X utf8 '+lab+'a_mechanisms.py --output '+lab+'results/my-a-run',
                'python -B -S -X utf8 '+lab+'b_read_splits.py\npython -B -S -X utf8 '+lab+'b_read_motion.py',
                'python -B run.py --out outputs/my-run\npython -B verify_saved.py outputs/my-run']
def launch(cmd):
    return subprocess.check_output([sys.executable,'-B','-S','-X','utf8',*shlex.split(cmd)[1:]],cwd=work,timeout=110)
for i,name in enumerate(packages):
    with TemporaryDirectory(dir=ROOT/'tmp',prefix='video152-') as folder:
        work=Path(folder).resolve()
        with get(i) as z:
            raw=git(pin,name)
            entries=z.namelist()
            assert len(set(entries))==len(entries)==[20,182][i]
            archives.append(dict(path=name,bytes=len(raw),sha256=sha(raw),entries=len(entries)))
            hashes={}
            for k in entries:
                assert '..' not in k and '//' not in k and re.fullmatch('[-a-zA-Z0-9_./]+',k)
                if i:assert k.startswith('video-motion/')
                rel=k.split('/',1)[1] if i else k
                p=work/rel
                assert p.resolve().is_relative_to(work) and not p.exists()
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(z.read(k))
                hashes[rel]=digest(p)
                if rel in cpu['inputs']:assert hashes[rel]==cpu['inputs'][rel]
        if i==0:
            assert hashes['tables-extracted-v3.json']==sha(git(pin,'research/seed-video-primary-v1/tables-extracted-v3.json'))
            create,check=blocks[2].splitlines()
            launch(create)
            seed=json.loads(launch(check))
            assert seed['passed'] and seed['groups']==11 and seed['published_numeric_cells']==2008
        else:
            assert set(cpu['inputs'])<=set(hashes)
            assert all(hashes[k]==digest(ROOT/k) for k in hashes if k.endswith('.py'))
            result=json.loads(launch(blocks[0]))
            report=read(work/lab/'results/my-a-run/report.json')
            assert result['passed'] and result['groups']==len(report['checks'])==7
            assert report['checks']==read(ROOT/lab/'results/a-first-v1/report.json')['checks']
            split,motion=[json.loads(launch(cmd)) for cmd in blocks[1].splitlines()]
            assert split==read(ROOT/'docs/.vitepress/theme/data/video-family-check.json')
            assert motion['clips']==144 and motion['future_frames']==1152 and motion['valid_total']==motion['successful']==0
            assert motion['selected']['horizontal_mae'] is None and motion['selected']['frames'][0]['area']==6
            second=json.loads(launch(blocks[1].splitlines()[1]+' --clip coupled-47-109-x24_y40_teal_right_s3'))
            assert second['selected']['horizontal_mae'] is None
            index=read(work/public/'index.json')
            clips=index['clips']
            assert all(clips[k]['sha256']==row['sha256'] for k,row in cpu['outputs'].items())
            areas=[row['area'] for v in clips.values() for row in v['frames']]
            assert len(areas)==1152 and min(areas)==1 and max(areas)==15 and '最多的一帧也只有 15 个' in page
        assert all(digest(work/k)==v for k,v in hashes.items())
    assert not work.exists()
scores=dict(example=split['v1']['example'])
extras=dict(pin=pin,archives=archives,assets=assets,scores=scores,cpu=digest(f),seed=seed,groups=7,blocks=len(blocks),
            coverage=[motion['valid_total'],motion['future_frames']],areas=[min(areas),max(areas)],released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
