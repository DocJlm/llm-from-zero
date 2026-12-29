"""Replay connectors and resolution in a temporary, offline reader workspace."""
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
def compare(prefix,history,fresh,subset=False):
    before=prefix+'results/'+history+'/'
    after=work/prefix/'results'/fresh
    def inventory(entries,source):
        table={}
        for item in entries:
            k=item['path']
            assert k not in table and re.fullmatch('[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*',k) and '..' not in k
            b=source(k)
            assert len(b)==item['bytes'] and sha(b)==item['sha256'],k
            table[k]=sha(b)
        table.pop('report.json')
        return table
    old=inventory(saved(before+'manifest.json')['files'],lambda k:files[before+k])
    new=inventory(read(after/'manifest.json')['files'],lambda k:(after/k).read_bytes())
    assert set(new)=={p.relative_to(after).as_posix() for p in after.rglob('*') if p.is_file()}-{'manifest.json','report.json'}
    report=read(after/'report.json')
    original=saved(before+'report.json')
    diff=sorted(k for k in new if new[k]!=old.get(k))
    print(fresh,len(old),len(new),'diff',len(diff),diff[:4],flush=True)
    assert set(new)<=set(old) and (subset or set(new)==set(old)) and not diff
    result=dict(files=len(new),manifest=sources[before+'manifest.json'])
    if prefix==lab and history=='development-v1':
        assert report['passed'] and report['full_matrix'] and not report['failed_cases']
        assert report['comparisons']==original['comparisons']
        ext=read(after/'supplementary.json')
        assert ext['passed'] and ext['applicable']==14
        result.update({k:report[k] for k in ('completed','rejected','unexpected_errors','fields_checked','numeric_fields_checked','supplementary_applicable')})
    elif prefix==lab:
        assert report['passed'] and not report['failed'] and report['checks']==original['checks']
        assert report['device']=='cpu' and report['pretrained_models_executed']==0
        result.update({k:report[k] for k in ('fixture_count','chain_modes_per_fixture','check_count','torch','dtype')})
    elif history=='document-mapping-v1':
        assert report['status']=='passed' and report['checks']==original['checks']
        result.update(checks=len(report['checks']))
    else:
        assert report['status']=='passed' and not any(report[k] for k in ('model_weights','model_generation','gpu_used','video_processed'))
        reference={r['id']:r for r in original['results']}
        for row in report['results']:
            assert row['passed']
            item=reference[row['id']]
            assert row==({**item,'upstream':[]} if subset else item)
        if not subset:assert report['backend']==original['backend']
        result.update({k:report[k] for k in ('passed_cases','observed_rejections','upstream_checks','native_route_views')})
    return result

env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONPATH='')
packages={k:version(k) for k in ['torch','torchvision','transformers','numpy','pillow','tokenizers','jinja2']}
assert packages==saved(geo+'results/development-v1/report.json')['backend']['packages']
checks={}
refs={}
with TemporaryDirectory(dir=ROOT,prefix='connector-') as temp:
    work=Path(temp)
    for k,b in files.items():
        if k.startswith(previews) or ('/results/' in k and not k.startswith(geo+'results/model-inputs-v1/')):continue
        f=work/k
        assert f.resolve().is_relative_to(work) and not f.exists()
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(b)
    for key,group in [('qwen2-vl','model_files'),('internvl15','records')]:
        for row in saved(f'research/manifests/multimodal-resolution-{key}-code-v1.json')[group]:
            p=row['identity']['path']
            assert p.startswith('.references/multimodal-resolution/'+key+'-code-v1/') and '..' not in p
            if key=='internvl15' and Path(p).name not in ('README.md','modeling_internvl_chat.py'):continue
            assert digest(ROOT/p)==row['identity']['sha256']
            refs[p]=row['identity']['sha256']
            if key=='internvl15':
                (work/p).parent.mkdir(parents=True,exist_ok=True)
                (work/p).write_bytes((ROOT/p).read_bytes())
    run(lab+'run.py','--output','results/my-connectors')
    checks['connectors']=compare(lab,'development-v1','my-connectors')
    run(lab+'check_autograd.py','--output','results/my-autograd')
    checks['autograd']=compare(lab,'autograd-v1','my-autograd')
    run(geo+'run.py','--suite','geometry','--output','results/my-geometry')
    checks['geometry']=compare(geo,'development-v1','my-geometry',True)
    run(geo+'check_document_mapping.py','--output','results/my-document')
    checks['document']=compare(geo,'document-mapping-v1','my-document')
    run(geo+'run.py','--verify-upstream','--model-files',str(ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model'),'--output','results/my-verified')
    checks['processor']=compare(geo,'development-v1','my-verified')
    run(review+'part16-budget-previews.py')
    rebuilt={p.relative_to(work).as_posix():digest(p) for p in (work/previews).rglob('*') if p.is_file()}
    assert len(rebuilt)==16 and rebuilt=={k:v for k,v in sources.items() if k.startswith(previews)}
    totals=json.loads(run(review+'part16-budget-score.py','--partial'))
    assert totals==saved(review+'part16-connector-record/budget-answers.json')['totals']
    projector=json.loads(run(review+'part16-projector-check.py'))
    assert all(digest(ROOT/p)==v for p,v in refs.items())
assert not work.exists()
result=dict(driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),pin=PIN,archive=archive,packages=packages,
            references=refs,checks=checks,previews=rebuilt,totals=totals,projector=projector,released=True,pretrained_forward=False)
print(checks,totals,flush=True)
with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
    json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
    f.write('\n')
