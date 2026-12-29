"""Run the supplied Lab102 / Lab103 CPU reader commands with frozen inputs and no download."""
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
PIN='d93343bc6b77aa5ecc18ffd101110cdbdca02547'
NAME='instruction-evidence'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==19872875 and len(names)==len(set(names))==983 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==36692122
    files={n[len(NAME)+1:]:z.read(n) for n in names}
sources={k:sha(b) for k,b in files.items()}

lab='labs/102-multimodal-instruction/'
ev='labs/103-visual-evidence/'
review='research/first-edition-review/'
folder=review+'part16-instruction-record/'
env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONPATH='')
def saved(k):return json.loads(files[k])
def run(*args):
    print('running',*args,flush=True)
    result=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=work,capture_output=True,
                          encoding='utf-8',env=env,timeout=1800)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr)[-1400:])
    return result.stdout.strip()

def compare(base,tag,label):
    original=base+'results/'+tag+'/'
    root=work/base/'results'/label
    before=saved(original+'report.json')
    after=read(root/'report.json')
    assert after['status']==before['status']
    keys=set(before)|set(after)
    changed=sorted(k for k in keys if before.get(k)!=after.get(k))
    old={k[len(original):]:v for k,v in sources.items() if k.startswith(original)}
    new={p.relative_to(root).as_posix():digest(p) for p in root.rglob('*') if p.is_file()}
    others=sorted(k for k in old.keys()|new.keys() if old.get(k)!=new.get(k))
    print(tag,len(new),'fields',changed,'files',len(others),others[:4],flush=True)
    result=dict(historical_report=sources[original+'report.json'],equal_fields=sorted(keys-set(changed)),
                differing_fields=changed,identical=sum(old.get(k)==v for k,v in new.items()),different_files=others)
    if tag=='audit-v2':
        assert after['full_matrix'] and after['executed']==after['passed']==36 and after['frozen_inputs_unchanged']
        result.update(cases=after['passed'])
    elif tag=='cpu-contract-v1':
        assert after['passed']==after['total']==69
        result.update(cases=after['passed'])
    elif tag=='model-inputs-v3':
        assert after['passed'] and after['full_matrix'] and after['row_checks']==312
        result.update(cases=len(after['cases']),spans=len(after['span_cases']),rows=after['row_checks'],batches=len(after['batches']))
    elif tag=='tiny-model-v1':
        assert not after['pretrained_weights'] and not after['distributed_communication'] and not after['gpu']
        assert len(after['checks'])==22 and after['cpu_random_model_forward']
        result.update(cases=len(after['checks']),parameters=after['parameters'],trainable=after['trainable_parameters'])
    else:
        assert tag=='processor-v1' and after['passed']==after['total']==23
        result.update(cases=after['passed'],low=after['low_solos'],extra=after['extra_solos'],mixed=after['mixed_batches'])
    return result

checks={}
refs={}
packages=saved(lab+'results/tiny-model-v1/report.json')['environment']['packages']
assert all(version(k)==v for k,v in packages.items())
with TemporaryDirectory(dir=ROOT,prefix='inst-') as tmp:
    work=Path(tmp)
    for k,v in files.items():
        dest=work/k
        assert dest.resolve().is_relative_to(work) and not dest.exists()
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(v)
    for row in saved('research/manifests/multimodal-resolution-qwen2-vl-code-v1.json')['model_files']:
        p=row['identity']['path']
        assert p.startswith('.references/multimodal-resolution/qwen2-vl-code-v1/model/') and '..' not in p
        assert digest(ROOT/p)==row['identity']['sha256']
        refs[p]=row['identity']['sha256']
        (work/p).parent.mkdir(parents=True,exist_ok=True)
        (work/p).write_bytes((ROOT/p).read_bytes())
    run(lab+'run.py','--out','results/my-audit','--cases','all')
    checks['audit']=compare(lab,'audit-v2','my-audit')
    run(ev+'verify_evaluation.py','--output',ev+'results/my-checks')
    checks['scoring']=compare(ev,'cpu-contract-v1','my-checks')
    print(run(review+'part16-instruction-check.py'),flush=True)
    run(lab+'audit_model_inputs.py','--out','results/my-encoding')
    checks['encoding']=compare(lab,'model-inputs-v3','my-encoding')
    run(lab+'check_tiny_model.py','--out','results/my-tiny')
    checks['mini']=compare(lab,'tiny-model-v1','my-tiny')
    run(ev+'verify_processor.py','--output',ev+'results/my-processor')
    checks['processor']=compare(ev,'processor-v1','my-processor')
    print(run(review+'part16-instruction-windows.py','--out','my-windows'),flush=True)
    before=saved(folder+'windows/training.json')
    actual=read(work/'my-windows/training.json')
    assert actual.keys()==before.keys() and actual['pretrained']==False
    windows={}
    for arm in ('last_assistant','all_assistant'):
        ref=before['arms'][arm]
        a=actual['arms'][arm]
        checkpoint=arm+'-step10.pt'
        assert digest(work/'my-windows'/checkpoint)==a['checkpoint_sha256']
        assert ref['checkpoint_sha256']==sources[folder+'windows/'+checkpoint]
        same=a['checkpoint_sha256']==ref['checkpoint_sha256']
        assert a['resumed_steps']==10 and len(a['windows'])==20
        assert {k:v for k,v in a.items() if k!='checkpoint_sha256'}=={k:v for k,v in ref.items() if k!='checkpoint_sha256'}
        windows[arm]=dict(steps=len(a['windows']),resumed=a['resumed_steps'],final=a['final'],same_checkpoint=same)
    assert {k:v for k,v in actual.items() if k!='arms'}=={k:v for k,v in before.items() if k!='arms'}
    assert all(digest(work/k)==v for k,v in sources.items())
    assert all(digest(ROOT/k)==v for k,v in refs.items())
assert not work.exists()
print('released',windows,flush=True)
result=dict(driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),pin=PIN,archive=archive,packages=packages,
            references=refs,checks=checks,windows=windows,history=sources[folder+'windows/training.json'],
            released=True,pretrained_forward=False)
with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
    f.write('\n')
