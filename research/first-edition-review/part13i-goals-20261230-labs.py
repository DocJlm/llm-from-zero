"""Check Lab79 and the two archived download records. Never fetch model weights or run a build."""
from fractions import Fraction
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import ast
import json
import re
import shlex
import subprocess
import sys

from part11_proof import HERE,ROOT,digest,read,run,save,sha

PAGE='docs/zh-cn/course/13-inference-deployment/local-deployment.md'
SELF=Path(__file__).resolve()
BASE='labs/79-local-deployment/'
READER=import_module('part13-reader-replay-20261230')
RUN=HERE/'part13-model-run.json'
CONVERT=HERE/'part13-conversion.json'


def inspect_commands(md,provenance):
    original=shlex.split(provenance['cli_command'])
    rows=[x for x in md.splitlines() if 'llama-cli' in x and '--verbosity' in x]
    assert len(rows)==4
    for line,mode in zip(rows,['cpu','cpu','metal','cuda']):
        args=shlex.split(line.replace(chr(92),'/'))
        assert args[0].startswith('./build-'+mode+'/bin/')
        assert args[args.index('-o')+1]==f'records/{mode}-answer.txt'
        assert args[args.index('--log-file')+1]==f'records/{mode}-info.log'
        if mode=='cpu':assert args[1:]==original[1:]
        else:
            pos=args.index('--device')
            assert args[pos+1:pos+4]==['$device_name' if mode=='metal' else '$deviceName','-ngl','all']
            assert args[pos+4:]==original[original.index('-c'):]
    builds=[shlex.split(v) for v in md.splitlines() if v.startswith('cmake -S ')]
    assert len(builds)==5
    for args in builds:
        assert args[args.index('-S')+1]=='llama.cpp'
        folder=args[args.index('-B')+1]
        assert '-DLLAMA_BUILD_APP=OFF' in args and '-DLLAMA_BUILD_SERVER=OFF' not in args
        if folder=='build-cpu':assert '-DGGML_CUDA=OFF' in args and '-DGGML_METAL=OFF' in args
        elif folder=='build-metal':assert '-DGGML_METAL=ON' in args
        else:assert folder=='build-cuda' and '-DGGML_CUDA=ON' in args
    return original


def inspect_download(md):
    src,=re.findall(r'^```python\n(.*?)^```$',md,re.M|re.S)
    tree=ast.parse(src)
    old=read(CONVERT)
    constants={v.targets[0].id:ast.literal_eval(v.value) for v in tree.body
               if isinstance(v,ast.Assign) and isinstance(v.targets[0],ast.Name) and v.targets[0].id in ['REPO','REVISION','FILES']}
    meta=old['source_manifest']
    assert constants['REPO']==meta['repo_id'] and constants['REVISION']==meta['revision']
    rows=[(x['file'],x['bytes'],x['checked_identity_kind'],x['checked_identity']) for x in meta['files']]
    assert len(rows)==10 and constants['FILES']==rows
    for entry in meta['files']:
        if entry['checked_identity_kind']=='sha256':assert entry['checked_identity']==entry['sha256']
    assert all(old[k] in md for k in ('conversion_command','quantization_command'))
    assert [o['exit'] for o in old['outputs']]==[0,0]
    # Simulate the downloader boundary only: no success response or fabricated model content.
    with TemporaryDirectory(prefix='conversion-guards-') as d:
        top=Path(d)
        (top/'lesson.py').write_text(src,'utf8')
        worker="""import os,runpy,types,sys,importlib.metadata as versions
from pathlib import Path
versions.version=lambda name:'0.36.0'
calls=[]
def fake(**args):
    assert args['token']==False and len(args['allow_patterns'])==10
    calls.append(args['repo_id'])
    if sys.argv[1]=='short':(args['local_dir']/'.gitattributes').write_bytes(b'x')
    if sys.argv[1]=='changed':(args['local_dir']/'.gitattributes').write_bytes(b'x'*1570)
sys.modules['huggingface_hub']=types.SimpleNamespace(snapshot_download=fake)
root=Path(sys.argv[1]);root.mkdir();os.chdir(root)
if root.name=='exists':Path('models/qwen3-hf').mkdir(parents=True)
try:runpy.run_path('../lesson.py',run_name='__main__')
except (FileNotFoundError,FileExistsError,ValueError) as e:
    print(type(e).__name__,len(calls),str(e)[:16])
else:raise AssertionError('unexpected success')
assert not Path('records/qwen3-hf-files.json').exists()
"""
        (top/'guards.py').write_text(worker,'utf8')
        outcomes=[run(top,'-S','guards.py',x) for x in ('exists','missing','short','changed')]
        assert outcomes[0].startswith('FileExistsError 0') and outcomes[1].startswith('FileNotFoundError 1')
        assert all(x.startswith('ValueError 1') for x in outcomes[2:]) and outcomes[2]!=outcomes[3]
    assert not top.exists()
    return dict(listing=sha(src.encode()),bytes=sum(r[1] for r in rows),guards=outcomes)


