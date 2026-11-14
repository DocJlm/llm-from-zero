"""Build the Lab178 reader archive and replay it outside the workspace."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'label-channel-pruning'
LAB = ROOT / 'labs/178-label-channel-pruning'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = {n: LAB / n for n in ('run.py', 'check.py', 'labels.json', 'README.md')}
FILES.update({n: ROOT / n for n in ('LICENSE.md', 'THIRD_PARTY_NOTICES.md')})


for name in ('lab-results.json', 'matrix-shapes.json', 'torch-replay.json', 'check-autograd.py'):
    FILES[name] = HERE/name


def member_bytes(name, original):
    data = original.read_bytes()
    if name == 'README.md':
        return data.replace(b'../../research/nemotron-minitron-v1/', b'./')
    if name == 'check-autograd.py':
        return data.replace(b"HERE.parents[1]/'labs/178-label-channel-pruning'", b'HERE')
    return data


def verify(path):
    with TemporaryDirectory(prefix='label-channel-pruning-reader-') as tmp, ZipFile(path) as archive:
        assert sorted(archive.namelist()) == sorted(NAME+'/'+n for n in FILES)
        assert archive.testzip() is None
        archive.extractall(tmp)
        folder = Path(tmp) / NAME
        for name, original in FILES.items():
            assert (folder / name).read_bytes() == member_bytes(name, original)
        subprocess.run([sys.executable, '-B', 'check.py'], cwd=folder, check=True)
        expected = json.loads((folder/'lab-results.json').read_bytes())
        args = [sys.executable, '-B', '-X', 'utf8', 'run.py']
        assert json.loads(subprocess.check_output(args,cwd=folder)) == expected
        for key, policy in expected['calibration'].items():
            selected = next(r for r in expected['candidates'] if r['keep'] == policy['keep'])
            got = json.loads(subprocess.check_output(args+['--calibration',key],cwd=folder))
            assert got == dict(policy=policy, selected=selected)
    return sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC, 'w') as archive:
        for name, original in sorted(FILES.items()):
            member = ZipInfo(NAME+'/'+name, (2026, 11, 14, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, member_bytes(name, original), compress_type=ZIP_DEFLATED)
    result = dict(sha256=verify(PUBLIC), members=len(FILES), candidates=6, calibrations=2, bytes=PUBLIC.stat().st_size)
    (HERE / 'reader.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(result)
