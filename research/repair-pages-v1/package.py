"""Package only the original CPU exercise, its design, reference and notices."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / 'labs/165-repair-submissions'
ZIP = ROOT / 'docs/public/labs/repair-submissions/repair-submissions.zip'
FILES = ['README.md', 'DESIGN.md', 'cases.json', 'run.py', 'verify.py', 'reference.json']


def build():
    contents = {name: (LAB/name).read_bytes() for name in FILES}
    for name in ('LICENSE.md', 'THIRD_PARTY_NOTICES.md'):
        contents[name] = (ROOT/name).read_bytes()
    manifest = {name: sha256(raw).hexdigest() for name,raw in sorted(contents.items())}
    contents['PACKAGE.json'] = (json.dumps(manifest, indent=2)+'\n').encode()
    ZIP.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(ZIP, 'w') as archive:
        for name, data in sorted(contents.items()):
            info = ZipInfo('repair-submissions/'+name, (2026,11,8,0,0,0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info,data,compress_type=ZIP_DEFLATED)
    print(ZIP.name, ZIP.stat().st_size, sha256(ZIP.read_bytes()).hexdigest())


if __name__ == '__main__':
    build()