def inspection(data,head,artifact,md):
    assert artifact==head['artifact'] and artifact['source_url'] in md and artifact['sha256'] in md
    old=read(RUN)
    assert old['gguf_sha256']==artifact['sha256'] and old['gguf_bytes']==artifact['size_bytes']
    assert old['source_revision']==head['source'] and head['source'] in md
    assert head['source'][:7] in data['cli/version.txt'].decode()
    args=inspect_commands(md,head)
    answer=data['cli/answer.txt']
    assert sha(answer)==old['answer_sha256']
    question,text=answer.decode().replace('\r','').split('Assistant:')
    assert question.strip()=='User:\n'+args[args.index('-p')+1]
    assert '-2x + 3' in text and '始终指向最低点' in text and text.count('。')>3
    info=data['cli/cpu-info.log'].decode()
    def first(pattern):return int(re.search(pattern,info).group(1))
    n=first(r'n_ctx_slot = (\d+)')
    prompt=first(r'prompt eval time = +[\d.]+ ms / +(\d+) tokens')
    generated=first(r'(?<!prompt )eval time = +[\d.]+ ms / +(\d+) tokens')
    total=first(r'total time = +[\d.]+ ms / +(\d+) tokens')
    stored=first(r'stop processing: n_tokens = (\d+), truncated = 0')
    assert (n,prompt,generated,total,stored)==(2048,52,186,238,237)
    assert n==int(args[args.index('-c')+1]) and generated<int(args[args.index('-n')+1])
    assert total==prompt+generated==stored+1 and 'CORS is set to allow all origins' in info
    return dict(context=n,prompt=prompt,generated=generated,total=total,stored=stored)


def helper(files):
    with TemporaryDirectory(prefix='check-local-model-') as d:
        top=Path(d)
        for k,b in files.items():
            if k.startswith(BASE):
                (top/k).parent.mkdir(exist_ok=True,parents=True)
                (top/k).write_bytes(b)
        _,err=READER.checked(top,'-m','unittest','discover','-s',BASE,'-p','test_verify_artifact.py','-v')
        assert 'Ran 5 tests ' in err and err.strip().endswith('OK')
        work=top/'labs/runs/local-deployment'
        work.mkdir(parents=True)
        part=work/'models/Qwen3-0.6B-Q8_0.gguf.part'
        part.parent.mkdir()
        part.write_bytes(bytes(134))
        observed=subprocess.run([sys.executable,'-B','-S','-X','utf8','../../79-local-deployment/verify_artifact.py',
                                 'models/'+part.name],cwd=work,capture_output=True,encoding='utf8',timeout=30)
        assert observed.returncode==1 and '134' in observed.stderr and '639446688' in observed.stderr
        assert not observed.stdout and part.read_bytes()==bytes(134)
    assert not top.exists()


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    archive,book=READER.bundle(READER.BOOK)
    extra,saved=READER.bundle(READER.CPU)
    md=(ROOT/PAGE).read_text('utf8')
    head=json.loads(saved['provenance.json'])
    helper(book)
    info=inspection(saved,head,json.loads(book[BASE+'artifact.json']),md)
    download=inspect_download(md)
    cases={}
    unit=2*28*8*128*2
    for cap in [2048,4096]:
        for j,n in enumerate((info['prompt'],info['stored'],cap)):
            cases[f'{cap}-{j}']=dict(positions=n,perToken=unit,bytes=n*unit,
                    mib=float(Fraction(n*unit,2**20)),maximum=cap*unit//2**20)
    assert cases['2048-1']['bytes']==27181056 and 128+12+4==144 and Fraction(144*8,256)==Fraction(9,2)
    save(SELF,dict(archive=archive,pin=READER.PIN,extra=extra,pages={PAGE:digest(ROOT/PAGE)},cases=cases,
         sources={k:sha(v) for k,v in book.items() if k.startswith(BASE)},run=digest(RUN),convert=digest(CONVERT),
         counters=info,original=download))
