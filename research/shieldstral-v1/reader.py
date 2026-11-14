"""Build the Lab174 reader archive and replay it outside the workspace."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'gallery-labels'
LAB = ROOT / 'labs/174-gallery-labels'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = {n: LAB / n for n in ('run.py', 'check.py', 'labels.json', 'README.md')}
FILES.update({n: ROOT / n for n in ('LICENSE.md', 'THIRD_PARTY_NOTICES.md')})


def verify(path):
    with TemporaryDirectory(prefix='gallery-labels-reader-') as tmp, ZipFile(path) as archive:
        assert sorted(archive.namelist()) == sorted(NAME+'/'+n for n in FILES)
        assert archive.testzip() is None
        archive.extractall(tmp)
        folder = Path(tmp) / NAME
        for name, original in FILES.items():
            assert (folder / name).read_bytes() == original.read_bytes()
        subprocess.run([sys.executable, '-B', 'check.py'], cwd=folder, check=True)
        expected = json.loads((HERE/'cpu-results.json').read_bytes())['settings']
        assert len(expected) == 16
        for row in expected:
            question = {'这张卡明确给了制作年份吗？':'made', '这张卡明确给了现在的展厅吗？':'room'}[row['question']]
            args = [sys.executable, '-B', '-X', 'utf8', 'run.py', '--question', question,
                    '--threshold', str(row['threshold'])]
            if row['include_equal']:
                args.append('--include-equal')
            got = json.loads(subprocess.check_output(args, cwd=folder))
            assert len(got.pop('rows')) == 6 and got == row
    return sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC, 'w') as archive:
        for name, original in sorted(FILES.items()):
            member = ZipInfo(NAME+'/'+name, (2026, 11, 14, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, original.read_bytes(), compress_type=ZIP_DEFLATED)
    result = dict(sha256=verify(PUBLIC), members=len(FILES), settings=16, decisions=96, bytes=PUBLIC.stat().st_size)
    (HERE / 'reader.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(result)
