"""Freeze selected installed sources and upstream versioned documentation; not a reading claim."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.references/sft-template-primary'
DEST.mkdir(parents=True, exist_ok=True)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'llm-from-zero-research'})
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read()

tag_output = subprocess.run(['git', 'ls-remote', '--tags',
    'https://github.com/huggingface/transformers.git', 'refs/tags/v4.57.6*'],
    check=True, capture_output=True, text=True, encoding='utf-8', timeout=45).stdout
refs = dict(line.split()[::-1] for line in tag_output.splitlines())
commit = refs.get('refs/tags/v4.57.6^{}', refs['refs/tags/v4.57.6'])
items = []
for relative in ('tokenization_utils_base.py', 'utils/chat_template_utils.py'):
    local = ROOT / '.venv/Lib/site-packages/transformers' / relative
    output = DEST / 'transformers-4.57.6' / relative
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(local, output)
    url = f'https://raw.githubusercontent.com/huggingface/transformers/{commit}/src/transformers/{relative}'
    upstream = fetch(url)
    items.append({'path': output.relative_to(ROOT).as_posix(), 'sha256': sha(output),
                  'url': url, 'upstream_sha256': hashlib.sha256(upstream).hexdigest(),
                  'installed_matches_upstream': upstream == output.read_bytes(), 'status': 'acquired'})
for name in ('chat_templating.md', 'chat_templating_writing.md', 'chat_templating_multimodal.md'):
    url = f'https://raw.githubusercontent.com/huggingface/transformers/{commit}/docs/source/en/{name}'
    try:
        body = fetch(url)
    except Exception as error:
        items.append({'url': url, 'status': 'failed', 'error': str(error)})
        continue
    output = DEST / 'transformers-4.57.6/docs' / name
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(body)
    items.append({'path': output.relative_to(ROOT).as_posix(), 'sha256': sha(output),
                  'url': url, 'status': 'acquired'})
qwen = ROOT / '.references/huggingface/Qwen/qwen3-initial/Qwen3-0.6B/c1899de289a04d12100db370d81485cdf75e47ca'
for name in ('tokenizer_config.json', 'tokenizer.json', 'config.json', 'generation_config.json'):
    path = qwen / name
    items.append({'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path),
                  'url': f'https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/{name}',
                  'status': 'existing_snapshot', 'revision': 'c1899de289a04d12100db370d81485cdf75e47ca'})
result = {'scope': 'acquisition and identity only, not full reading', 'transformers_version': '4.57.6',
          'transformers_commit': commit, 'sources': items}
out = ROOT / 'research/manifests/sft-template-primary.json'
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
