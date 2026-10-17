"""Cache selected primary FFmpeg sources matching the existing CLI build.

Acquisition is not reading. Sources stay in ignored .references; no binaries,
packages, media, or model weights are downloaded or executed by this script.
"""
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
import datetime
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.references/multimodal-video/timing-primary-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-video-timing-primary-v1.json'
SHORT_COMMIT = 'fa5a605542'
PATHS = [
    'doc/ffmpeg.texi', 'doc/ffprobe.texi', 'doc/filters.texi',
    'libavutil/frame.h', 'libavcodec/packet.h', 'libavformat/avformat.h',
    'fftools/ffprobe.c', 'LICENSE.md',
]


def identity(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest(),
            'lines': len(data.decode('utf-8').splitlines())}


def main():
    if DEST.exists() or MANIFEST.exists():
        raise SystemExit('Existing version refused; inspect prior outcome before another run.')
    DEST.mkdir(parents=True)
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    attempts = []

    def fetch(url, relative):
        target = DEST / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-source-reader'}), timeout=40) as response:
                data = response.read()
                status = response.status
            target.write_bytes(data)
            row = {'url': url, 'http_status': status, **identity(target), 'reading_state': 'not_read'}
            attempts.append(row)
            return data
        except Exception as exc:
            attempts.append({'url': url, 'error': repr(exc), 'reading_state': 'not_read'})
            raise
        finally:
            (DEST / 'acquisition-attempts.json').write_text(json.dumps(attempts, indent=2)+'\n', encoding='utf-8')

    commit_bytes = fetch('https://api.github.com/repos/FFmpeg/FFmpeg/commits/'+SHORT_COMMIT, 'commit.json')
    commit = json.loads(commit_bytes)
    revision = commit['sha']
    assert revision.startswith(SHORT_COMMIT)
    for name in PATHS:
        fetch('https://raw.githubusercontent.com/FFmpeg/FFmpeg/'+revision+'/'+name, name)

    runtime = []
    for name in ('ffmpeg', 'ffprobe'):
        executable = Path('C:/ffmpeg/bin') / (name+'.exe')
        p = subprocess.run([str(executable), '-version'], capture_output=True, check=True)
        assert SHORT_COMMIT.encode() in p.stdout
        output = DEST / (name+'-version.txt')
        output.write_bytes(p.stdout)
        binary = executable.read_bytes()
        runtime.append({'name':name, 'executable':str(executable), 'bytes':len(binary),
                        'sha256':hashlib.sha256(binary).hexdigest(), 'version_record':identity(output),
                        'executed_scope':'version only; no media decode/encode'})

    manifest = {'scope':'Acquisition and local version identity only; reading recorded separately',
        'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'repository':'FFmpeg/FFmpeg', 'commit':revision,
        'commit_date':commit['commit']['committer']['date'],
        'selection':'Existing N-116328-gfa5a605542-20240718 binary, not a claim of newest FFmpeg',
        'files':attempts, 'runtime':runtime, 'models_or_media_run':False}
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'manifest':str(MANIFEST),'revision':revision,'source_files':len(PATHS),'reading':'not_read'}))


if __name__ == '__main__':
    main()
