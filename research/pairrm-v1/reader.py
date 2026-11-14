"""Package the two measured PairRM tasks and replay all 32 records after extraction."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'answer-order'
LAB = ROOT / 'labs/187-answer-order'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = {name: LAB / name for name in ('README.md', 'prompts.json', 'comparisons.json', 'scalar.json', 'run.py', 'check.py')}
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
        rankings = replay(folder, 'check.py')
        assert rankings == json.loads((HERE / 'rankings.json').read_bytes())
        for entry in rankings:
            args = ('run.py', '--prompt', entry['prompt'])
            observed = replay(folder, *args)
            assert observed == replay(LAB, *args)
            assert len(observed['pairs']) == 6 and len(observed['self_pairs']) == 4
    return dict(bytes=path.stat().st_size, sha256=sha256(path.read_bytes()).hexdigest(),
                members=len(FILES), tasks=len(rankings), ordered_comparisons=32)


if __name__ == '__main__':
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC, 'w') as archive:
        for name, path in sorted(FILES.items()):
            entry = ZipInfo(NAME + '/' + name, (2026, 11, 14, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
    report = verify(PUBLIC)
    (HERE / 'reader.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(report)
