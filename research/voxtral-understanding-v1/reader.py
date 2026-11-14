"""Export original audio and a deterministic archive, then verify a reader's extracted copy."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / 'labs/169-chime-blocks'
PUBLIC = ROOT / 'docs/public/labs/chime-blocks'
sys.path.insert(0, str(LAB))
from run import CASES, clips_for

NAMES = ['README.md', 'run.py', 'check.py', 'processor.py', 'requirements-processor.txt',
         'assets.json', 'reference.json', 'processor-results.json']


def verify(path):
    with TemporaryDirectory(prefix='chime-reader-') as tmp, ZipFile(path) as archive:
        expected = ['chime-blocks/' + n for n in NAMES + ['LICENSE.md', 'THIRD_PARTY_NOTICES.md']]
        assert sorted(archive.namelist()) == sorted(expected) and archive.testzip() is None
        archive.extractall(tmp)
        folder = Path(tmp) / 'chime-blocks'
        for file in expected:
            name = Path(file).name
            origin = LAB if name in NAMES else ROOT
            assert (folder / name).read_bytes() == (origin / name).read_bytes()
        subprocess.run([sys.executable, '-B', 'check.py'], cwd=folder, check=True)
        for row in json.loads((folder / 'reference.json').read_bytes()):
            got = subprocess.check_output([sys.executable, '-B', 'run.py', '--case', row['case']], cwd=folder)
            assert json.loads(got) == [row]
    return sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    PUBLIC.mkdir(parents=True, exist_ok=True)
    archive = PUBLIC / 'chime-blocks.zip'
    with ZipFile(archive, 'w') as output:
        for name in sorted(NAMES + ['LICENSE.md', 'THIRD_PARTY_NOTICES.md']):
            origin = LAB if name in NAMES else ROOT
            member = ZipInfo('chime-blocks/' + name, (2026, 11, 14, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            output.writestr(member, (origin / name).read_bytes(), compress_type=ZIP_DEFLATED)
    sounds = {}
    for case in CASES:
        for clip in clips_for(case):
            raw = clip.wav()
            digest = sha256(raw).hexdigest()
            name = digest[:16] + '.wav'
            if name in sounds:
                assert sounds[name] == digest
            else:
                (PUBLIC / name).write_bytes(raw)
                sounds[name] = digest
    result = dict(zip_sha256=verify(archive), members=10, wav=sounds, cases=len(CASES))
    (HERE / 'reader.json').write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print(result)
