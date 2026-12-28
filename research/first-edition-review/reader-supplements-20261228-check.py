"""Read the selected files from the temporary projected tree. No second repository and no hard links."""
from importlib import import_module
from pathlib import Path
import os
import shutil
import subprocess
import re
from part17_reader_zip import ROOT,HERE,digest,read

builder=import_module('reader-paired-20261228-build')
h=builder.history
SELF=Path(__file__).resolve()


def select(view,old,files,changes):
    names=builder.baseline_names(h.p.step.files(view,h.START),old)
    latest=h.his.transitions(h.git(ROOT,*h.his.RAW[:-1],h.BASE+'..'+changes[-1][0]))
    assert latest[-len(changes):]==changes
    names.update(p for _,rows in latest for p,*_ in rows)
    names.update(p for p in files if p.startswith('labs/94-task-state/') and '/results/' not in p)
    assert all(p in names for p in files if p.split('/')[0] in ['docs','scripts','tests','licenses','publishing','.github'])
    assert not names & h.pr.clips and names<=files.keys()
    assert 'research/first-edition-review/message-visibility-20261228.py' in names
    return names


def run(work,view,old,files,projection,changes,cpu):
    names=select(view,old,files,changes)
    dest=work/'inputs'
    assert not dest.exists() and not dest.is_relative_to(ROOT)
    tip=projection['tip']
    h.git(view,'worktree','add','--detach','--no-checkout',str(dest),tip)
    assert (dest/'.git').is_file() and h.git(dest,'rev-parse','HEAD').decode().strip()==tip
    assert not h.git(dest,'remote') and not (dest/'.references').exists()
    h.git(dest,'read-tree',tip)
    total=0
    with h.pr.voice.batch(view) as fetch:
        for name in sorted(names):
            out=dest/name
            assert out.resolve().is_relative_to(dest) and not out.exists() and '\\' not in name
            assert not name.startswith(('.git/','node_modules/','.references/'))
            data=fetch(files[name][1],'blob')
            out.parent.mkdir(exist_ok=True,parents=True)
            with out.open('xb') as stream:
                stream.write(data)
            total+=len(data)
    assert digest(dest/h.p.MANIFEST)==projection['table']
    assert not (dest/'.references').exists() and (dest/'.git').is_file()
    print('local inputs',len(names),total,flush=True)
    env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE')}
    env['npm_config_offline']='true'
    env['GIT_CONFIG_NOSYSTEM']='1'
    env['GIT_CONFIG_GLOBAL']=os.devnull
    py=[str(cpu),'-I','-B','-X','utf8']
    def execute(title,args):
        proc=subprocess.run(args,cwd=dest,capture_output=True,env=env,timeout=600)
        text=(proc.stdout+proc.stderr).decode('utf8','replace')
        print(title,proc.returncode,flush=True)
        if proc.returncode:
            lines=[s[:180] for s in text.splitlines() if re.search(r'not ok|error:|ENOENT|Error|^FAIL|^  File|^✖',s)]
            raise RuntimeError(title,lines[:14],text[-480:])
        return text
    copies=execute('record-copies',py+['scripts/verify-records.py'])
    assert all(s in copies for s in (tip,'4205','读者副本','250'))
    execute('install',[shutil.which('npm.cmd'),'ci','--offline','--ignore-scripts','--no-audit','--no-fund'])
    text=execute('tests',['node','--test','--test-reporter=tap','--test-concurrency=2','tests/*.test.mjs'])
    assert all('# '+k in text.splitlines() for k in ['tests 889','pass 889','fail 0','cancelled 0','skipped 0','todo 0'])
    for marker in ('Lab94 新任务的三种写法','从组件实际显示的原文','第 1310 课区分访问地址',
                   'offline additions match release bytes','browser and CPU evidence identify exactly',
                   'only the four exact earlier downloads','all revised sidecars'):
        assert sum(s.startswith('ok ') and marker in s for s in text.splitlines())==1,marker
    tool=execute('publishing',[str(cpu),'-B','-X','utf8','-m','unittest','discover','-s','publishing'])
    assert 'Ran 28 tests' in tool and tool.strip().endswith('OK')
    records=execute('messages',py+['research/first-edition-review/message-visibility-20261228.py'])
    assert 'ed40642f9c38e26abb69e563d535e7c3d96af6f2685116d8053ec32fccfbe8e7' in records
    notices=execute('notices',py+['scripts/experiment-notices.py'])
    assert '201 Counter' in notices and 'history 20' in notices
    for path in names:
        current=dest/path
        assert current.stat().st_nlink==1 and h.trial.identify('blob',current.read_bytes())==files[path][1],path
    return dict(selected=len(names),bytes=total,names=h.trial.summary(p+'\t'+files[p][1] for p in names),
                tests=889,publishing=28,active=201,history=20,displays=6,clean=True,
                offlineInstall=True,siteBuild=False,linkedWorktree=True,records=4205)
