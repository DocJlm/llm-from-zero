"""Test the actual sparse reader download, including the new independent report check."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import math
import os
import shlex
import subprocess
import sys
import unicodedata

BASE = import_module('parts05-06-replay')
BUILDER = import_module('parts05-06-bundles')
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PACK = json.loads(Path(BUILDER.__file__).with_suffix('.json').read_bytes())[0]


def archive(temp):
    name = 'text-language'
    zipfile = temp/'from-git.zip'
    raw = subprocess.check_output(['git','show',':'+PACK['path']],cwd=ROOT)
    assert sha256(raw).hexdigest() == PACK['sha256']
    assert PACK['sha256']+'  '+PACK['path'].removeprefix('docs/public/') in (ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8').splitlines()
    zipfile.write_bytes(raw)
    other = temp/'rebuilt.zip'
    assert BUILDER.build(name,BUILDER.LABS[name],other)==PACK and other.read_bytes()==raw
    with ZipFile(zipfile) as z:
        assert z.testzip() is None
        assert z.namelist()==[name+'/'+k for k in sorted(PACK['members'])]
        for k,v in PACK['members'].items():
            assert sha256(z.read(name+'/'+k)).hexdigest()==v
        z.extractall(temp)
    return temp/name


def starter(folder):
    commands=[]
    for line in (folder/'START.txt').read_text('utf8').splitlines():
        if not line.startswith('python '):
            continue
        _, *args=shlex.split(line)
        assert args[:2]==['-X','utf8']
        p = BASE.command(args[2:],folder)
        assert not p.stderr
        if 'verify_step.py' in args[2]:
            summary=json.loads(p.stdout)
        commands.append(line)
    assert len(commands)==6 and summary['valid_targets']==13 and summary['parameter_count']==1566
    assert summary['input_bos_count']==3 and summary['loss_before']>summary['loss_after']>math.log(261)
    first=folder/'labs/runs/language-objectives-first/report.json'
    stored=first.read_bytes()
    wrong=folder/'bad.json'
    checks=[]
    for route,value,error in [
        ('one_step.count',12,'one_step.count'),
        ('one_step.labels.0.1',-100,'one_step.labels'),
        ('padded.input_valid.0.2',True,'padded.input_valid'),
        ('packed_first_two.allowed_context.3.0',True,'allowed_context'),
        ('one_step.parameter_gradients.embedding.weight.260.0',0.,'embedding.weight'),
        ('one_step.after.head.weight.7.0',123.,'head.weight'),
        ('one_step.logits_after',0.,'形状'),
        ('one_step.loss_after',float('nan'),'loss_after'),
        ('metadata.script_sha256','wrong','script_sha256')]:
        r=json.loads(stored)
        target=r
        for key in route.replace('.weight.',':weight.').split('.'):
            key=key.replace(':weight','.weight')
            parent=target
            k=int(key) if isinstance(target,list) else key
            target=target[k]
        parent[k]=value
        wrong.write_text(json.dumps(r),encoding='utf8')
        q=subprocess.run([sys.executable,'-B','-X','utf8','labs/21-language-objectives/verify_step.py',wrong.name],
                         cwd=folder,capture_output=True,encoding='utf8',timeout=60)
        assert q.returncode==2 and error in q.stderr,(route,q.stderr[-300:])
        checks.append(route)
    assert first.read_bytes()==stored
    return dict(commands=commands,recomputed=summary,rejected=checks,sourceUnchanged=True)


def compare_sources(folder,executable):
    env=dict(os.environ)
    env.pop('PYTHONPATH',None)
    def upstream(*args):
        return subprocess.check_output([executable,'-B','-X','utf8',*args],cwd=folder,env=env,timeout=60)
    lab=folder/'labs/20-text-tokenization'
    script=lab/'roundtrip.py'
    default=json.loads(BASE.command([script],folder).stdout)
    assert default['upstream_source']=='recorded_reference'
    ref=json.loads((lab/'roundtrip-reference.json').read_bytes())
    version=upstream('-c','import tokenizers; print(tokenizers.__version__)').decode().strip()
    checked=[]
    for src in ref['sources']:
        file=ROOT/'.references/datawhalechina/diy-llm'/src['path']
        assert sha256(file.read_bytes()).hexdigest()==src['sha256']
        data=json.loads(upstream(script,'--tokenizer',file))
        assert data['upstream_source']=='checked_local_file' and data['cases']==default['cases']
        assert len(data['cases'])==12 and all(r['lab_exact'] for r in data['cases'])
        checked.append(dict(sha256=src['sha256'],matches=len(data['cases'])))
    return dict(version=version,files=checked)


def run(executable):
    assert sys.version_info[:2]==(3,12)
    with TemporaryDirectory(prefix='第五编 复查 ') as tmp:
        temp=Path(tmp)
        folder=archive(temp)
        labs,reports=BASE.verify_labs(folder)
        assert [x['checks'] for x in labs]==[20,22,23],labs
        print('checks',labs,flush=True)
        prior=BASE.check_text(folder,reports)
        stages=starter(folder)
        reference=compare_sources(folder,executable)
        shifted=import_module('shifted-blocks').check(folder/'labs/21-language-objectives')
        assert shifted==json.loads((HERE/'shifted-blocks.json').read_bytes())
        meta=reports[21]['metadata']
        assert meta['device']=='cpu' and meta['torch']=='2.8.0+cpu' and meta['numpy']=='2.5.3'
        assert reports[23]['windows']==json.loads((folder/'labs/23-language-generation/validation/default/report.json').read_bytes())['windows']
    assert not temp.exists()
    sources=[Path(__file__),Path(BASE.__file__),Path(BUILDER.__file__),HERE/'shifted-blocks.py',HERE/'shifted-blocks.json']
    return dict(package=PACK['sha256'],members=len(PACK['members']),runtime=meta,unicode=unicodedata.unidata_version,
                inputs={p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in sources},
                labs=labs,starter=stages,sourceReplay=reference,shifted=shifted['grid_cases'],
                bytes=PACK['bytes'],weighted=prior['weighted_ppl'],released=True)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    result=run(Path(sys.argv[1]).resolve(strict=True))
    print(result['sourceReplay'],result['starter']['recomputed'])
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
