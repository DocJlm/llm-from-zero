from pathlib import Path
import datetime, hashlib, json, sys
import requests

D = Path(__file__).resolve().parent
R = D.parents[1]
S = R / '.references' / D.name
repo, sha = 'vllm-project/vllm', '5df63a7203cdb9328d824a27b682e77c7b9928be'
for path in sys.argv[1:]:
    assert path.startswith(('vllm/', 'tests/')) and '..' not in path.split('/')
    p = S / 'vllm' / path
    assert not p.exists()
    url = f'https://raw.githubusercontent.com/{repo}/{sha}/{path}'
    s = requests.Session()
    s.trust_env = False
    s.proxies = dict(http='http://127.0.0.1:7897', https='http://127.0.0.1:7897')
    response = s.get(url, timeout=55)
    response.raise_for_status()
    b = response.content
    assert len(b) < 1024 * 1024
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write(b)
    row = dict(path=p.relative_to(R).as_posix(), url=url, repository=repo, revision=sha,
               bytes=len(b), sha256=hashlib.sha256(b).hexdigest(), lines=len(response.text.splitlines()),
               retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), state_at_acquisition='unread')
    with (D / 'code-acquired.jsonl').open('a', encoding='utf8', newline='\n') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(json.dumps(row))
