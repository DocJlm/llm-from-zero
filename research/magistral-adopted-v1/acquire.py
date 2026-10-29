from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import datetime, hashlib, json, subprocess, threading
import requests

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
S = R / '.references' / D.name
M = ['HANDOFF.md', 'research/first-edition-remaining-20261021.md',
     'research/implementation-log.md', 'research/model-source-inbox.json']
LOCK = threading.Lock()

def write_json(p, obj):
    with p.open('x', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')

def record(p):
    b = p.read_bytes()
    return dict(path=p.relative_to(R).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())

def session():
    s = requests.Session()
    s.trust_env = False
    s.proxies = dict(http='http://127.0.0.1:7897', https='http://127.0.0.1:7897')
    return s

assert not S.exists()
S.mkdir(parents=True)
parent = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R).decode().strip()
assert parent == 'd39ff14f5a5fda3022fd74165332e4b34a26544a'
for rel in M:
    p = D / 'before' / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write((R / rel).read_bytes())
for scope in ['docs/zh-cn', 'labs']:
    b = subprocess.check_output(['git', 'ls-files', '-s', '-z', '--', scope], cwd=R)
    with (D / ('docs-index.bin' if scope.startswith('docs') else 'labs-index.bin')).open('xb') as f:
        f.write(b)
formal = json.loads((R / 'research/mistral-general-formal-v1/formal-lock.json').read_bytes())['files']
for row in formal:
    assert record(R / row['path']) == row
write_json(D / 'start.json', dict(parent_commit=parent, date='2026-10-29', goal_status='active',
    prior_formal_files=33, prior_articles=419, navigation=7, prior_lab_index=67218,
    earlier_source_snapshots=685, scope='Pinned Magistral versions and necessary adopted implementation',
    download_is_reading=False, maintenance_before=[record(D / 'before' / x) for x in M]))

repos = ['Magistral-Small-2506', 'Magistral-Small-2506_gguf', 'Magistral-Small-2507',
         'Magistral-Small-2507-GGUF', 'Magistral-Small-2509', 'Magistral-Small-2509-GGUF']
names = ['README.md', 'config.json', 'params.json', 'generation_config.json',
         'processor_config.json', 'preprocessor_config.json', 'special_tokens_map.json',
         'tokenizer_config.json', 'chat_template.jinja', 'SYSTEM_PROMPT.txt']

def acquire(name):
    repo = 'mistralai/' + name
    out = S / 'hf' / name
    out.mkdir(parents=True)
    s = session()
    rows = []
    def fetch(url, filename, revision=None):
        resp = s.get(url, timeout=55)
        resp.raise_for_status()
        assert len(resp.content) < 2 * 1024 * 1024
        p = out / filename
        with p.open('xb') as f:
            f.write(resp.content)
        row = dict(**record(p), url=url, final_url=resp.url, status=resp.status_code,
                   repository=repo, revision=revision,
                   retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   lines=len(resp.text.splitlines()), state_at_acquisition='unread')
        rows.append(row)
        with LOCK, (D / 'acquired.jsonl').open('a', encoding='utf8', newline='\n') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
        return resp.content
    meta = json.loads(fetch('https://huggingface.co/api/models/' + repo, 'metadata.json'))
    sha = meta['sha']
    inventory = [x['rfilename'] for x in meta['siblings']]
    selected = [n for n in names if n in inventory]
    selected += sorted(n for n in inventory if '/' not in n and n.upper().startswith(('LICENSE', 'LICENCE')))
    for n in selected:
        fetch('https://huggingface.co/' + repo + '/resolve/' + sha + '/' + n, n, sha)
    result = dict(repository=repo, revision=sha, selected=selected, inventory=inventory,
                  gated=meta.get('gated'), metadata_license=meta.get('cardData', {}).get('license'),
                  weights_downloaded=0, new_reading_credit=0)
    print(json.dumps(result), flush=True)
    return result

with ThreadPoolExecutor(max_workers=3) as pool:
    results = list(pool.map(acquire, repos))
write_json(D / 'hf-inventory.json', results)
