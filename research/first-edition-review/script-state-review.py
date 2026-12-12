"""Exercise Lab200, then run the actual downloaded copy twice with Python's standard library."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write

STEM = 'script-state'
SCRIPT = HERE/'script-state-reader.js'
LAB = Path('labs/200-script-state')
ZIP = Path('labs/script-state/script-state.zip')
PAGES = ['labs/script-state','papers/eliza','course/01-understanding-models/model-and-product','models/gpt-early']


def receipt(tag):
    return HERE/f'{STEM}-{tag}.json'


def check_copy(work, mode):
    saved = work/(mode+'.zip')
    assert digest(saved) == digest(ROOT/'docs/public'/ZIP)
    targets = [(LAB/p).as_posix() for p in ['README.md','script_state.py','test_script_state.py','observed.json']]
    with TemporaryDirectory(dir=work) as tmp:
        temp=Path(tmp)
        with ZipFile(saved) as z:
            assert sorted(z.namelist())==sorted(targets) and z.testzip() is None
            for name in targets:
                raw=z.read(name)
                assert raw==(ROOT/name).read_bytes()
                (temp/name).parent.mkdir(exist_ok=True,parents=True)
                (temp/name).write_bytes(raw)
        def run(*args,fail=False):
            proc=subprocess.run([sys.executable,'-B','-S','-X','utf8',*args],cwd=temp,capture_output=True,timeout=25)
            if fail:
                assert proc.returncode and b'Mismatch' in proc.stderr
                return proc.returncode
            assert not proc.returncode,proc.stderr
            return proc.stdout
        program=LAB/'script_state.py'
        raw=(temp/LAB/'observed.json').read_bytes()
        for _ in range(2):
            assert run(program)==raw
            assert b'OK: 26' in run(program,'--check')
        run('-m','unittest','discover','-s',LAB)
        cases=json.loads(raw)
        for s in cases['sessions']:
            flags=['--scene',s['scene'],'--my',str(s['my'])]
            if s['sort_all']:
                flags.append('--sort')
            assert json.loads(run(program,*flags))==s
        bad=raw.replace(b'"stack2": "NONE"',b'"stack2": "MY"',1)
        assert raw!=bad
        (temp/LAB/'observed.json').write_bytes(bad)
        status=run(program,'--check',fail=True)
        return dict(sha256=digest(saved),members=targets,python=sys.version.split()[0],fresh_runs=2,
                    sessions=len(cases['sessions']),replay=sha256(raw).hexdigest(),altered_exit=status),cases


def verify_ui(data,reference):
    assert not data['errors'],data['errors']
    assert [v['width'] for v in data['visits']]==[320,390,1280]
    expected={(w,s['scene'],s['my'],s['sort_all']):s for s in reference['sessions'] for w in (320,390,1280)}
    assert len(data['cases'])==len(expected)==36
    for c in data['cases']:
        s=expected.pop((c['width'],c['scene'],c['my'],c['sort']))
        n={'MY':3,'IF':2,'LIKE':2}[s['winner']]
        for i,(turn,reply) in enumerate(zip(c['turns'],s['replies'],strict=True),1):
            assert all(turn[k]==s[k] for k in ('winner','rejected','steps')),turn
            assert turn['text']==reply['text'],turn
            assert turn['slot']==f"第 {i} 次发送 · 用第 {reply['slot']} 句，共 {n} 句",turn
            assert turn['overflow']==turn['viewport']==0, turn
    assert not expected


def visit(mode,cli,work,folder,port):
    assert mode in ['normal','pages']
    stamp=read(receipt('build'))
    root=f'http://127.0.0.1:{port}/llm-from-zero/zh-cn/'
    page_hashes={}
    for slug in PAGES:
        path=folder/'zh-cn'/(slug+'.html')
        with urlopen(root+slug,timeout=30) as r:
            assert r.read()==path.read_bytes()
        page_hashes[slug]=digest(path)
    cfg=dict(root=root,work=work.as_posix(),mode=mode)
    fn=work/f'ui-{mode}.js'
    fn.write_text(SCRIPT.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),encoding='utf8')
    data=import_module('kimi-sparse').exercise(cli,fn)
    package,reference=check_copy(work,mode)
    verify_ui(data,reference)
    data.update(commit=stamp['commit'],port=port,pages=page_hashes,package=package,checker=digest(SCRIPT),
                driver=digest(Path(__file__)),screens={str(w):digest(work/f'{mode}-{w}.png') for w in [320,390,1280]})
    write(receipt('reader-'+mode),data)
    print(mode,len(data['cases']),package,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    visit(sys.argv[1],sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]),int(sys.argv[5]))
