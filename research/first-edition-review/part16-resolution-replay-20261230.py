"""Rebuild the image batches and test the random miniature model in a temporary, offline reader workspace."""
from pathlib import Path
from part11_proof import ROOT,HERE,digest,sha,read
import json,re,os
from importlib.metadata import version
SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='36bd2a4c87feda030e671ea835da03c16274c605'
NAME='vision-language'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==8426115 and len(names)==len(set(names))==1161 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==17481340
    files={n[len(NAME)+1:]:z.read(n) for n in names}
sources={k:sha(b) for k,b in files.items()}

lab='labs/100-visual-language-connectors/'
geo='labs/101-image-resolution/'
review='research/first-edition-review/'
previews='docs/public/labs/vision-budget-previews/'
def saved(k):return json.loads(files[k])
def run(*args):
    print('running',*args,flush=True)
    result=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=work,capture_output=True,
                          encoding='utf-8',env=env,timeout=900)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr)[-1600:])
    return result.stdout.strip()

env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONPATH='')
checks={}
previous=HERE/'part16-connector-replay-20261230.json'
prior=read(previous)
assert digest(previous.with_suffix('.py'))==prior['driver'] and prior['archive']==archive and prior['released']
assert all(version(k)==v for k,v in prior['packages'].items())
for p,d in prior['references'].items():
    if 'qwen2-vl' in p:assert digest(ROOT/p)==d
def manifest(tag,table,fetch):
    found={}
    prefix='results/'+tag+'/'
    for item in table['files']:
        k=item['path']
        assert re.fullmatch('[A-Za-z0-9_./-]+',k) and '..' not in k and not k.startswith('/')
        if tag=='tiny-model-v1':
            assert k.startswith(prefix)
            k=k[len(prefix):]
        assert k not in found
        data=fetch(k)
        assert len(data)==item['bytes'] and sha(data)==item['sha256']
        found[k]=sha(data)
    found.pop('report.json')
    return found

with TemporaryDirectory(dir=ROOT,prefix='resolution-') as tmp:
    work=Path(tmp)
    for k,b in files.items():
        if not k.startswith((geo,'research/manifests/')) or '/results/' in k:continue
        dest=work/k
        assert dest.resolve().is_relative_to(work) and not dest.exists()
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(b)
    for tag in ('model-inputs-v1','tiny-model-v1'):
        prefix=geo+'results/'+tag+'/'
        if tag=='model-inputs-v1':
            run(geo+'prepare_model_inputs.py','--model-files',str(ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model'),'--output','results/'+tag)
        else:
            run(geo+'check_tiny_model.py','--prepared','results/model-inputs-v1','--output','results/'+tag)
        root=work/prefix
        original=manifest(tag,saved(prefix+'manifest.json'),lambda k:files[prefix+k])
        fresh=manifest(tag,read(root/'manifest.json'),lambda k:(root/k).read_bytes())
        assert set(fresh)=={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}-{'manifest.json','report.json'}
        print(tag,len(fresh),'differences',[k for k in fresh if fresh[k]!=original.get(k)][:6],flush=True)
        assert fresh==original
        report=read(root/'report.json')
        archive_report=saved(prefix+'report.json')
        assert report['status']=='passed' and all(row['passed'] for row in report['checks'])
        assert not report['gpu_used'] and not report['model_generation']
        diffs=[k for k,v in report.items() if archive_report.get(k)!=v]
        print(tag,len(report['checks']),diffs,flush=True)
        assert set(diffs)<={'created_utc'} and report.keys()==archive_report.keys()
        if tag=='model-inputs-v1':
            assert len(report['records'])==48 and len(report['batches'])==24 and len(report['checks'])==173
            assert not report['model_weights'] and not report['video_processed']
        else:
            assert not report['pretrained_weights'] and not report['distributed_communication'] and len(report['checks'])==10
        checks[tag]=dict(identical=len(fresh),checks=len(report['checks']),manifest=sources[prefix+'manifest.json'],
                         report=sources[prefix+'report.json'],compared=sorted(set(report)-{'created_utc'}))
assert not work.exists()
result=dict(driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),pin=PIN,archive=archive,previous=digest(previous),
            checks=checks,released=True,pretrained_forward=False)
with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
    f.write('\n')
