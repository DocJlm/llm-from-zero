"""Replay the frozen adaptation labs in a disposable, sparse-checkout-independent reader tree."""
from argparse import ArgumentParser
from hashlib import sha1, sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

SELF = Path(__file__).resolve()
OUT = SELF.with_suffix('.json')
ROOT = SELF.parents[2]
BASE = 'e6b12415a3bf1467e0106a6d641e4e0235577757'
BUNDLE = 'docs/public/labs/finetuning-experiments/finetuning-experiments.zip'
LOCK = '705cb4f54ac0b33c220aa1302239c26d7f308717505505b0c0b889efae7365a8'
PLAN = '85e29f5d8cfb68f62bc5ec922f69312dd6374b91bcd97b949d0bd6b4f7d7dba5'


def sha(b):
    return sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def frozen():
    raw = git('show', BASE+':'+BUNDLE)
    assert sha(raw) == LOCK
    plan = SELF.with_name('part10-archives.json').read_bytes()
    assert sha(plan) == PLAN
    old = json.loads(plan)
    manifest = json.loads(SELF.with_name('part10-bundle.json').read_bytes())
    assert old['archive_sha256'] == manifest['sha256'] == LOCK
    assert manifest['archive'] == BUNDLE and manifest['bytes'] == len(raw)
    with ZipFile(BytesIO(raw)) as z:
        assert len(z.namelist()) == len(set(z.namelist())) == 104 and z.testzip() is None
        assert all(s.startswith('finetuning-experiments/') for s in z.namelist())
        files = {s.split('/',1)[1]:z.read(s) for s in z.namelist()}
    assert {k:sha(b) for k,b in files.items()} == manifest['members']
    tracked = sorted(set(files) - {'START.txt'})
    assert len(tracked) == 103
    for version in (BASE, 'HEAD'):
        rows = git('ls-tree','-rz',version,'--',*tracked).split(b'\0')[:-1]
        tree = {r.split(b'\t')[1].decode():r.split(b'\t')[0].split()[-1] for r in rows}
        assert set(tree) == set(tracked)
        for name in tracked:
            b = files[name]
            assert tree[name] == sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest().encode(), name
    assert git('rev-parse','HEAD:'+BUNDLE) == git('rev-parse',BASE+':'+BUNDLE)
    return old, files


def diff(a,b,path=''):
    if type(a) is not type(b):
        return [path]
    if isinstance(a,dict):
        return sum(([path+k] if k not in a or k not in b else diff(a[k],b[k],path+k+'/')
                    for k in sorted(a.keys()|b.keys())),[])
    if isinstance(a,list):
        if len(a)!=len(b):
            return [path]
        return sum((diff(x,y,path+str(i)+'/') for i,(x,y) in enumerate(zip(a,b))),[])
    return [] if a==b else [path.rstrip('/')]


def compare(root,files,old):
    outputs = {}
    my = root/'my'
    for k,file in zip(('53','54','55','56','57'),
                      ('53/report.json','comparison/report.json','55/report.json','56/report.json','57/holdout/holdout.json')):
        ref = old['reports'][k]['reference_sha256']
        original, = [b for b in files.values() if sha(b)==ref]
        fresh = (my/file).read_bytes()
        fields = diff(json.loads(fresh),json.loads(original))
        assert fields == old['reports'][k]['differing_fields'], (k,fields[:10])
        if not fields:
            assert fresh == original
        outputs[k] = dict(reference=ref, fresh=sha(fresh), differences=fields)
    gate = (my/'57/holdout/started.json').read_bytes()
    assert json.loads((my/'57/holdout/holdout.json').read_bytes())['gate_sha256']==sha(gate)
    gate_selection = (my/'57/holdout/selection.json').read_bytes()
    assert gate_selection == (my/'57/validation/selection.json').read_bytes()
    assert gate_selection == files['labs/57-model-merging/results/reference-v1/validation/selection.json']
    assert json.loads(gate)['selection_sha256']==sha(gate_selection)
    assert diff(json.loads(gate),json.loads(files['labs/57-model-merging/results/reference-v1/holdout/started.json']))==['created_utc']
    dpo = json.loads((my/'55/report.json').read_bytes())
    times = dpo['oracle']['parameter_differences']['per_tensor']
    assert len(times)==17 and all(r['seconds']>0 for r in times.values())
    training = {}
    for name in ('full','assistant'):
        reference = json.loads(files[f'labs/54-small-sft/outputs/{name}-v1/report.json'])
        report = json.loads((my/name/'report.json').read_bytes())
        field = 'elapsed_seconds_training_and_scheduled_evaluation'
        assert diff(reference,report)==[field] and report[field]>0
        assert len(report['history'])==report['step']==240
        training[name] = {k:report[k] for k in ('selected_step','trained_input_presentations','trained_scored_target_presentations','selected_model_tensor_sha256')}
    selection = (my/'comparison/selection-before-heldout.json').read_bytes()
    assert sha(selection)==json.loads((my/'comparison/report.json').read_bytes())['selection_file_sha256']
    assert json.loads(selection)['models']==old['lab54_selected_weights_identical']
    results = {}
    for f in ('verification','saved-verification'):
        r=json.loads((my/(f+'.json')).read_bytes())
        assert r['comparison_report_sha256']==outputs['54']['fresh' if f=='verification' else 'reference']
        common = {k:r[k] for k in old['lab54_verification']}
        assert common == old['lab54_verification']
        assert set(r['resume'])==set(old['restore_steps'])
        for name,row in r['resume'].items():
            assert len(row['new_process_commands_executed_now'])==2
            assert row['overwrite_rejected'] and row['repeated_restore_does_not_mutate_input']
            assert sorted(row['steps'],key=int)==old['restore_steps'][name]
            assert all(t['all_checkpoint_state_equal'] for t in row['steps'].values())
        results[f]=dict(common=common, checkpoints={n:a['steps'] for n,a in r['resume'].items()})
    checks=json.loads((my/'54-checks.json').read_bytes())
    assert checks['tests_run']==13 and not any(checks[k] for k in ('skipped','errors','failures'))
    return dict(reports=outputs, training=training, sft=results, selection=sha(gate_selection), gate=sha(gate))


