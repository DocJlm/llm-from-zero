"""Acquire versioned primary reports and prepare page evidence; no reading credit."""
import os as _book_tool_os
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request
import concurrent.futures, datetime, hashlib, json, re, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
C = R / '.references' / D.name
P = Path((_book_tool_os.environ.get('LLM_BOOK_POPPLER_BIN') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin'))
T = Path('C:/Program Files/Git/mingw64/bin/pdftotext.exe')
BASE = '2d4b7e505627e2b7c78f6a6c8e69277c5ec871fd'

def record(path, kind):
    raw = path.read_bytes()
    return {'path': path.relative_to(R).as_posix(), 'kind': kind,
            'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def save(path, obj):
    with path.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')

assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R).decode().strip() == BASE
assert not subprocess.check_output(['git', 'diff', 'HEAD', '--name-only'], cwd=R).strip()
for tool in [P/'pdfinfo.exe', P/'pdftoppm.exe', T]:
    assert tool.is_file(), str(tool)
for rel in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md',
            'research/implementation-log.md', 'research/model-source-inbox.json']:
    dest = D/'before'/rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open('xb') as f:
        f.write((R/rel).read_bytes())
save(D/'start.json', {'parent_commit': BASE, 'previous_goal_turn': 'progress',
     'goal_status': 'active', 'date': '2026-10-27', 'formal_content': 389,
     'navigation': 7, 'new_agents': 0, 'model_calls': 0, 'public_release': False})

def prepare(item):
    name, ident = item
    primary = []
    for kind, endpoint, suffix in [('HTML', 'abs', 'html'), ('PDF', 'pdf', 'pdf')]:
        url = f'https://arxiv.org/{endpoint}/{ident}'
        opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
        with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-audit'}), timeout=55) as resp:
            raw, resolved, status = resp.read(), resp.url, resp.status
        target = C / ('papers' if kind == 'PDF' else 'pages') / (name+'.'+suffix)
        target.parent.mkdir(parents=True, exist_ok=True)
        if kind == 'PDF': assert raw.startswith(b'%PDF')
        with target.open('xb') as f: f.write(raw)
        primary.append({**record(target, kind), 'requested_url': url, 'url': resolved,
                        'http_status': status, 'reading_state_at_acquisition': 'unread'})
    pdf = C/'papers'/(name+'.pdf')
    dest = C/'text'/name
    dest.mkdir(parents=True)
    info = subprocess.check_output([str(P/'pdfinfo.exe'), str(pdf)])
    (dest/'pdfinfo.txt').write_bytes(info)
    pages = int(re.search(rb'Pages:\s+(\d+)', info).group(1))
    full = dest/'all.txt'
    subprocess.run([str(T), '-layout', '-enc', 'UTF-8', str(pdf), str(full)], check=True)
    parts = full.read_text('utf-8').split('\f')
    if not parts[-1].strip(): parts.pop()
    assert len(parts) == pages
    rows = []
    for i, text in enumerate(parts, 1):
        target = dest/f'page-{i:03d}.txt'
        target.write_text(text, encoding='utf-8', newline='\n')
        rows.append({'page': i, 'lines': len(text.splitlines()), 'characters': len(text),
                     'text': record(target, 'derived_page_text')})
    images = C/'rendered'/name
    images.mkdir(parents=True)
    subprocess.run([str(P/'pdftoppm.exe'), '-scale-to', '1800', '-png', str(pdf), str(images/'page')],
                   check=True, capture_output=True)
    pngs = sorted(images.glob('page-*.png'))
    assert len(pngs) == pages
    for row, png in zip(rows, pngs): row['image'] = record(png, 'derived_page_image')
    print(name, pages, flush=True)
    result = {'name': name, 'version': ident, 'pages': pages, 'primary_sources': primary,
              'page_records': rows, 'extra_derived': [record(full, 'derived_full_text'),
              record(dest/'pdfinfo.txt', 'derived_pdf_metadata')], 'reading_credit': 0}
    save(D/(name+'-acquisition.json'), result)
    return result

with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    rows = list(pool.map(prepare, [('seedream2-v1','2503.07703v1'),
                     ('rewarddance-v1','2509.08826v1'), ('hyper-bagel-v1','2509.18824v1')]))
save(D/'pdf-index.json', {'retrieved_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
     'documents': rows, 'reading_credit': 0})
print(json.dumps({'prepared_reports': len(rows), 'pages': sum(r['pages'] for r in rows), 'reading_credit': 0}))
