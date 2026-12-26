"""Rebuild Lab184 from the original integer signal, then exercise the real ZIP in isolation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'labs/184-audio-frame-ledger'
PUBLIC = ROOT/'docs/public/labs/audio-frame-ledger'
PACK = PUBLIC/'audio-frame-ledger.zip'
sys.path.insert(0, str(LAB))
from boundary import catalog, files


def payload():
    data = {key:(ROOT/key).read_bytes() for key in ['LICENSE.md','THIRD_PARTY_NOTICES.md']}
    data.update({key:(LAB/key).read_bytes() for key in ['README.md','run.py','check.py','boundary.py']})
    data.update(files())
    data['clips.json'] = (json.dumps(catalog(),ensure_ascii=False,indent=2)+'\n').encode()
    return data


def build():
    data = payload()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/PACK.name
        with zipfile.ZipFile(path,'w') as z:
            for key,content in sorted(data.items()):
                entry = zipfile.ZipInfo('audio-frame-ledger/'+key,(2026,12,26,0,0,0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                z.writestr(entry,content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        verify(path, data)
        (LAB/'clips.json').write_bytes(data['clips.json'])
        PACK.write_bytes(path.read_bytes())


def verify(path, data):
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as z:
        assert z.namelist() == ['audio-frame-ledger/'+key for key in sorted(data)]
        assert z.testzip() is None
        for key,content in data.items():
            assert z.read('audio-frame-ledger/'+key)==content
        z.extractall(tmp)
        out = Path(tmp)/'audio-frame-ledger'
        def cli(*args):
            return subprocess.check_output([sys.executable,'-X','utf8','-B',*args],cwd=out)
        cli('boundary.py','samples')
        for name in ['clips.json','edge-a.wav','edge-b.wav']:
            assert (out/'samples'/name).read_bytes() == data[name]
        tests = json.loads(cli('check.py'))
        assert tests['cases']==48 and tests['positions']==[12,13] and tests['matching_prefix_samples']==15759
        answers = [json.loads(cli('run.py','--wav',name)) for name in ('edge-a.wav','edge-b.wav')]
        assert [a['final_frame'] for a in answers]==[[15200,15600],[15360,15760]]
        assert json.loads(cli('run.py','--samples','1679','--rate','16000'))['audio_positions']==1
        return dict(zip_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    members={k:hashlib.sha256(v).hexdigest() for k,v in sorted(data.items())},
                    tests=tests,answers=answers)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--build']):
        raise SystemExit('Optional argument: --build')
    if sys.argv[1:]:
        build()
    data = payload()
    assert (LAB/'clips.json').read_bytes() == data['clips.json']
    report = verify(PACK,data)
    if not sys.argv[1:]:
        value = report['zip_sha256']
        notices = (ROOT/'docs/public/notices/experiment-packages.txt').read_text('utf8')
        checksums = (ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8').splitlines()
        assert f'◆ {PACK.name}\n  ZIP SHA-256  {value}\n' in notices
        assert f"{value}  {PACK.relative_to(ROOT/'docs/public').as_posix()}" in checksums
        assert {entry.name for entry in PUBLIC.iterdir()} == {PACK.name}
    print(json.dumps(report,ensure_ascii=False,indent=2))
