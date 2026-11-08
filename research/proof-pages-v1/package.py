"""Package Lab166 and its real reference runs without redistributing the external toolchain."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT/'labs/166-proof-contract'
ZIP = ROOT/'docs/public/labs/proof-contract/proof-contract.zip'


def build():
    paths = [LAB/name for name in ('README.md','DESIGN.md','SOURCES.md','run.py','inspect_run.py','reference/result.json')]
    paths += sorted((LAB/'examples').glob('*.lean'))
    paths += sorted((LAB/'reference/logs').glob('*.txt'))
    contents = {p.relative_to(LAB).as_posix():p.read_bytes() for p in paths}
    for n in ('LICENSE.md','THIRD_PARTY_NOTICES.md'):
        contents[n] = (ROOT/n).read_bytes()
    manifest = {n:sha256(b).hexdigest() for n,b in sorted(contents.items())}
    contents['PACKAGE.json'] = (json.dumps(manifest,indent=2)+'\n').encode()
    ZIP.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(ZIP,'w') as archive:
        for name,raw in sorted(contents.items()):
            entry = ZipInfo('proof-contract/'+name,(2026,11,8,0,0,0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry,raw,compress_type=ZIP_DEFLATED)
    print(ZIP.name,len(contents),ZIP.stat().st_size,sha256(ZIP.read_bytes()).hexdigest())


if __name__=='__main__':
    build()
