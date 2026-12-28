"""Verify the reader download and replay the local export on three previously saved runs."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = ROOT/'docs/public/labs/speech-generation/speech-generation.zip'
VERSION = ROOT/'docs/.vitepress/voice-version.json'
REVIEW = Path('research/first-edition-review')
REC = REVIEW/'part16-voice-record'


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def command(args, folder, error=None):
    proc = subprocess.run([sys.executable, '-B', '-X', 'utf8', *args], cwd=folder, capture_output=True)
    if error:
        assert proc.returncode and error in proc.stderr.decode(), proc.stderr[-280:]
    else:
        assert proc.returncode == 0, proc.stderr.decode()[-550:]
    return proc.stdout.decode().strip()


def audit(run_files):
    version = read(VERSION)
    assert sha(ARCHIVE) == version['current'] and ARCHIVE.stat().st_size == version['bytes']
    assert {f.name for f in (ROOT/'docs/public/labs/generated-speech').iterdir()} == {'CREDITS.txt'}
    with TemporaryDirectory() as tmp:
        with ZipFile(ARCHIVE) as files:
            names = files.namelist()
            assert files.testzip() is None and len(names) == len(set(names)) == 118
            for name in names:
                assert name.startswith('speech-generation/') and '..' not in name and '\\' not in name
                assert Path(name).suffix in ('.md','.txt','.py','.json','.jsonl','.npz','.log','.csv')
                assert not files.read(name).startswith((b'RIFF', b'fLaC'))
            files.extractall(tmp)
        root = Path(tmp)/'speech-generation'
        assert len(list(root.rglob('*.flac'))) == 0
        for f in (root/REC).iterdir():
            assert f.read_bytes() == (ROOT/REC/f.name).read_bytes()
        checker = REVIEW/'part16-voice-check.py'
        result = command([checker], root)
        assert '204' in result
        seed = Path('labs/106-speech-generation/seed-audio-v1')
        command([seed/'run.py', '--out', 'my-seed-run'], root)
        command([seed/'verify_saved.py', 'my-seed-run'], root)
        text = (ROOT/'docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md').read_text('utf8')
        code = text.split('保存为 `find_runs.py`',1)[1].split('```python\n',1)[1].split('\n```',1)[0]
        (root/'find_runs.py').write_text(code, 'utf8')
        lookup = command(['find_runs.py'], root).splitlines()
        assert lookup[0] == '204 195 62' and len(lookup) == 7
        assert [s.split()[0] for s in lookup[1:]] == [
            'D02-0019','D02-0099','D02-0131','D03-0011','D03-0023','D03-0053']
        trials = {r['id']: r for r in read(root/REC/'trials.json')['trials']}
        exports = []
        if run_files:
            sources = ('part16-voice/probe-v3','part16-voice-review/isolated-demo','part16-voice/full')
            for index, folder in enumerate(sources):
                src = ROOT/'.references'/folder
                dst = root/f'clips-{index}'
                args = [checker, '--run', src, '--export', dst]
                command(args, root)
                report = read(dst/'local.json')
                variants = [v for s in report['samples'] for v in s['variants']]
                actual = {r['file']:r for r in variants if 'file' in r}
                assert set(actual) == {f.name for f in dst.glob('*.wav')}
                assert len(actual) == (29 if index == 2 else 6) and len(variants) == len(actual) + 3
                for name, item in actual.items():
                    r = trials[item['id']]
                    assert item['matches_saved_wav'] and item['file_sha256'] == r['wav_sha256']
                    f = dst/name
                    assert sha(f) == r['wav_sha256'] and sha256(f.read_bytes()[44:]).hexdigest() == r['pcm_sha256']
                    assert item['chunk_samples'] == [c['samples'] for c in r['chunks']]
                command(args, root, 'FileExistsError')
                command([*args[:-1], root/'docs'/'private'], root, 'docs')
                assert not (root/'docs'/'private').exists()
                exports.append([len(variants), len(actual)])
        print(json.dumps(dict(zip=sha(ARCHIVE), members=len(names), requests=lookup, exports=exports)))
    assert not Path(tmp).exists()


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['--saved-runs']):
        raise SystemExit('Use default Python assertions. Optional: --saved-runs')
    audit(bool(sys.argv[1:]))
