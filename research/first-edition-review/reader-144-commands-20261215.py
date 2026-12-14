"""Run the 17 reader commands in page order, keeping the reference files untouched."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import os
import re
import subprocess
import sys

from part17_reader_zip import ROOT,digest,read,write

packages=import_module('reader-144-145-20261215')
PAGE=ROOT/'docs/zh-cn/labs/proof-population.md'
ID='144-proof-population'
PROGRAM='dbc7de8b4e1b40439eba9c4f8b3c662563b3373364dcffe306407d18fccf9741'


def blocks():
    raw='\n'.join(re.findall(r'```bash\n(.*?)\n```',PAGE.read_text(encoding='utf8'),re.S))
    assert sha256(raw.encode()).hexdigest()==PROGRAM
    lines=raw.splitlines()
    assert len({l.split('--out ')[1].split()[0] for l in lines})==len(lines)==17
    return lines


def run(out,python):
    assert __debug__ and not out.is_relative_to(ROOT)
    cmds=blocks()
    out.mkdir()
    work,log=packages.extract(ID,out)
    env={**os.environ,'CUDA_VISIBLE_DEVICES':'','PYTHONNOUSERSITE':'1','PYTHONUTF8':'1'}
    env.pop('PYTHONPATH',None)
    env.pop('PYTHONOPTIMIZE',None)
    original=packages.walk(work)
    assert [c.split()[2:] for c in cmds[6:16]]==[args for _,args,_,_ in packages.commands(ID,log)]
    statuses=[]
    for i,cmd in enumerate(cmds,1):
        exe,*args=cmd.split()
        assert exe=='python' and args[0]=='-B' and args[1] in original
        dest=args[args.index('--out')+1]
        assert dest.startswith('my-') and not (work/dest).exists()
        run=subprocess.run([str(python),*args],cwd=work,env=env,capture_output=True,timeout=300)
        (out/f'{i:02}.log').write_bytes(run.stdout+run.stderr)
        print(i,dest,run.returncode,flush=True)
        assert run.returncode==0 and (work/dest).is_dir(),run.stderr[-350:]
        statuses.append(dict(dest=dest,exit=run.returncode))
    after=packages.walk(work)
    assert {k:h for k,h in after.items() if not k.startswith('my-')}==original
    write(out/'commands.json',dict(script=digest(Path(__file__)),input=PROGRAM,unchanged=len(original),
                                  new_files=len(after)-len(original),calls=statuses))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(strict=True))
