"""Pin the five official Gemma 4 IT configurations, without downloading weights."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
REPOS = [f'google/gemma-4-{size}-it' for size in ['E2B', 'E4B', '12B', '26B-A4B', '31B']]


def fetch(url):
    with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero-source-research/1.0'}), timeout=60) as response:
        return response.read()


def main():
    manifest = ROOT / 'research/manifests/gemma4-configs.json'
    if manifest.exists():
        raise FileExistsError(manifest)
    records = []
    for repo in REPOS:
        info = json.loads(fetch('https://huggingface.co/api/models/' + repo))
        revision = info['sha']
        available = {item['rfilename'] for item in info['siblings']}
        for name in ['config.json', 'generation_config.json', 'chat_template.jinja']:
            if name not in available:
                continue
            url = f'https://huggingface.co/{repo}/resolve/{revision}/{name}'
            path = ROOT / '.references/google-primary/gemma-4/configs' / repo.split('/')[1] / revision / name
            data = fetch(url)
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists() and path.read_bytes() != data:
                raise RuntimeError(f'Changed fixed source: {path}')
            path.write_bytes(data)
            records.append({'repository': repo, 'revision': revision, 'url': url,
                            'cache': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
                            'sha256': hashlib.sha256(data).hexdigest(), 'state': 'acquired_not_read'})
    payload = {'acquired_at': datetime.now(timezone.utc).isoformat(), 'files': records,
               'scope': 'Selected public configuration/template files only; acquisition is not reading; no weights or model execution.'}
    manifest.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == '__main__':
    main()
