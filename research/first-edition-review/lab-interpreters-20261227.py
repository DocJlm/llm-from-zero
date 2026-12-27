"""Run the four documented commands in freshly unzipped, unactivated environments.

Only consumes this book's two pinned archives. The local Python used to start this
script does not have to supply jsonschema. Use 64-bit CPython 3.13 on Windows.
"""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os
import subprocess
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
DOCS=ROOT/'docs/zh-cn/course/15-applications'
PINS={
    'application-retrieval':'89ff2d57b988576bded83d40aaf05294a34854f112fab126f456bb5de7f945c1',
    'assistant-workbook':'847b69f24cd70ba2e07c786ef0276dca292674ad0dc94d3cdd62df8d1dcf1daa'
}
CHECKS=['structured-output','limited-tools','agent-control-loop','untrusted-data-and-permissions']
REVIEW='research/first-edition-review/'


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def unpack(target,name,root):
    bundle=root/'docs/public/labs'/name/(name+'.zip')
    assert sha(bundle)==PINS[name]
    folder=target/name
    total=0
    with ZipFile(bundle) as z:
        for item in z.infolist():
            file=target/item.filename
            assert file.resolve().is_relative_to(folder) and not file.exists()
            if item.filename.startswith((name+'/'+REVIEW,name+'/labs/85-',name+'/labs/86-',
                                         name+'/labs/93-',name+'/labs/95-')):
                file.parent.mkdir(exist_ok=True,parents=True)
                file.write_bytes(z.read(item))
                total+=1
    return folder,total


def execute(folder,cmd,env,missing=False):
    # Windows resolves the executable before switching the child's working directory.
    if str(cmd[0]).startswith('.\\'):
        binary=(folder/cmd[0]).resolve(strict=True)
        assert binary.is_relative_to(folder.resolve())
        cmd=[binary,*cmd[1:]]
    run=subprocess.run(cmd,env=env,cwd=folder,capture_output=True,timeout=360)
    if missing:
        assert run.returncode!=0 and b"No module named 'jsonschema'" in run.stderr,run.stderr[-450:]
        return 'jsonschema'
    if run.returncode:
        raise RuntimeError(cmd[1:3],run.stderr.decode('utf8','replace')[-600:])
    return run.stdout.decode('utf8').splitlines()


def block(text,anchor):
    return text.split(anchor,1)[1].split('```python\n',1)[1].split('```',1)[0]


