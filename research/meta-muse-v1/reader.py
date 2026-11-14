"""Build the Lab180 reader archive and replay it outside the workspace."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'card-ballots'
LAB = ROOT / 'labs/180-card-ballots'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = {n: LAB / n for n in ('run.py', 'check.py', 'cards.json', 'README.md')}
FILES.update({n: ROOT / n for n in ('LICENSE.md', 'THIRD_PARTY_NOTICES.md')})


FILES['ballot-results.json'] = HERE/'ballot-results.json'


def member_bytes(name, original):
    data = original.read_bytes()
    if name == 'README.md':
        return data.replace(b'../../research/meta-muse-v1/', b'./')
    return data


def verify(path):
    with TemporaryDirectory(prefix='card-ballots-reader-') as tmp, ZipFile(path) as archive:
        assert sorted(archive.namelist()) == sorted(NAME+'/'+n for n in FILES)
        assert archive.testzip() is None
        archive.extractall(tmp)
        folder = Path(tmp) / NAME
        for name, original in FILES.items():
            assert (folder / name).read_bytes() == member_bytes(name, original)
        args = [sys.executable, '-B', '-X', 'utf8']
        expected = json.loads((folder/'ballot-results.json').read_bytes())
        checked = json.loads(subprocess.check_output(args+['check.py'], cwd=folder))
        assert checked == expected and len(checked)==10
        for row in expected:
            opts = ['--k',str(row['k']),'--rule',row['rule']]
            got = json.loads(subprocess.check_output(args+['run.py']+opts,cwd=folder))
            assert got==row
    return sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC, 'w') as archive:
        for name, original in sorted(FILES.items()):
            member = ZipInfo(NAME+'/'+name, (2026, 11, 14, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, member_bytes(name, original), compress_type=ZIP_DEFLATED)
    result = dict(sha256=verify(PUBLIC), members=len(FILES), cards=6, scenarios=10, bytes=PUBLIC.stat().st_size)
    (HERE / 'reader.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(result)
