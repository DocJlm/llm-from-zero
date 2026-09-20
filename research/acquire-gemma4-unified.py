"""Acquire selected official Unified implementation; no imports or model weights."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def fetch(url):
    with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero-research/1.0'}), timeout=60) as response:
        return response.read()


def main():
    target = ROOT / 'research/manifests/gemma4-unified.json'
    if target.exists():
        raise FileExistsError(target)
    repo = 'huggingface/transformers'
    revision = subprocess.check_output(
        ['gh', 'api', f'repos/{repo}/commits/main', '--jq', '.sha'],
        text=True, encoding='utf-8').strip()
    files = []
    for name in ['configuration_gemma4_unified.py', 'modeling_gemma4_unified.py',
                 'processing_gemma4_unified.py', 'image_processing_gemma4_unified.py',
                 'feature_extraction_gemma4_unified.py']:
        source_path = 'src/transformers/models/gemma4_unified/' + name
        url = f'https://raw.githubusercontent.com/{repo}/{revision}/{source_path}'
        data = fetch(url)
        cache = ROOT / '.references/google-primary/gemma-4/transformers' / revision / name
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(data)
        files.append({'url': url, 'cache': cache.relative_to(ROOT).as_posix(),
                      'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                      'state': 'acquired_not_read'})
    payload = {'repository': repo, 'revision': revision,
               'acquired_at': datetime.now(timezone.utc).isoformat(), 'files': files,
               'scope': 'Five selected source files, not a complete Transformers checkout; no model execution.'}
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == '__main__':
    main()
