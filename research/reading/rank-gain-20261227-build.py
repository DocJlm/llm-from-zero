"""Build only inside a temporary directory from a verified, LF-preserving checkout of NIST trec_eval."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
import subprocess
import sys
import re

SELF=Path(__file__).resolve()
TRIAL=SELF.with_name('rank-gain-20261227.py')
SPEC=SELF.with_suffix('.json')


def sha(b):return sha256(b).hexdigest()


def verify(src):
    plan=json.loads(SPEC.read_bytes())
    assert sha(TRIAL.read_bytes())==plan['analysis']
    assert sha(SELF.read_bytes())==plan['driver']
    with TemporaryDirectory(prefix='compare-trec-') as d:
        root=Path(d).resolve()
        for dest,row in plan['sources'].items():
            raw=(src/row['path']).read_bytes()
            assert sha(raw)==row['sha256'],dest
            local=root/dest
            assert local.resolve().is_relative_to(root)
            local.parent.mkdir(parents=True,exist_ok=True)
            local.write_bytes(raw)
        mk=(root/'Makefile').read_text('utf8')
        c=re.findall(r'\b[\w]+\.c\b',mk.split('TOP_SRCS =')[1].split('SRCS = $(TOP_SRCS)')[0])
        assert len(set(c))==len(c)==75
        args=['gcc','-std=gnu11','-O1','-I.','-DVERSIONID="10.0-rc3"',*c,
              'mman-win32/mman.c','ya_getopt/ya_getopt.c','-lm','-o','trec_eval.exe']
        assert args==plan['compile']
        print('verified',len(plan['sources']),flush=True)
        result=subprocess.run(args,cwd=root,timeout=220,capture_output=True,check=True)
        exe=root/'trec_eval.exe'
        check=subprocess.run([exe,'qrels.test','results.test'],cwd=root,capture_output=True,timeout=24,check=True)
        raw=check.stdout.replace(b'\r\n',b'\n')
        assert not check.stderr and raw==(root/'out.test').read_bytes().replace(b'\r\n',b'\n')
        assert sha(raw)==plan['example']
        (root/'build.json').write_text(json.dumps(dict(code=check.returncode,same=True,exe=sha(exe.read_bytes()),
                                      result=sha(raw),warnings=len(result.stderr))),'utf8')
        (root/'received.json').write_text(json.dumps(dict(commit=plan['commit'],
            contents={k:v['sha256'] for k,v in plan['sources'].items()})),'utf8')
        print('example',len(raw),flush=True)
        subprocess.run([sys.executable,'-B','-X','utf8',TRIAL,root],check=True,timeout=80)
    assert not root.exists()
    print('released',flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(sys.argv[1]).resolve(strict=True))