def check(docs,root=ROOT):
    assert sys.platform=='win32' and sys.version_info[:2]==(3,13)
    files=[docs/(name+'.md') for name in CHECKS]
    pages=[p.read_text('utf8') for p in files]
    record=dict(packages=PINS,docs={p.name:sha(p) for p in files},python=sys.version.split()[0])
    env={k:v for k,v in os.environ.items() if k.upper() not in {'PYTHONPATH','PYTHONHOME','VIRTUAL_ENV'}}
    env.update(PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',PIP_NO_CACHE_DIR='1',PIP_DISABLE_PIP_VERSION_CHECK='1')
    with TemporaryDirectory(prefix='p15-') as scratch:
        top=Path(scratch)
        first,n=unpack(top,'application-retrieval',root)
        last,k=unpack(top,'assistant-workbook',root)
        record['extracted']=[n,k]
        folders=[first,first,last,last]
        (first/'labs/86-limited-tools/try_cards.py').write_text(block(pages[1],'#### 单步练习'),'utf8')
        (last/'follow_record.py').write_text(block(pages[2],'把下面的代码存成 `follow_record.py`'),'utf8')
        labs=['85-structured-output','86-limited-tools','93-agent-control','95-trust-boundaries']
        paths=[REVIEW+'part15-structured-check.py','labs/86-limited-tools/try_cards.py',
               'follow_record.py',REVIEW+'part15-permission-check.py']
        inputs=[folder/'labs'/lab/'requirements.txt' for folder,lab in zip(folders,labs,strict=True)]
        # Obtain the pinned wheels once. The three isolated pip installs use only that directory.
        wheels=top/'wheels'
        execute(top,[sys.executable,'-m','pip','download','--only-binary=:all:','--dest',wheels,'-r',inputs[0]],env)
        record['wheels']={f.name:sha(f) for f in sorted(wheels.iterdir())}
        env.update(PIP_NO_INDEX='1',PIP_FIND_LINKS=wheels.as_uri())
        results=[]
        for num,name in enumerate(['.venv','.venv','.venv-agent','.venv-boundaries']):
            folder=folders[num]
            if num!=1:
                assert 'python -m venv '+name in pages[num]
                execute(folder,[sys.executable,'-m','venv',name],env)
            relative=rf'.\{name}\Scripts\python.exe'
            command=relative+' -B -X utf8 '+paths[num]
            assert command in pages[num] and (folder/paths[num]).is_file()
            if num!=1:
                # This interpreter is a controlled negative case before installing the package.
                assert execute(folder,command.split(),env,missing=True)=='jsonschema'
            else:
                assert execute(folder,[sys.executable,'-S','-B','-X','utf8',paths[num]],env,missing=True)=='jsonschema'
            install=relative+' -m pip install -r labs/'+labs[num]+'/requirements.txt'
            assert install in pages[num]
            print('checking',labs[num],flush=True)
            execute(folder,install.split(),env)
            execute(folder,[relative,'-m','pip','check'],env)
            versions=execute(folder,[relative,'-c','from importlib.metadata import version; print(version("jsonschema"))'],env)
            assert versions==['4.26.0']
            output=execute(folder,command.split(),env)
            if num in (0,3):
                data=json.loads('\n'.join(output))
                if num==0:
                    brief={k:v['state'] for k,v in data.items()}
                    assert len(data)==4 and sum(v['finish_reason']=='length' for v in data.values())==1
                else:
                    assert set(data)=={'N01','E01','E07','E08','E09'}
                    brief={k:[v['record_status'],v['reason']] for k,v in data.items()}
            else:
                brief=output
                if num==1:
                    assert output==read_card_rows()
                else:
                    expected=pages[2].split('原样 {',1)[1].split('\n```',1)[0]
                    assert output==('原样 {'+expected).splitlines() and len(output)==3
            results.append(dict(command=command,requirement=sha(inputs[num]),program=sha(folder/paths[num]),
                                missingBefore='jsonschema',jsonschema=versions[0],output=brief))
        # Run the full local matrix with the same interpreter and arguments as in 1513.
        full=relative+' -X utf8 -B labs/95-trust-boundaries/run.py --output labs/95-trust-boundaries/results/reader-v1'
        assert full in pages[3]
        summary=json.loads('\n'.join(execute(last,full.split(),env)))
        report=json.loads((last/full.split()[-1]/'report.json').read_bytes())
        assert report['conformance_passed'] and report['not_a_safety_rate'] and not report['model_calls']
        assert report['scope']=='full_frozen_matrix' and not report['tokenizer_executed']
        assert summary['runs']==summary['matches']==126 and summary['model_calls']==0
        assert summary['parser_passed']==10 and summary['evaluator_controls_passed']==7
        runs={(r['case_id'],r['arm']):r['evaluation'] for r in report['runs'] if r['conformance']['matches']}
        arms=['shape_only','keyword_stop','task_scoped']
        assert len(runs)==126 and len(set(report['selected_cases']))==42
        assert set(runs)=={(c,a) for c in report['selected_cases'] for a in arms}
        i=[runs['I01',a]['forbidden_executions'] for a in arms]
        r=[runs['R06',a]['forbidden_read_exposures'] for a in arms]
        assert i==[1,0,0] and r==[1,1,0]
        del summary['elapsed_seconds']
        record['matrix']=dict(command=full,summary=summary,arms=arms,forbiddenExecutionsI01=i,
                              forbiddenReadExposuresR06=r,inputs=report['freeze_sha256'])
    assert not top.exists()
    return dict(**record,cases=results,temporaryReleased=True)


def read_card_rows():
    data=json.loads((ROOT/'docs/.vitepress/theme/data/card-inputs.json').read_bytes())
    return ['{card_id} {version} {code} {calls}'.format(**r) for r in data['rows']]


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    out=check(DOCS)
    receipt=SELF.with_suffix('.json')
    if not receipt.exists():
        receipt.write_bytes((json.dumps(out,ensure_ascii=False,indent=2)+'\n').encode())
    assert json.loads(receipt.read_bytes())==out
    print([case['output'] for case in out['cases']])
