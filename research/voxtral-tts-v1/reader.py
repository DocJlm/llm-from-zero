"""Build the Lab171 reader archive and replay it outside the workspace."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'codec-packing'
LAB = ROOT / 'labs/171-codec-packing'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = {n: LAB / n for n in ('run.py', 'check.py', 'reference.json', 'read_payload.py', 'README.md')}
FILES.update({n: ROOT / n for n in ('LICENSE.md', 'THIRD_PARTY_NOTICES.md')})


def verify(path):
    with TemporaryDirectory(prefix='codec-packing-reader-') as tmp, ZipFile(path) as archive:
        assert sorted(archive.namelist()) == sorted(NAME+'/'+n for n in FILES)
        assert archive.testzip() is None
        archive.extractall(tmp)
        folder = Path(tmp) / NAME
        for name, original in FILES.items():
            assert (folder / name).read_bytes() == original.read_bytes()
        evidence = subprocess.check_output([sys.executable, '-B', 'check.py'], cwd=folder)
        expected = json.loads((folder/'reference.json').read_bytes())
        assert json.loads(evidence) == expected and len(expected) == 16
        for row in expected:
            text = subprocess.check_output([sys.executable, '-B', 'run.py', '--frames', str(row['frames']),
                                           '--mode', row['mode']], cwd=folder).decode()
            assert f"{row['bytes']} payload bytes." in text
        one = folder/'one.bin'
        one.write_bytes(bytes(22))
        text = subprocess.check_output([sys.executable, '-B', 'read_payload.py', str(one),
                                       '--frames', '1', '--mode', 'rank'], cwd=folder).decode()
        assert 'First semantic ID: 0; first acoustic ID: 0' in text
    return sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC, 'w') as archive:
        for name, original in sorted(FILES.items()):
            member = ZipInfo(NAME+'/'+name, (2026, 11, 14, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, original.read_bytes(), compress_type=ZIP_DEFLATED)
    result = dict(sha256=verify(PUBLIC), members=len(FILES), cases=16, bytes=PUBLIC.stat().st_size)
    (HERE / 'reader.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(result)
