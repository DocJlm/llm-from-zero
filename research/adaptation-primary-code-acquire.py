"""Download only named text files from fixed official commits; never execute them."""
from pathlib import Path
import hashlib
import json
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    ('microsoft/LoRA', 'c4593f060e6a368d7bb5af5273b8e42810cdef90',
     ['README.md', 'LICENSE.md', 'setup.py', 'loralib/__init__.py',
      'loralib/layers.py', 'loralib/utils.py', 'examples/NLG/src/model.py']),
    ('artidoro/qlora', '7f4e95a68dc076bea9b3a413d2b512eca6d004e5',
     ['README.md', 'LICENSE', 'requirements.txt', 'qlora.py',
      'scripts/finetune_guanaco_7b.sh', 'scripts/finetune_guanaco_65b.sh']),
]

for repo, commit, names in SOURCES:
    folder = ROOT / '.references/adaptation-primary' / repo
    folder.mkdir(parents=True, exist_ok=False)
    records = []
    for name in names:
        url = f'https://raw.githubusercontent.com/{repo}/{commit}/{name}'
        request = urllib.request.Request(url, headers={'User-Agent': 'llm-from-zero-source-research'})
        data = urllib.request.urlopen(request, timeout=60).read()
        destination = folder / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        records.append(dict(path=destination.relative_to(ROOT).as_posix(), upstream_path=name,
                            url=url, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                            status='acquired_not_read'))
        print(repo, name, len(data), flush=True)
    manifest = ROOT / f'research/manifests/adaptation-primary-{repo.replace("/", "--")}.json'
    manifest.write_text(json.dumps(dict(repository=repo, commit=commit,
                        obtained_at='2026-09-20', note='HEAD fixed by git ls-remote; not claimed as paper-time snapshot',
                        files=records), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
