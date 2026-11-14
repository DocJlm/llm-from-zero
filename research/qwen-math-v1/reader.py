"""Package all eight fixed math model outputs and replay both budgets after extraction."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'whole-boxes'
LAB = ROOT / 'labs/189-whole-boxes'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = {name: LAB / name for name in ('README.md', 'problems.json', 'outputs-128.json', 'outputs.json', 'run.py', 'check.py')}
FILES.update({name: ROOT / name for name in ('LICENSE.md', 'THIRD_PARTY_NOTICES.md')})


def replay(folder, *arguments):
    output = subprocess.check_output([sys.executable, '-B', '-X', 'utf8', *arguments], cwd=folder)
    return json.loads(output)


def verify(path):
    with TemporaryDirectory() as tmp, ZipFile(path) as archive:
        assert sorted(archive.namelist()) == sorted(NAME + '/' + name for name in FILES)
        assert archive.testzip() is None
        archive.extractall(tmp)
        folder = Path(tmp) / NAME
        for name, source in FILES.items():
            assert (folder / name).read_bytes() == source.read_bytes()
        checked = replay(folder, 'check.py')
        expected = json.loads((HERE/'grades.json').read_bytes())
        assert checked == expected
        for budget, rows in checked.items():
            assert len(rows) == 4
            for row in rows:
                assert replay(folder,'run.py','--budget',budget,'--case',row['id']) == [row]
    return dict(bytes=path.stat().st_size, sha256=sha256(path.read_bytes()).hexdigest(),
                members=len(FILES), prompts=4, generations=8, budgets=[128,256])


if __name__ == '__main__':
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC, 'w') as archive:
        for name, path in sorted(FILES.items()):
            entry = ZipInfo(NAME + '/' + name, (2026, 11, 15, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
    report = verify(PUBLIC)
    data = ROOT/'docs/.vitepress/theme/data/whole-box-grades.json'
    data.write_bytes((HERE/'grades.json').read_bytes())
    (HERE / 'reader.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(report)
