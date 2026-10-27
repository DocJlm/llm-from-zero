"""Acquire fixed public reports and official discovery pages, never weights."""
from pathlib import Path
import datetime, hashlib, json, subprocess
import requests

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
S = R/'.references/mistral-intake-v1'
D.mkdir(exist_ok=True)
S.mkdir(parents=True, exist_ok=True)
sources = [
    ('mistral7b-v1.pdf', 'https://arxiv.org/pdf/2310.06825v1', 'fixed_report_unread'),
    ('mixtral-v1.pdf', 'https://arxiv.org/pdf/2401.04088v1', 'fixed_report_unread'),
    ('mistral7b-abs.html', 'https://arxiv.org/abs/2310.06825v1', 'version_metadata'),
    ('mixtral-abs.html', 'https://arxiv.org/abs/2401.04088v1', 'version_metadata'),
    ('ministral3-abs.html', 'https://arxiv.org/abs/2601.08584', 'discovery_only'),
    ('models.html', 'https://docs.mistral.ai/models', 'discovery_only'),
    ('research.html', 'https://mistral.ai/research/', 'discovery_only'),
    ('news.html', 'https://mistral.ai/news/', 'discovery_only'),
    ('mistral7b-blog.html', 'https://mistral.ai/news/announcing-mistral-7b', 'historical_blog_unread'),
    ('mixtral-blog.html', 'https://mistral.ai/news/mixtral-of-experts', 'historical_blog_unread'),
]
session = requests.Session()
session.trust_env = False
session.proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
for name, url, state in sources:
    path = S/name
    if path.exists():
        previous = [json.loads(s) for s in (D/'acquired.jsonl').read_text('utf8').splitlines()]
        row = next(x for x in previous if x['path'] == path.relative_to(R).as_posix())
        b = path.read_bytes()
        assert row['status_code'] == 200 and hashlib.sha256(b).hexdigest() == row['sha256']
        print(json.dumps({'file': name, 'reused_verified_download': True}), flush=True)
    else:
        response = session.get(url, timeout=60)
        row = {'url': url, 'final_url': response.url, 'status_code': response.status_code,
               'content_type': response.headers.get('Content-Type'),
               'retrieved_at': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'state_at_acquisition': state}
        b = response.content
        row.update({'path': path.relative_to(R).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()})
        path.write_bytes(b)
        with (D/'acquired.jsonl').open('a', encoding='utf8', newline='\n') as f:
            f.write(json.dumps(row, ensure_ascii=False)+'\n')
        print(json.dumps({'file': name, 'status': response.status_code, 'bytes': len(b)}), flush=True)
        response.raise_for_status()
    if name.endswith('.pdf'):
        assert b.startswith(b'%PDF')
        stem = path.stem
        text = S/(stem+'-utf8.txt')
        assert not text.exists()
        subprocess.run(['C:/Program Files/Git/mingw64/bin/pdftotext.exe', '-enc', 'UTF-8', '-layout', str(path), str(text)], check=True)
        pages = text.read_text('utf8').split('\f')
        if not pages[-1].strip():
            pages.pop()
        out = S/stem
        out.mkdir()
        for i, page in enumerate(pages, 1):
            (out/f'p{i:02d}.txt').write_text(page, encoding='utf8', newline='\n')
        print(json.dumps({'file': name, 'extracted_pages': len(pages), 'read_credit': 0}), flush=True)
