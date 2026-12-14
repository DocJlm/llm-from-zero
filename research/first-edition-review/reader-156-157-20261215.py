"""Exercise seven fixed reader downloads in separate directories. Run only the short CPU examples."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import json
import os
import subprocess
import sys

from part17_reader_zip import ROOT,digest,read,write

A='156-reservation-translation'
B='157-warehouse-route'
PINS={
 'translation':(A,'translation-source-v1.zip','9d3a4de6c9babea50226f3540e4d527bbe84738a2ffabb7c0c3e6e433371e66e'),
 'controls':(A,'scorer-package-v2.zip','3cad90d150bd1cebbfd94fc7cba3c815c407d6b14c40201aa250dd3b2a908a46'),
 'quantized':(A,'ptq-package-v1.zip','42794d108abe109559c3420707d49b1ccd74904a7356f88b18100337b16228f9'),
 'routes':(B,'warehouse-source-v2.zip','0c042b9414c55516ffa8c321113569ab8b4868d7064ae0628810e6c7fea5d7d3'),
 'grader':(B,'warehouse-score-v2.zip','987c566c7a46220fc6395ddb4e546658a9269b81a0a298cf631737b3bfefd3ba'),
 'actor':(B,'warehouse-neural-v2.zip','77253821e5689bc97e5f4af7f8559e5f85fc60f22e1d5d9ce6b8e6d8cc32800d'),
 'queue':(B,'warehouse-prefix-queue-v2.zip','3f3f25bdc7bfc9c8c2d3926930f8e260f5f30a96cbc2300d63db324d49006a36')}
DATA='data-v1/diagnostic/test/inputs.jsonl'
PLAN='baselines-v1/test/planner-responses.jsonl'


def extract(work):
    chart=(ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8').splitlines()
    receipt={}
    files={}
    for key,(lab,name,pin) in PINS.items():
        src=ROOT/'docs/public/labs'/lab/name
        assert digest(src)==pin and f'{pin}  labs/{lab}/{name}' in chart
        target=work/key
        target.mkdir()
        with ZipFile(src) as z:
            manifest,=[n for n in z.namelist() if n in ('manifest.json','package-manifest.json','SOURCE-MANIFEST.json')]
            entries=json.loads(z.read(manifest))['files']
            assert len(entries)+1==len(z.namelist())==len(set(z.namelist()))
            assert {e['path'] for e in entries}|{manifest}==set(z.namelist())
            assert sum(e.file_size for e in z.infolist())<80000000
            for row in [*entries,dict(path=manifest)]:
                n=row['path']
                dest=(target/n).resolve()
                assert dest.is_relative_to(target) and not dest.exists() and ':' not in n and '\\' not in n
                raw=z.read(n)
                h=sha256(raw).hexdigest()
                if n!=manifest:
                    assert h==row['sha256'] and len(raw)==row.get('bytes',len(raw))
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as f:
                    f.write(raw)
                files[dest]=h
        receipt[key]=dict(zip=name,sha256=pin,members=len(entries)+1,manifest=digest(target/manifest))
    return receipt,files


def run(work,python):
    assert __debug__ and not work.is_relative_to(ROOT)
    work.mkdir()
    receipt,files=extract(work)
    inputs={}
    calls=[]
    env={**os.environ,'CUDA_VISIBLE_DEVICES':'','PYTHONNOUSERSITE':'1','PYTHONUTF8':'1',
         'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
    for name in ['PYTHONPATH','PYTHONOPTIMIZE','PYTHONHOME']:
        env.pop(name,None)
    roots={key:work/key for key in PINS}
    roots['routes']/=Path('labs')/B

    def call(key,command,*,bare=False,negative=False):
        label=f'{len(calls)+1:02}-{key}'
        script,*args=command.split()
        assert roots[key]/script in files and digest(roots[key]/script)==files[roots[key]/script]
        proc=subprocess.run([str(python),'-B','-X','utf8',*(['-S'] if bare else []),script,*args],
                            cwd=roots[key],env=env,capture_output=True,timeout=360)
        (work/(label+'.log')).write_bytes(proc.stdout+proc.stderr)
        print(label,script,proc.returncode,flush=True)
        assert (proc.returncode!=0)==negative,(label,proc.stderr[-380:])
        calls.append(dict(key=key,command=command,bare=bare,exit=proc.returncode))
        return proc

    def transfer(src,target):
        assert not target.exists() and src.is_file()
        raw=src.read_bytes()
        with target.open('xb') as f:f.write(raw)
        inputs[target.relative_to(work).as_posix()]=dict(source=src.relative_to(work).as_posix(),
                              sha256=digest(target),rows=len(raw.splitlines()))

    # Compare the hand-written controls independently of both neural packages.
    call('controls','audit_entry.py --inputs inputs.jsonl --truth truth.jsonl --responses controls.jsonl --out scored-controls',bare=True)
    call('translation','score_cli.py --inputs scorer-package-v2/inputs.jsonl --truth scorer-package-v2/truth.jsonl --responses scorer-package-v2/controls.jsonl --out scored-controls',bare=True)
    main=roots['routes']
    for key in ('grader','actor','queue'):
        transfer(main/DATA,roots[key]/'inputs.jsonl')
    transfer(main/PLAN,roots['grader']/'planner-responses.jsonl')
    call('grader','score_cli.py --inputs inputs.jsonl --responses planner-responses.jsonl --out plan.json',bare=True)
    lines=(roots['grader']/'planner-responses.jsonl').read_bytes().splitlines(keepends=True)
    assert len(lines)>2
    for label,altered in [('omitted',lines[:-1]),('repeated',lines+lines[:1]),('reversed',lines[::-1])]:
        (roots['grader']/f'{label}.jsonl').write_bytes(b''.join(altered))
        call('grader',f'score_cli.py --inputs inputs.jsonl --responses {label}.jsonl --out {label}.json',bare=True)
    call('routes','test_routes.py',bare=True)
    call('routes','run_plan.py --verify plans/full-cpu-v1.json',bare=True)
    ptq='audit_entry.py --backend ptq-fusion --model fusion4.qpack --inputs inputs.jsonl --candidates candidates.jsonl --out my-queue'
    fusion='backend_queue_cli.py --backend ptq-fusion --model ptq-v1/fusion/int4/selected.qpack --inputs runs/fusion-eval-v1/inputs.jsonl --candidates runs/fusion-eval-v1/neural-candidates.jsonl --out runs/new-reader-F'
    for key,line in [('quantized',ptq),('translation',fusion)]:
        call(key,line+' --max-batches 1')
        call(key,line)
        if key=='quantized':
            call(key,line)
    call('translation','backend_report_cli.py score --inputs runs/fusion-eval-v1/inputs.jsonl --truth runs/ptq-evaluation-v1/truth.jsonl --responses runs/new-reader-F/responses.jsonl --queue runs/new-reader-F --out runs/new-reader-F/report.json')

    call('actor','neural_infer.py --model sft.pt --inputs inputs.jsonl --out predictions')
    call('actor','score_cli.py --inputs inputs.jsonl --responses predictions/responses.jsonl --out score.json',bare=True)
    queue='prefix_queue_cli.py --policies policies/manifest.json --inputs inputs.jsonl --out queue'
    call('queue',queue+' --max-events 1')
    call('queue',queue)
    call('queue',queue)
    call('queue','score_cli.py --inputs inputs.jsonl --responses queue/responses.jsonl --out score.json',bare=True)
    train='neural_train_cli.py --config configs/diagnostic-sft.json --out runs/my-sft'
    call('routes',train+' --until 5')
    call('routes',train+' --until 12 --resume')
    call('routes','neural_infer.py --model runs/my-sft/model.pt --inputs '+DATA+' --out results/my-sft')
    call('routes','score_cli.py --inputs '+DATA+' --responses results/my-sft/responses.jsonl --out results/my-score.json',bare=True)
    assert all(digest(p)==h for p,h in files.items())
    versions=subprocess.check_output([str(python),'-I','-B','-c',
            'import sys,numpy,torch;print(sys.version.split()[0],torch.__version__,numpy.__version__)'],env=env,cwd=work,text=True)
    write(work/'run.json',dict(script=digest(Path(__file__)),python_torch_numpy=versions.strip(),packages=receipt,
             transfers=inputs,calls=calls,unchanged=len(files)))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Use ordinary mode')
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(strict=True))
