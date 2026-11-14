"""Replay both audio files and the framing boundaries from Lab184 in a fresh directory."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'audio-frame-ledger'
LAB = ROOT/'labs/184-audio-frame-ledger'
PUBLIC = ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
files = {n:LAB/n for n in ('run.py','check.py','README.md')}
files.update({n:ROOT/n for n in ('LICENSE.md','THIRD_PARTY_NOTICES.md')})
MATERIAL=ROOT/'labs/114-multimodal-evidence/material-b-v1'
for entry in json.loads((MATERIAL/'material-review-v2.json').read_bytes())['files']:
    src=ROOT/entry['path']
    assert sha256(src.read_bytes()).hexdigest()==entry['sha256']
    assert (PUBLIC.parent/src.name).read_bytes()==src.read_bytes()
    files[src.name]=src



def verify(path):
    with ZipFile(path) as archive, TemporaryDirectory() as tmp:
        assert sorted(archive.namelist()) == sorted(NAME+'/'+k for k in files)
        assert archive.testzip() is None
        archive.extractall(tmp)
        folder = Path(tmp)/NAME
        for name, original in files.items():
            assert (folder/name).read_bytes()==original.read_bytes()
        args = [sys.executable,'-B','-X','utf8']
        evidence=HERE.parent/'phi-vision-pages-v1'
        expected=json.loads((evidence/'input-processors.json').read_bytes())['audio']['clips']
        checked=json.loads(subprocess.check_output(args+['check.py'],cwd=folder))
        assert checked==dict(cases=48,pcm16_channels=[1,2],short_inputs_rejected=2)
        for row in expected:
            cli=['--wav',row['name']+'.wav'] if row['name'].startswith('speech-') else ['--rate',str(row['sample_rate']),'--samples',str(row['samples'])]
            actual=json.loads(subprocess.check_output(args+['run.py']+cli,cwd=folder))
            assert [actual['samples'],actual['frames'],actual['audio_positions']]==[row['samples'],row['frames'],row['positions']]
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,
                members=len(files),boundary_cases=48,upstream_cases=len(expected),audio_files=2)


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
