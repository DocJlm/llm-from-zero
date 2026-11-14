"""Package the Lab167 materials, then replay the archive as a reader would."""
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
LAB = ROOT / 'labs/167-seat-map-packing'
NAME = 'seat-map-packing'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = ['README.md', 'CONTRACT.md', 'DESIGN.md', 'SOURCES.md', 'run.py', 'check.py',
         'requirements.txt', 'reference.json', 'inputs/identity.json', 'inputs/A.png', 'inputs/B.png']


def package(path):
    files = {n: (LAB / n).read_bytes() for n in FILES}
    for n in ['LICENSE.md', 'THIRD_PARTY_NOTICES.md']:
        files[n] = (ROOT / n).read_bytes()
    digests = {n: sha256(data).hexdigest() for n, data in sorted(files.items())}
    files['PACKAGE.json'] = (json.dumps(digests, indent=2)+'\n').encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, 'w') as archive:
        for n, data in sorted(files.items()):
            member = ZipInfo(NAME + '/' + n, (2026, 11, 14, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, data, compress_type=ZIP_DEFLATED)


def verify(path):
    raw = path.read_bytes()
    with TemporaryDirectory(prefix='seat-map-reader-') as tmp:
        target = Path(tmp)
        with ZipFile(path) as archive:
            expected = sorted(NAME + '/' + f for f in FILES + ['LICENSE.md','THIRD_PARTY_NOTICES.md','PACKAGE.json'])
            assert sorted(archive.namelist()) == expected and archive.testzip() is None
            archive.extractall(target)
        folder = target / NAME
        for name, digest in json.loads((folder/'PACKAGE.json').read_bytes()).items():
            assert sha256((folder/name).read_bytes()).hexdigest() == digest
        report = subprocess.check_output([sys.executable,'-B','check.py','--emit'], cwd=folder)
        assert report == (folder/'reference.json').read_bytes() == (LAB/'reference.json').read_bytes()
        rows = json.loads(report)['rows']
        for row in rows:
            args = [sys.executable,'-B','run.py','--window',str(row['window']),'--order',row['order']]
            if row['first_error']:
                args.append('--first-error')
            if row['repaint_B']:
                args.append('--repaint-b')
            actual = json.loads(subprocess.check_output(args, cwd=folder))
            assert actual['fits'] == row['fits'] and actual.get('turns') == row.get('turns')
            if actual['fits']:
                slot = actual['owners'].index('A')
                assert (actual['per_image_means'][slot],actual['unmasked_means'][slot]) == (row['A_masked'],row['A_unmasked'])
        assert len(rows)==24
    return {'sha256':sha256(raw).hexdigest(),'bytes':len(raw),'members':len(expected),
            'cli_scenarios_checked':len(rows),'admitted':sum(row['fits'] for row in rows),
            'emitted_report_sha256':sha256(report).hexdigest()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=PUBLIC)
    args = parser.parse_args()
    package(args.output)
    evidence = verify(args.output)
    (HERE/'reader.json').write_bytes((json.dumps(evidence,indent=2)+'\n').encode())
    print(evidence)
