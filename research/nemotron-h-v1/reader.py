"""Build the Lab179 reader archive and replay it outside the workspace."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'strip-block-search'
LAB = ROOT / 'labs/179-strip-block-search'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = {n: LAB / n for n in ('run.py', 'check.py', 'strips.json', 'README.md')}
FILES.update({n: ROOT / n for n in ('LICENSE.md', 'THIRD_PARTY_NOTICES.md')})


for name in ('strip-candidates.json', 'strip-scenarios.json', 'torch-matrix-replay.json', 'check-matrices.py'):
    FILES[name] = HERE/name


def member_bytes(name, original):
    data = original.read_bytes()
    if name == 'README.md':
        return data.replace(b'../../research/nemotron-h-v1/', b'./')
    if name == 'check-matrices.py':
        return data.replace(b"ROOT/'labs/179-strip-block-search/strips.json'", b"HERE/'strips.json'")
    return data


def verify(path):
    with TemporaryDirectory(prefix='strip-block-search-reader-') as tmp, ZipFile(path) as archive:
        assert sorted(archive.namelist()) == sorted(NAME+'/'+n for n in FILES)
        assert archive.testzip() is None
        archive.extractall(tmp)
        folder = Path(tmp) / NAME
        for name, original in FILES.items():
            assert (folder / name).read_bytes() == member_bytes(name, original)
        args = [sys.executable, '-B', '-X', 'utf8']
        all_rows = json.loads(subprocess.check_output(args+['check.py'], cwd=folder))
        assert all_rows == json.loads((folder/'strip-scenarios.json').read_bytes())
        run = args+['run.py']
        expected = json.loads((folder/'strip-candidates.json').read_bytes())
        assert json.loads(subprocess.check_output(run,cwd=folder)) == expected
        for scenario in all_rows:
            opts = ['--length',str(scenario['length']),'--capacity',str(scenario['capacity'])]
            got = json.loads(subprocess.check_output(run+opts,cwd=folder))
            assert got['winners']==scenario['winners']
            assert sum(r['feasible'] for r in got['rows'])==scenario['feasible']
    return sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC, 'w') as archive:
        for name, original in sorted(FILES.items()):
            member = ZipInfo(NAME+'/'+name, (2026, 11, 14, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, member_bytes(name, original), compress_type=ZIP_DEFLATED)
    result = dict(sha256=verify(PUBLIC), members=len(FILES), candidates=15, scenarios=24, bytes=PUBLIC.stat().st_size)
    (HERE / 'reader.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(result)
