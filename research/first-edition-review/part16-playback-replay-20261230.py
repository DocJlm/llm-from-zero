"""Check the recorded playback timeline and rerun the Lab106 CPU probes, without TTS."""
from pathlib import Path
from part11_proof import ROOT,HERE,digest,sha,read
from importlib.metadata import version
import json,re,os
SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='a5d93965d4bcc282562e4b98f9d4e3a76904adfb'
NAME='speech-generation'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==800462 and len(names)==len(set(names))==118 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==6620931
    files={n[len(NAME)+1:]:z.read(n) for n in names}
sources={k:sha(b) for k,b in files.items()}

lab='labs/106-speech-generation/'
review='research/first-edition-review/'
folder=review+'part16-voice-record/'
assert not any(k.lower().endswith(('.wav','.flac','.mp3','.ogg','.m4a')) for k in files)
py312=Path(sys.argv[1]).resolve(strict=True)
assert subprocess.check_output([str(py312),'-B','-c','import sys;print(sys.version_info[:2])']).strip()==b'(3, 12)'
assert version('torch')=='2.9.1+cpu'
def saved(k):return json.loads(files[k])
def start(py,*args,failed_allowed=False):
    print('running',args[0],flush=True)
    p=subprocess.run([str(py),'-B','-X','utf8',*args],cwd=work,capture_output=True,timeout=600,encoding='utf8',errors='backslashreplace',
                     env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',CUDA_VISIBLE_DEVICES='',
                              PYTHONPATH='',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1'))
    if p.returncode and not failed_allowed:raise RuntimeError((p.stdout+p.stderr)[-1200:])
    return p
results={}
refs={}
with TemporaryDirectory(dir=ROOT,prefix='playback-') as tmp:
    work=Path(tmp)
    for k,v in files.items():
        dest=work/k
        assert dest.resolve().is_relative_to(work) and not dest.exists()
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(v)
    for row in saved(lab+'training-inputs-v1.json')['sources']+[saved(lab+'duplex-cache-inputs-v1.json')['source']]:
        k=row['path']
        assert k.startswith('.references/') and '..' not in k and digest(ROOT/k)==row['sha256']
        refs[k]=row['sha256']
        p=work/k
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes((ROOT/k).read_bytes())
    print(start(py312,review+'part16-voice-check.py').stdout.strip(),flush=True)
    seed=lab+'seed-audio-v1/'
    start(py312,seed+'run.py','--out','my-seed-run')
    summary=json.loads(start(py312,seed+'verify_saved.py','my-seed-run').stdout)
    assert summary['passed'] and summary['groups']==14 and summary['published_numeric_cells']==242
    assert digest(work/'my-seed-run/mechanisms.json')==sources[seed+'reference-run/mechanisms.json']
    for tag,n in [('condition_duration',13),('codec_schedule',13),('playback_events',15),('playback_boundaries',14),
                  ('quality_coverage',12),('quality_boundaries',7),('frontend_plan',18),('duplex_cache',3)]:
        key=tag.replace('_','-')
        root=lab+'results/'
        dest=root+'my-'+key
        old=root+key+'-v1/'
        flag='--out' if tag in ('frontend_plan','duplex_cache') else '--output'
        start(sys.executable,lab+tag+'_probe.py',flag,dest)
        before=saved(old+'report.json')
        after=read(work/dest/'report.json')
        checks=after.get('checks',after.get('cases'))
        assert after['passed'] and len(checks)==n
        if 'checks' in after:assert after['passed']==after['total']==n and all(row['passed'] for row in checks)
        diff=sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k))
        prior={k[len(old):]:v for k,v in sources.items() if k.startswith(old)}
        fresh={p.relative_to(work/dest).as_posix():digest(p) for p in (work/dest).rglob('*') if p.is_file()}
        different=sorted(k for k in prior.keys()|fresh.keys() if prior.get(k)!=fresh.get(k))
        print(key,n,diff,len(fresh),different[:5],flush=True)
        assert set(fresh)==set(prior) and set(different)<={'report.json'}
        assert set(diff)<={'artifacts','created_at','started_at','input','probe','source'}
        for field in ('input','probe','source'):
            if field in diff:
                assert before[field]['sha256']==after[field]['sha256']
        results[key]=dict(count=n,reference=sources[old+'report.json'],different_fields=diff,different_files=different,
                          identical=len(fresh)-len(different))

    output=lab+'results/my-training'
    proc=start(sys.executable,lab+'training_probe.py','--out',output,failed_allowed=True)
    path=work/output
    if not (path/'report.json').is_file():raise RuntimeError((proc.stderr+proc.stdout)[-1300:])
    report=read(path/'report.json')
    assert report['alignment_passed']
    single=read(path/'single-process.json')
    assert single==saved(lab+'results/training-v1/single-process.json')
    counts=[c['counts'] for c in single]
    assert counts==[[7,6],[1,0],[0,0]] and [r['skipped_empty'] for r in single]==[False,False,True]
    training=dict(alignment=True,single_counts=counts,single_file=digest(path/'single-process.json'),updates=2)
    if report['passed']:
        assert proc.returncode==0 and report['distributed']['passed']
        training['ddp']=dict(passed=True,results=report['distributed'])
    else:
        error='makeDeviceForHostname(): unsupported gloo device'
        print(report['failure'][-435:],flush=True)
        assert proc.returncode==1 and error in report['failure']
        for rank in [0,1]:
            assert error in (path/f'rank-{rank}-failure.json').read_text('utf8')
        training['ddp']=dict(passed=False,stage='Gloo initialization',error=error)
    print('training',counts,report['passed'],flush=True)
    assert all(digest(work/k)==v for k,v in sources.items())
    assert all(digest(ROOT/k)==digest(work/k)==v for k,v in refs.items())
assert not work.exists()
record=dict(driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),pin=PIN,archive=archive,results=results,
            references=refs,seed=summary,training=training,released=True,synthesis=False)
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(record,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
print('released',flush=True)
