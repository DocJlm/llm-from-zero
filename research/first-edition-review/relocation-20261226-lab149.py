"""Replay the exact Lab149 download at two new locations. No archive edits or remote operations."""
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path, PurePosixPath
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PUBLIC=ROOT/'docs/public'
LAB='149-index-reuse'
REL=f'labs/{LAB}/index-reuse-v1.zip'
BUNDLE=PUBLIC/REL
CMD=['verify-workflow.py','--data','data-v1','--out','workflow-check']


def sha(file):
    return sha256(file.read_bytes()).hexdigest()


def read(file):
    return json.loads(file.read_bytes())


def extract(z,dest,omit):
    skipped=[]
    checked=0
    for item in z.infolist():
        path=PurePosixPath(item.filename)
        assert path.parts[0]==LAB and not {'..','.'}.intersection(path.parts)
        assert '\\' not in item.filename and ':' not in item.filename
        assert (dest/path).resolve().is_relative_to(dest)
        if item.is_dir():
            continue
        if item.filename.startswith(LAB+'/isolation-v1/') and path.name.endswith('-spec.json'):
            assert z.read(item)==(PUBLIC/'labs'/path).read_bytes()
            if omit:
                skipped.append(path.name)
                continue
        if path.suffix=='.py':
            assert z.read(item)==(ROOT/'labs'/path).read_bytes()
            checked+=1
        assert not (dest/path).exists()
        z.extract(item,dest)
    assert sorted(skipped)==(['generate-spec.json','train-spec.json'] if omit else [])
    assert checked>=20
    return checked


def one(where,omit):
    with TemporaryDirectory(prefix='移动 抽查-' if omit else 'local-',dir=where) as name:
        dest=Path(name).resolve()
        with ZipFile(BUNDLE) as z:
            checked=extract(z,dest,omit)
        folder=dest/LAB
        run=folder/'workflow-check'
        env={k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONHOME','PYTHONPATH')}
        env.update(OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1',CUDA_VISIBLE_DEVICES='',
                   HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
        before={p.relative_to(folder):sha(p) for p in folder.rglob('*') if p.is_file()}
        assert 'python '+' '.join(CMD) in (folder/'README.md').read_text('utf8')
        print('run',omit,len(before),checked,flush=True)
        p=subprocess.run([sys.executable,'-B','-X','utf8',*CMD],cwd=folder,env=env,
                         capture_output=True,timeout=900)
        if p.returncode:
            print(p.stdout.decode('utf8','replace')[-600:],p.stderr.decode('utf8','replace')[-600:])
            for log in sorted(run.rglob('*.log')):
                tail=log.read_text('utf8',errors='replace')[-600:]
                if 'Error' in tail:print(log.name,tail[-330:])
            p.check_returncode()
        result=read(run/'workflow-results.json')
        assert all(result[k] for k in ('passed','train_payload_exact','train_metrics_exact',
                    'generation_payload_exact','output_bytes_exact','actual_read_isolation','expected_refusal'))
        assert result['GPU_calls']==0 and result['train_updates']==2 and result['train_pause']==1
        assert result['new_optimizer_updates']==5
        assert all(Path(path).resolve().parent==folder for path in result['sources'])
        assert all(sha(folder/path)==h for path,h in before.items())
        assert all(path.relative_to(folder) in before or path.is_relative_to(run)
                   for path in folder.rglob('*') if path.is_file())
        events=[]
        for r in result['commands']:
            assert r['exit_code']==r['expected_exit_code']
            assert Path(r['command'][4]).parent==folder
            events.append([r['name'],r['exit_code']])
        assert len(events)==9 and events[-1]==['overwrite-refused',1]
        roles={}
        for role in ['train','generate']:
            parent=run/'isolation'
            spec=read(parent/(role+'-spec.json'))
            assert Path(spec['data'])==folder/'data-v1'
            assert Path(spec['script'])==folder/(role+'.py')
            assert Path(spec['audit'])==parent/(role+'-audit.json')
            paths=[Path(s) for s in spec['args'] if Path(s).is_absolute()]
            assert len(paths)==(3 if role=='generate' else 2)
            assert all(p.is_relative_to(folder) for p in paths)
            if role=='generate':
                assert paths[1]==run/'train-full/checkpoint.pt'
            check=read(parent/(role+'-audit.json'))
            assert check['passed'] and check['actual_cli_completed']
            assert check['deliberate_denied_probe']==['answers.jsonl']
            assert check['post_probe_protected_reads']==0
            assert set(check['actual_reads'])==set(check['allowed'])
            roles[role]=dict(argumentPaths=[p.relative_to(folder).as_posix() for p in paths],
                actualReads=check['actual_reads'],denied=check['deliberate_denied_probe'])
        output=run/'generate-full/outputs.jsonl'
        assert output.read_bytes()==(run/'generate-resumed/outputs.jsonl').read_bytes()
        evidence=dict(events=events,roles=roles,training=result['train_payload_sha256'],
            generation=result['generation_payload_sha256'],output=sha(output),requests=result['generation_requests'],
            tokens=result['generation_tokens'],updates=result['new_optimizer_updates'],gpu=result['GPU_calls'])
        summary=dict(omittedOldSpecs=omit,sourceFiles=len(before),scriptsCompared=checked,
                     inputUnchanged=True,evidence=evidence)
    assert not dest.exists()
    print('verified',omit,evidence['requests'],evidence['tokens'],flush=True)
    return summary


def main(parent):
    checksums={n:h for h,n in [s.split('  ',1) for s in (PUBLIC/'labs/archive-checksums.txt').read_text().splitlines()]}
    assert sha(BUNDLE)==checksums[REL]
    rows=[one(parent,omit) for omit in [False,True]]
    assert rows[0]['evidence']==rows[1]['evidence'] and sha(BUNDLE)==checksums[REL]
    result=dict(program=sha(SELF),download=REL,sha256=checksums[REL],command=CMD,python=platform.python_version(),
                torch=version('torch'),numpy=version('numpy'),runs=rows,identical=True,temporaryRemoved=True)
    dest=SELF.with_suffix('.json')
    if dest.exists():
        assert read(dest)==result
    else:
        dest.write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+'\n').encode())


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Assertions required')
    main(Path(sys.argv[1]).resolve(strict=True))
