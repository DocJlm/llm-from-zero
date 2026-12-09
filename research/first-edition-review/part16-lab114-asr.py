"""Use the two locally reviewed speech clips through the installed CLI. No downloaded or bundled audio."""
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
from tempfile import mkdtemp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT/'.references/part16-evidence'
HOME = Path((WORK/'latest.txt').read_text(encoding='utf8'))
APP = HOME/'install/.venv-evidence/Scripts/llm-evidence.exe'
SPEECH = HOME/'speech/Scripts/llm-evidence.exe'
LAB = ROOT/'labs/114-multimodal-evidence'
BUNDLE = LAB/'results/material-b-bundle-v1'
LOCK = LAB/'whisper-model-lock-v1.json'
SOURCE = ROOT/'.references/multimodal-audio/whisper/code'
WEIGHTS = ROOT/'.references/part16-audio/tiny.pt'
OUTPUT = HERE/'part16-lab114-speech'
TASK = 'listen-denominators'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path,value):
    path.write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())


def run(folder, kind, action, request=None, expected=0):
    args = [SPEECH if kind=='asr' else APP, kind,action,'--workspace',folder/'study']
    if request is not None:
        src=folder/f'{kind}-{action}.json'
        write(src,request)
        args += ['--request',src]
    if kind=='asr' and action=='run':
        args += ['--source-dir',SOURCE,'--weights',WEIGHTS]
    env = {k:v for k,v in os.environ.items() if k.upper() not in ['PYTHONPATH','PYTHONHOME']}
    env.update(PYTHONUTF8='1', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
               HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    p = subprocess.run(args, cwd=folder, capture_output=True, env=env, timeout=300)
    with (folder/'commands.jsonl').open('a', encoding='utf8') as f:
        f.write(json.dumps(dict(command=[kind,action],request=request,exit=p.returncode,
                 stdout=p.stdout.decode('utf8','replace'),stderr=p.stderr.decode('utf8','replace')),
                 ensure_ascii=False)+'\n')
    if p.returncode!=expected:
        raise ValueError((kind,action,p.returncode,p.stdout[-260:],p.stderr[-350:]))
    reply=json.loads(p.stdout)
    return reply.get('result',reply)


def main():
    folder = Path(mkdtemp(prefix='transcribe-',dir=HOME))
    (WORK/'speech.txt').write_text(str(folder),encoding='utf8')
    catalog = digest(BUNDLE/'catalog.json')
    reference = read(HERE/'part16-lab114-material.json')
    assert catalog==reference['catalog_sha256']
    env = read(HERE/'part16-lab114-speech-env.json')
    assert digest(LOCK)==env['source_lock'] and digest(WEIGHTS)==env['weights_sha256']
    assert all(digest(SOURCE/item['name'])==item['sha256'] for item in read(LOCK)['files'])
    assert read(HERE/'part16-lab114-installed.json')['version']=='0.1.0.dev2'
    cli = lambda action, body=None: run(folder,'workspace',action,body)
    cli('init')
    cli('enable')
    cli('task',dict(task_id=TASK,title='两个分母与一次更正',operation_id='create-task'))
    cli('adopt',dict(folder=str(BUNDLE),catalog_sha256=catalog,expected_state_revision=0,operation_id='adopt-b'))
    OUTPUT.mkdir(exist_ok=True)
    report = dict(source_sha256=digest(Path(__file__)), environment_sha256=digest(HERE/'part16-lab114-speech-env.json'),
                  review_sha256=digest(HERE/'part16-lab114-material.json'), catalog=catalog, runs={})
    for key in ('B5','B6'):
        view = key+'-full'
        speech = reference['prior_user_review_bound_to'][key]
        request = dict(task_id=TASK,bundle_id=catalog,view_id=view,operation_id='transcribe-'+key,
                       settings=dict(device='cpu',fp16=False,language='zh',seed=20261019))
        result = run(folder,'asr','run',request)
        rid = result['receipt']['result']['run_id']
        assert result['action']=='executed_once' and result['receipt']['result']['state']=='transcript_ready'
        status = run(folder,'asr','status',dict(run_id=rid))
        repeat = run(folder,'asr','run',request)
        assert repeat['action']=='existing_operation_no_execution' and repeat['receipt']['result']['run_id']==rid
        assert run(folder,'asr','status',dict(run_id=rid))==status
        raw = status['result']
        info = raw['report']
        derived = status['derivation']
        assert info['asr_execution']=='returned' and info['model_loaded'] and info['weight']['sha256']==digest(WEIGHTS)
        assert info['preflight']['source_identity']['sha256']==speech['sha256']
        assert raw['raw_sha256']==derived['asr_response_sha256'] and derived['origin']=='asr_model'
        assert derived['source_selector']==dict(kind='audio',units='sample_frame',interval=[0,speech['frames']])
        # Obtain the exact stored response with the installed read-only workspace interface.
        body = subprocess.check_output([SPEECH.with_name('python.exe'),'-I','-c',
            "import base64,sys;from llm_evidence_assistant.workspace_asr_v1 import ASRWorkspace;"
            "a=ASRWorkspace(sys.argv[1]);r=a.read_asr(sys.argv[2],'response.raw');"
            "a.close();sys.stdout.buffer.write(base64.b64decode(r['body_base64']))",folder/'study',rid], cwd=folder,timeout=30)
        assert sha256(body).hexdigest()==raw['raw_sha256'] and json.loads(body)['text']==derived['text']
        (OUTPUT/(key+'-response.json')).write_bytes(body)
        write(OUTPUT/(key+'-report.json'),info)
        report['runs'][key]=dict(request=request, run_id=rid, origin=derived['origin'],
              raw_sha256=raw['raw_sha256'], report_sha256=digest(OUTPUT/(key+'-report.json')),
              derivation=derived, same_operation_no_second_execution=True, clip_sha256=speech['sha256'])
        print(key,derived['text'],flush=True)
    write(OUTPUT/'asr.json',report)


if __name__=='__main__':
    main()
