"""Package and independently replay eight encodings and both kinds of code completion."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'code-hole'
LAB = ROOT / 'labs/188-code-hole'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = {name: LAB / name for name in ('README.md', 'cases.json', 'encodings.json', 'executions.json', 'generated.json', 'generation-tests.json', 'run.py', 'check.py', 'check_generated.py')}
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
        assert checked == {'inputs': 8, 'correct_patch_outputs': 6, 'wrong_patch_name_errors': 6}
        generated = replay(folder, 'check_generated.py')
        assert len(generated)==6 and generated==json.loads((LAB/'generation-tests.json').read_bytes())
        for row in json.loads((LAB/'encodings.json').read_bytes()):
            args = ['run.py','--model',row['model'],'--case',row['case'],'--delimiter',row['delimiter']]
            assert replay(folder,*args)==row
    return dict(bytes=path.stat().st_size, sha256=sha256(path.read_bytes()).hexdigest(),
                members=len(FILES), encodings=8, generations=6, hand_written_tests=12)


if __name__ == '__main__':
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC, 'w') as archive:
        for name, path in sorted(FILES.items()):
            entry = ZipInfo(NAME + '/' + name, (2026, 11, 15, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
    report = verify(PUBLIC)
    (HERE / 'reader.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(report)
