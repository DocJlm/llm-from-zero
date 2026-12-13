"""Build a deterministic Lab202 ZIP, recheck its members and run from a fresh directory."""
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
import hashlib
import json
import io

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = Path('labs/202-graph-paths')
FILES = ['README.md','cards.json','graph_paths.py','observed.json','test_graph_paths.py']
OUTPUT = ROOT/'docs/public/labs/graph-paths/graph-paths.zip'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(write=False):
    source = {rel.as_posix():(ROOT/rel).read_bytes() for rel in
              [Path('LICENSE.md'),Path('THIRD_PARTY_NOTICES.md'),*[LAB/name for name in FILES]]}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        for path,data in sorted(source.items()):
            entry = zipfile.ZipInfo(path,(2026,12,13,0,0,0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    if write:
        OUTPUT.parent.mkdir(parents=True,exist_ok=True)
        OUTPUT.write_bytes(buf.getvalue())
    assert OUTPUT.read_bytes()==buf.getvalue()
    commands = []
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(OUTPUT) as z:
        assert sorted(source)==z.namelist() and z.testzip() is None
        for name,raw in source.items():
            assert z.read(name)==raw
            path = Path(tmp)/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
        lines = (Path(tmp)/LAB/'README.md').read_text('utf8').split('```sh\n')[1].split('```')[0].splitlines()
        programs = [str((LAB/'graph_paths.py').as_posix()) + options
                    for options in ['', ' --join id --hops 3', ' --join id --hops 3 --require',
                                    ' --require --missing', ' --check']]
        programs.append('-m unittest discover -s '+LAB.as_posix())
        assert lines==['python -B -X utf8 '+s for s in programs]
        for i,program in enumerate(programs):
            cmd = [sys.executable,'-B','-X','utf8',*program.split()]
            proc = subprocess.run(cmd,cwd=tmp,capture_output=True,check=True,timeout=30,encoding='utf8')
            out,err = proc.stdout.strip(),proc.stderr.strip()
            if i<4:
                assert out.endswith(['松木教室','资料不足','松木教室','资料不足'][i])
            if i==4:
                assert out=='16 组结果一致'
            if i==5:
                assert 'Ran 5 tests' in err and err.endswith('OK')
            commands.append(dict(line=lines[i],exit=proc.returncode,stdout=out,stderr=err))
    report = dict(python=sys.version.split()[0],path=OUTPUT.relative_to(ROOT).as_posix(),
                  bytes=len(buf.getvalue()),sha256=digest(buf.getvalue()),
                  members={k:digest(v) for k,v in source.items()},commands=commands)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if write:
        (HERE/'graph-paths-package.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',
                                                    encoding='utf8',newline='\n')


if __name__=='__main__':
    run(sys.argv[1:]==['--write'])
