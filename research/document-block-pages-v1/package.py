"""Build the reader ZIP and replay the document experiments in an isolated directory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / 'labs/168-document-blocks'
NAME = 'document-blocks'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = ('README.md', 'CONTRACT.md', 'check.py', 'run.py', 'score_words.py',
         'read-windows.ps1', 'requirements.txt', 'make_pages.py', 'reference.json',
         'windows-observations.json', 'windows-score.json', 'pages/annotations.json',
         'pages/page-0.png', 'pages/page-1.png')


def inputs():
    data = {name: (LAB / name).read_bytes() for name in FILES}
    for name in ('LICENSE.md', 'THIRD_PARTY_NOTICES.md'):
        data[name] = (ROOT / name).read_bytes()
    hashes = {name: sha256(content).hexdigest() for name, content in sorted(data.items())}
    data['PACKAGE.json'] = (json.dumps(hashes, indent=2) + '\n').encode()
    return data


def package():
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC, 'w') as archive:
        for name, content in sorted(inputs().items()):
            member = ZipInfo(NAME + '/' + name, (2026, 11, 14, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, content, compress_type=ZIP_DEFLATED)


def verify(path, native=False):
    data = inputs()
    with TemporaryDirectory(prefix='document-blocks-') as tmp:
        folder = Path(tmp) / NAME
        with ZipFile(path) as archive:
            assert sorted(archive.namelist()) == sorted(NAME + '/' + n for n in data)
            assert archive.testzip() is None
            archive.extractall(tmp)
        for name, content in data.items():
            assert (folder / name).read_bytes() == content, name
        def run(*args):
            return subprocess.check_output([sys.executable, '-B', *args], cwd=folder)
        run('check.py')
        cases = json.loads(data['reference.json'])
        assert json.loads(run('run.py')) == cases
        for case in cases:
            assert json.loads(run('run.py', '--case', case['case'])) == [case]
        score = json.loads(run('score_words.py'))
        assert score == json.loads(data['windows-score.json'])
        if native:
            original = json.loads(data['windows-observations.json'])
            for i in range(2):
                destination = folder / f'observations-{i}.json'
                subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                                str(folder / 'read-windows.ps1'), '-OutputFile', str(destination)], check=True)
                assert json.loads(destination.read_bytes()) == original
                assert json.loads(run('score_words.py', str(destination))) == score
    return dict(members=len(data), sha256=sha256(path.read_bytes()).hexdigest(),
                bytes=path.stat().st_size, cases=len(cases), exact=score['exact_regions'],
                regions=score['total_regions'], native_replays=2 if native else 0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', action='store_true')
    args = parser.parse_args()
    package()
    result = verify(PUBLIC, args.native)
    (HERE / 'reader.json').write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print(result)
