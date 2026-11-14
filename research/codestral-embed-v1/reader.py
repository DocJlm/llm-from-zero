"""Build the Lab173 reader archive and replay it outside the workspace."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'code-file-retrieval'
LAB = ROOT / 'labs/173-code-file-retrieval'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = {n: LAB / n for n in ('run.py', 'check.py', 'fixtures.json', 'README.md')}
FILES.update({n: ROOT / n for n in ('LICENSE.md', 'THIRD_PARTY_NOTICES.md')})


def verify(path):
    with TemporaryDirectory(prefix='code-file-retrieval-reader-') as tmp, ZipFile(path) as archive:
        assert sorted(archive.namelist()) == sorted(NAME+'/'+n for n in FILES)
        assert archive.testzip() is None
        archive.extractall(tmp)
        folder = Path(tmp) / NAME
        for name, original in FILES.items():
            assert (folder / name).read_bytes() == original.read_bytes()
        subprocess.run([sys.executable, '-B', 'check.py'], cwd=folder, check=True)
        expected = json.loads((HERE/'cpu-results.json').read_bytes())['results']
        assert len(expected) == 36
        for row in expected:
            args = [sys.executable, '-B', 'run.py', '--query', row['query'], '--width', str(row['width']),
                    '--format', row['format'], '--k', str(row['k'])]
            got = json.loads(subprocess.check_output(args, cwd=folder))
            assert len(got.pop('chunks')) == 6 and got == row
    return sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC, 'w') as archive:
        for name, original in sorted(FILES.items()):
            member = ZipInfo(NAME+'/'+name, (2026, 11, 14, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, original.read_bytes(), compress_type=ZIP_DEFLATED)
    result = dict(sha256=verify(PUBLIC), members=len(FILES), cases=36, bytes=PUBLIC.stat().st_size)
    (HERE / 'reader.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(result)
