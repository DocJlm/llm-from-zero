"""Build the Lab176 reader archive and replay it outside the workspace."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'reading-room-turns'
LAB = ROOT / 'labs/176-reading-room-turns'
PUBLIC = ROOT / 'docs/public/labs' / NAME / (NAME + '.zip')
FILES = {n: LAB / n for n in ('run.py', 'check.py', 'prepare.py', 'sources.json', 'rendered.json', 'README.md')}
FILES.update({n: ROOT / n for n in ('LICENSE.md', 'THIRD_PARTY_NOTICES.md')})


TOKENIZERS = ROOT/'.references/granite41-42-20261114/prepared-from-reader'


def verify(path):
    with TemporaryDirectory(prefix='reading-room-turns-reader-') as tmp, ZipFile(path) as archive:
        assert sorted(archive.namelist()) == sorted(NAME+'/'+n for n in FILES)
        assert archive.testzip() is None
        archive.extractall(tmp)
        folder = Path(tmp) / NAME
        for name, original in FILES.items():
            assert (folder / name).read_bytes() == original.read_bytes()
        subprocess.run([sys.executable,'-B','check.py','--sources',str(TOKENIZERS)],cwd=folder,check=True)
        args = [sys.executable,'-B','-X','utf8','run.py','--sources',str(TOKENIZERS),'--version','4.2',
                '--stage','after-tool','--mode','direct']
        got = json.loads(subprocess.check_output(args,cwd=folder))
        records = json.loads((folder/'rendered.json').read_bytes())
        setting = next(r for r in records['settings'] if r['version']=='4.2' and r['stage']=='after-tool'
                       and r['mode']=='direct' and not r['keep'] and r['prefix'])
        gold = records['outputs'][setting['output']]
        assert got['text']==gold['text'] and got['token_ids']==gold['ids'] and got['token_count']==120
    return sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC, 'w') as archive:
        for name, original in sorted(FILES.items()):
            member = ZipInfo(NAME+'/'+name, (2026, 11, 14, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, original.read_bytes(), compress_type=ZIP_DEFLATED)
    result = dict(sha256=verify(PUBLIC), members=len(FILES), encodings=48, bytes=PUBLIC.stat().st_size)
    (HERE / 'reader.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(result)
