"""Pin selected Kimi primary reports; acquisition is not a reading record."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from urllib.request import Request, urlopen

from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
REPOS = {
    'Kimi-K3': ('main', ['README.md', 'LICENSE', 'k3_tech_report.pdf']),
    'Attention-Residuals': ('master', ['README.md', 'Attention_Residuals.pdf']),
    'Kimi-Linear': ('master', ['README.md', 'LICENSE', 'tech_report.pdf']),
}


def fetch(url, destination, limit=60_000_000):
    if destination.exists():
        return destination.read_bytes()
    with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero-research'}), timeout=60) as response:
        data = response.read(limit + 1)
    assert len(data) <= limit, 'Inspect source larger than planned limit'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    return data


def pdf_pages(target):
    document = PdfReader(target)
    renders = pdfium.PdfDocument(target)
    folder = target.parent / (target.stem + '-pages')
    folder.mkdir(exist_ok=True)
    for index, page in enumerate(document.pages, 1):
        (folder / f'page-{index:03}.txt').write_text(page.extract_text() or '', encoding='utf-8')
        renders[index - 1].render(scale=1.5).to_pil().save(folder / f'page-{index:03}.png')
    return len(document.pages)


def acquire_repo(item):
    repo, (branch, names) = item
    manifest = ROOT / 'research/manifests' / f'kimi-primary-{repo.lower()}.json'
    if manifest.exists():
        return {'preserved': manifest.name}
    info = json.loads(subprocess.check_output(['gh', 'api', f'repos/MoonshotAI/{repo}/commits/{branch}'], encoding='utf-8'))
    commit = info['sha']
    records = []
    for name in names:
        url = f'https://raw.githubusercontent.com/MoonshotAI/{repo}/{commit}/{name}'
        path = ROOT / '.references/moonshot-primary' / repo / commit / name
        data = fetch(url, path)
        record = dict(path=name, url=url, cache=path.relative_to(ROOT).as_posix(), bytes=len(data),
                      sha256=hashlib.sha256(data).hexdigest(), state='acquired_not_read')
        if path.suffix == '.pdf':
            assert data.startswith(b'%PDF-')
            record['pages'] = pdf_pages(path)
        records.append(record)
    result = dict(repository=f'MoonshotAI/{repo}', commit=commit,
                  acquired_at=datetime.now(timezone.utc).isoformat(), files=records,
                  scope='Selected reports, README and license; no weights, corpus, API usage or implied full reading.')
    manifest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    # PDFium rendering remains sequential: it is not thread-safe.
    for item in REPOS.items():
        print(json.dumps(acquire_repo(item), ensure_ascii=False), flush=True)
