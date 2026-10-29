from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import datetime, hashlib, importlib.util, json
import requests

D = Path(__file__).resolve().parent
R = D.parents[1]
S = R / '.references' / D.name
spec = importlib.util.spec_from_file_location('prior_acquire', R / 'research/mistral-general-primary-v1/acquire.py')
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
helper.D, helper.S = D, S
pages = [('overview', 'https://docs.mistral.ai/models'),
         ('lifecycle', 'https://docs.mistral.ai/inference/model-lifecycle'),
         ('changelog', 'https://docs.mistral.ai/resources/changelogs')]
for size in ['small', 'medium']:
    for version, date in [('1-0', '25-06'), ('1-1', '25-07'), ('1-2', '25-09')]:
        slug = f'magistral-{size}-{version}-{date}'
        pages.append((slug, 'https://docs.mistral.ai/models/' + slug))
helper.batch(pages, 'docs-acquired')

items = []
inventory = json.loads((D / 'hf-inventory.json').read_bytes())
for row in inventory:
    if 'tekken.json' in row['inventory']:
        repo, sha = row['repository'], row['revision']
        items.append((S / 'hf' / repo.split('/')[1] / 'tekken.json',
                      f'https://huggingface.co/{repo}/resolve/{sha}/tekken.json', repo, sha))
repo = 'vllm-project/vllm'
sha = '5df63a7203cdb9328d824a27b682e77c7b9928be'
for path in ['vllm/reasoning/mistral_reasoning_parser.py', 'vllm/reasoning/basic_parsers.py']:
    items.append((S / 'vllm' / path, f'https://raw.githubusercontent.com/{repo}/{sha}/{path}', repo, sha))

def fetch(item):
    p, url, repo, sha = item
    s = requests.Session()
    s.trust_env = False
    s.proxies = dict(http='http://127.0.0.1:7897', https='http://127.0.0.1:7897')
    response = s.get(url, timeout=55)
    response.raise_for_status()
    assert len(response.content) < 30 * 1024 * 1024
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write(response.content)
    return dict(**helper.rec(p), url=url, final_url=response.url, repository=repo, revision=sha,
                retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                state_at_acquisition='unread', lines=len(response.text.splitlines()))

with ThreadPoolExecutor(max_workers=3) as pool:
    rows = list(pool.map(fetch, items))
with (D / 'details-acquired.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(rows, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps([dict(path=x['path'], bytes=x['bytes'], lines=x['lines']) for x in rows]))
