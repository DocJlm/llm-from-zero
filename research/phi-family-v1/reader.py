"""Replay every threshold from the Lab182 reader archive in a fresh directory."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'catalog-neighbors'
LAB = ROOT/'labs/182-catalog-neighbors'
PUBLIC = ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
files = {n:LAB/n for n in ('run.py','check.py','cards.json','README.md')}
files.update({n:ROOT/n for n in ('LICENSE.md','THIRD_PARTY_NOTICES.md')})


def verify(path):
    with ZipFile(path) as archive, TemporaryDirectory() as tmp:
        assert sorted(archive.namelist()) == sorted(NAME+'/'+k for k in files)
        assert archive.testzip() is None
        archive.extractall(tmp)
        folder = Path(tmp)/NAME
        for name, original in files.items():
            assert (folder/name).read_bytes()==original.read_bytes()
        args = [sys.executable,'-B','-X','utf8']
        expected = json.loads((HERE/'catalog-neighbors.json').read_bytes())
        checked = json.loads(subprocess.check_output(args+['check.py'],cwd=folder))
        assert checked == expected and len(checked) == 15
        for row in expected:
            command = args+['run.py','--threshold',row['threshold']]
            actual = json.loads(subprocess.check_output(command,cwd=folder))
            assert actual == json.loads(subprocess.check_output(command,cwd=LAB))
            assert actual['groups'] == row['groups'] and len(actual['cards']) == 8
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,
                members=len(files),thresholds=len(expected),evaluation_cards=8)


if __name__ == '__main__':
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(PUBLIC,'w') as archive:
        for name, original in sorted(files.items()):
            entry = ZipInfo(NAME+'/'+name, (2026,11,14,0,0,0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry,original.read_bytes(),compress_type=ZIP_DEFLATED)
    result = verify(PUBLIC)
    (HERE/'reader.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(result)
