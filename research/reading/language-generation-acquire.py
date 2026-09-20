"""Cache only fixed primary text/code sources for chapters 505-506."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / '.references/language-generation-primary'
CACHE.mkdir(parents=True, exist_ok=True)
MANIFEST = ROOT / 'research/manifests/language-generation-primary.json'

def fetch(url):
    with urlopen(Request(url, headers={'User-Agent':'llm-from-zero primary reading'}), timeout=60) as response:
        return response.read()

if MANIFEST.exists():
    print('Preserving existing snapshot manifest.')
else:
    version = 'v4.57.6'
    # Verified via git ls-remote refs/tags/v4.57.6^{}; unauthenticated API was rate-limited.
    commit = '753d61104116eefc8ffc977327b441ee0c8d599f'
    paths = ['docs/source/en/perplexity.md', 'src/transformers/generation/logits_process.py',
             'src/transformers/generation/utils.py', 'src/transformers/generation/stopping_criteria.py']
    sources = []
    for path in paths:
        url = f'https://raw.githubusercontent.com/huggingface/transformers/{commit}/{path}'
        data = fetch(url)
        destination = CACHE / Path(path).name
        if destination.exists(): raise FileExistsError(destination)
        destination.write_bytes(data)
        sources.append({'url':url,'repository':'huggingface/transformers','version':version,
                        'commit':commit,'path':path,'cache_path':destination.relative_to(ROOT).as_posix(),
                        'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'state':'acquired_not_read'})
    url = 'https://docs.python.org/3.12/library/random.html'
    data = fetch(url)
    destination = CACHE/'python-random.html'
    if destination.exists(): raise FileExistsError(destination)
    destination.write_bytes(data)
    sources.append({'url':url,'version':'Python 3.12 documentation snapshot',
                    'cache_path':destination.relative_to(ROOT).as_posix(),
                    'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'state':'acquired_not_read'})
    MANIFEST.write_text(json.dumps({'acquired_date':'2026-09-19','sources':sources},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'commit':commit,'sources':sources},ensure_ascii=False,indent=2))
