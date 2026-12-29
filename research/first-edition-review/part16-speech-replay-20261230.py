"""Verify reader audio baselines in disposable directories. CPU only, no downloads."""
from pathlib import Path
from part11_proof import ROOT,HERE,digest,sha,read
import json,re,os,platform
from importlib.metadata import version
SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='0109384d350f4b6677bb12b8ab6ed3d2622a4052'
NAME='speech-clock'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==5166815 and len(names)==len(set(names))==194 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==11914834
    files={n[len(NAME)+1:]:z.read(n) for n in names}
sources={k:sha(b) for k,b in files.items()}

signal='labs/104-audio-inputs/'
speech='labs/105-speech-recognition/'
review='research/first-edition-review/'
ref='.references/multimodal-audio/'
whisper=ref+'whisper/code'
def saved(k):return json.loads(files[k])
def run(*args):
    print('running',*args,flush=True)
    result=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=work,capture_output=True,
                          encoding='utf-8',env=env,timeout=900)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr)[-1800:])
    return result.stdout.strip()

def check(source,destination,expected,filename='report.json'):
    dest=work/destination
    old=saved(source+'/'+filename)
    report=read(dest/filename)
    checks=report.get('checks',report.get('records'))
    assert len(checks)==expected
    if 'all_expectations_met' in report:assert report['all_expectations_met']
    if 'passed' in report:
        value=report['passed']
        assert value is True or (type(value)==int and value==expected)
    if 'checks' in report:assert all(x.get('passed',x.get('expectation_met')) for x in checks)
    fields=sorted(k for k in old.keys()|report.keys() if old.get(k)!=report.get(k))
    previous={k[len(source)+1:]:v for k,v in sources.items() if k.startswith(source+'/')}
    actual={p.relative_to(dest).as_posix():digest(p) for p in dest.rglob('*') if p.is_file()}
    differs=sorted(k for k in previous.keys()|actual.keys() if previous.get(k)!=actual.get(k))
    print(source,expected,fields,len(actual),'changed',len(differs),differs[:4],flush=True)
    # New output paths, timestamps and local metadata can differ. Every
    # saved array, binary, code vector and observation must agree.
    assert actual.keys()==previous.keys() and set(differs)<={filename}
    assert set(fields)<={'created_at','environment','artifacts','imported_module','imported_function_source'}
    assert old.get('checks',old.get('records'))==checks
    if 'environment' in fields:
        assert source.endswith('/codec-v1') and old['environment']['numpy']==report['environment']['numpy']
    return dict(checks=expected,stored=sources[source+'/'+filename],different_fields=fields,
                byte_identical=len(actual)-len(differs),different_files=differs)
def prepare(tmp):
    global work,env
    work=Path(tmp)
    env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',
             MKL_NUM_THREADS='1',PYTHONPATH='',NUMBA_CACHE_DIR=str(work/'numba-cache'))
    for k,v in files.items():
        dest=work/k
        assert dest.resolve().is_relative_to(work) and not dest.exists()
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(v)
def verify_sources():
    assert all(digest(work/k)==v for k,v in sources.items())

def basic():
    assert version('numpy')=='1.26.4' and version('scipy')=='1.16.3'
    generated=signal+'materials/my-run'
    run(signal+'make_materials.py','--out',generated)
    assert sorted(p.name for p in (work/generated).iterdir())==sorted(k.split('/')[-1] for k in files if k.startswith(signal+'materials/reference-v1/'))
    items={p.name:digest(p) for p in (work/generated).iterdir()}
    assert all(v==sources[signal+'materials/reference-v1/'+p] for p,v in items.items())
    print('materials',len(items),flush=True)
    checks={}
    for name,folder,dest,n,args in [
        ('analyze_materials','reference-v1','my-run',10,['--materials',generated]),
        ('resample_probe','resample-v1','my-resample',8,['--materials',signal+'materials/reference-v1']),
        ('representation_arithmetic','representations-v1','my-representations',12,[]),
        ('codec_arithmetic','codec-v1','my-codec',12,['--source-root',str(ROOT/ref/'encodec/code-main')]),
        ('length_contract_probe','length-contract-v1','my-length-contract',8,['--results-root',signal+'results'])]:
        target=signal+'results/'+dest
        run(signal+name+'.py',*args,'--out',target)
        checks[name]=check(signal+'results/'+folder,target,n,'checks.json' if name=='analyze_materials' else 'report.json')
    return dict(identical_materials=items,checks=checks,python=platform.python_version(),numpy=version('numpy'),scipy=version('scipy'))

def asr():
    assert version('numpy')=='2.3.5' and version('torch')=='2.9.1+cpu'
    manifest=saved('research/manifests/multimodal-asr-whisper-code-v1.json')
    refs={row['local_path']:row['sha256'] for row in manifest['files']}
    refs[whisper+'/whisper/assets/mel_filters.npz']='7450ae70723a5ef9d341e3cee628c7cb0177f36ce42c44b7ed2bf3325f0f6d4c'
    for name,expected in refs.items():
        assert name.startswith(whisper+'/') and '..' not in name and digest(ROOT/name)==expected
        dest=work/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes((ROOT/name).read_bytes())
    checks={}
    for name,folder,dest,n,args in [
        ('whisper_frontend_probe','frontend-v1','my-frontend',13,['--materials',signal+'materials/reference-v1']),
        ('resample_frontend_bridge','resample-frontend-v1','my-bridge',4,['--resample-results',signal+'results/resample-v1'])]:
        target=signal+'results/'+dest
        run(signal+name+'.py','--source-root',whisper,*args,'--out',target)
        checks[name]=check(signal+'results/'+folder,target,n)
    for name,folder,dest,n in [
        ('ctc_probe','ctc-v1','my-ctc',12),
        ('ctc_decoding','ctc-decoding-v1','my-prefix',6),
        ('whisper_rules_probe','whisper-rules-v1','my-rules',16),
        ('whisper_control_probe_v2','whisper-control-v2','my-control',16),
        ('transcript_metrics_probe','transcript-metrics-v1','my-metrics',17)]:
        target=speech+'results/'+dest
        run(speech+name+'.py','--output',target)
        checks[name]=check(speech+'results/'+folder,target,n)
    print(run(review+'part16-audio-check.py','--normalize-ctc'),flush=True)
    assert all(digest(work/p)==v for p,v in refs.items())
    return dict(checks=checks,python=platform.python_version(),numpy=version('numpy'),torch=version('torch'),
                upstream=refs,lesson=sources[review+'part16-audio-record/lesson.json'])

if __name__=='__main__':
    assert sys.argv[1:] in (['basic'],['asr'])
    mode=sys.argv[1]
    dest=SELF.with_name(SELF.stem+'-'+mode+'.json')
    with TemporaryDirectory(dir=ROOT,prefix='speech-clock-') as tmp:
        prepare(tmp)
        data=basic() if mode=='basic' else asr()
        verify_sources()
    assert not Path(tmp).exists()
    result=dict(driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),pin=PIN,archive=archive,
                mode=mode,results=data,released=True,pretrained_forward=False)
    if os.environ.get('RECORD_SPEECH')=='1':
        with dest.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write('\n')
    print(mode,'released',flush=True)