def run(old,files):
    assert sys.version.split()[0]=='3.12.10'
    import torch
    assert str(torch.__version__)==old['environment']['torch']=='2.8.0+cpu'
    env=dict(os.environ, PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1', OMP_NUM_THREADS='1',
             MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', PYTHONUTF8='1', PYTHONIOENCODING='utf8')
    env['PYTHONPATH']=os.pathsep.join(i for i in env.get('PYTHONPATH','').split(os.pathsep) if i and Path(i).resolve()!=SELF.parent)
    with TemporaryDirectory(prefix='adapt10-') as tmp:
        root=Path(tmp).resolve()
        for name,b in files.items():
            p=(root/name).resolve()
            assert p.is_relative_to(root)
            p.parent.mkdir(exist_ok=True,parents=True)
            with p.open('xb') as f:
                f.write(b)
        rows=[]
        for lab,commands in old['commands'].items():
            for line in commands:
                command=line['command']
                assert command.split()[0] in files
                print('run',command, flush=True)
                proc=subprocess.run([sys.executable,'-B','-X','utf8',*command.split()], cwd=root,env=env,capture_output=True)
                if proc.returncode:
                    raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[-1800:])
                rows.append(dict(lab=lab, command=command, exit=proc.returncode, stdout=sha(proc.stdout), stderr=sha(proc.stderr)))
        oracle=json.loads(proc.stdout)
        assert oracle==old['lab57_oracle']
        assert all((root/name).read_bytes()==b for name,b in files.items())
        metrics=compare(root,files,old)
    assert not root.exists()
    return dict(revision=BASE, driver=sha(SELF.read_bytes()), plan=PLAN, archive=LOCK, members=len(files),
                python=sys.version.split()[0], torch=str(torch.__version__), commands=rows, oracle=oracle,
                released=True, **metrics)


def verify(result,old):
    assert result['driver']==sha(SELF.read_bytes()) and result['archive']==LOCK and result['plan']==PLAN
    assert result['revision']==BASE and result['released'] and result['members']==104
    assert result['python']=='3.12.10' and result['torch']=='2.8.0+cpu'
    assert len(result['commands'])==24
    assert [(r['lab'],r['command'],r['exit']) for r in result['commands']]==[
        (k,r['command'],0) for k,rows in old['commands'].items() for r in rows]
    assert result['oracle']==old['lab57_oracle']
    assert set(result['reports'])==set(old['reports'])
    for k,ref in old['reports'].items():
        rpt=result['reports'][k]
        assert rpt['differences']==ref['differing_fields'] and rpt['reference']==ref['reference_sha256']
        assert len(bytes.fromhex(rpt['fresh']))==32
        if not rpt['differences']:
            assert rpt['fresh']==rpt['reference']
    for name,step,budget in [('full',100,21040),('assistant',40,6600)]:
        r=result['training'][name]
        assert r['selected_step']==step and r['trained_input_presentations']==21040 and r['trained_scored_target_presentations']==budget
    for key in ('verification','saved-verification'):
        x=result['sft'][key]
        assert x['common']==old['lab54_verification']
        for name,steps in old['restore_steps'].items():
            row=x['checkpoints'][name]
            assert sorted(row,key=int)==steps and all(r['all_checkpoint_state_equal'] for r in row.values())
    print('Lab53 to Lab57, 24 commands, 2 x 2 x 4 checkpoint comparisons, 104 members, temporary tree released')


if __name__=='__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    parser=ArgumentParser()
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    old,files=frozen()
    if args.record and OUT.exists():
        raise FileExistsError(OUT)
    if args.run or args.record:
        result=run(old,files)
        verify(result,old)
        if args.record:
            with OUT.open('x',encoding='utf8',newline='\n') as f:
                f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    else:
        verify(json.loads(OUT.read_bytes()),old)
