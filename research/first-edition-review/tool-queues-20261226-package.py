"""Build a deterministic Lab204 ZIP, recheck its members and run from a fresh directory."""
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
LAB = Path('labs/204-tool-queues')
FILES = ['README.md','reference.json','tool_queues.py','test_tool_queues.py']
OUTPUT = ROOT/'docs/public/labs/tool-queues/tool-queues.zip'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(write=False):
    source = {rel.as_posix():(ROOT/rel).read_bytes() for rel in
              [Path('LICENSE.md'),Path('THIRD_PARTY_NOTICES.md'),*[LAB/name for name in FILES]]}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        for path,data in sorted(source.items()):
            entry = zipfile.ZipInfo(path,(2026,12,26,0,0,0))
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
        blocks=(Path(tmp)/LAB/'README.md').read_text('utf8').split('```sh\n')[1:]
        lines=[line for block in blocks for line in block.split('```')[0].splitlines()]
        entry=(LAB/'tool_queues.py').as_posix()
        programs=[entry+opt for opt in ['', ' --priority BDCE', ' --slots 1', ' --slots 10',
                                        ' --priority BCDE --recheck 1', ' --check']]
        programs+=['-m unittest discover -s '+LAB.as_posix(),entry+' --threads',entry+' --missing']
        assert lines==['python -B -X utf8 '+s for s in programs]
        for i,program in enumerate(programs):
            cmd = [sys.executable,'-B','-X','utf8',*program.split()]
            proc = subprocess.run(cmd,cwd=tmp,capture_output=True,check=True,timeout=30,encoding='utf8')
            out,err = proc.stdout.strip(),proc.stderr.strip()
            if i<5:
                assert len(out.splitlines())==7
                assert out.endswith(['用时 13 同工位数最短 13','用时 16 同工位数最短 13',
                                     '用时 22 同工位数最短 22','用时 13 同工位数最短 13',
                                     '用时 11 同工位数最短 11'][i])
            if i==5:
                assert out=='108 组时间表与最短用时全部匹配'
            if i==6:
                assert 'Ran 6 tests' in err and err.endswith('OK')
            if i>6:
                out=json.loads(out)
                events=out['events_ns']
                b,c=events['B'],events['C']
                assert b[0]!=c[0] and max(b[1],c[1])<min(b[2],c[2])
                if i==7:
                    assert out['conclusion']=='校对表 v1，件数合计 11' and not out['blocked']
                    assert c[2]<=events['E'][1] and all(events[n][2]<=events['F'][1] for n in 'BDE')
                else:
                    assert out['conclusion'] is None and out['blocked']==['E','F']
                    assert set(events)==set('ABCD') and c[-1]=='missing'
            commands.append(dict(line=lines[i],exit=proc.returncode,stdout=out,stderr=err))
    report = dict(python=sys.version.split()[0],path=OUTPUT.relative_to(ROOT).as_posix(),
                  bytes=len(buf.getvalue()),sha256=digest(buf.getvalue()),
                  members={k:digest(v) for k,v in source.items()},commands=commands)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if write:
        (HERE/'tool-queues-20261226-package.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',
                                                    encoding='utf8',newline='\n')


if __name__=='__main__':
    run(sys.argv[1:]==['--write'])
