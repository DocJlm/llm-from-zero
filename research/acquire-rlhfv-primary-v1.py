"""Preserve CVPR papers and selected discovery metadata; acquisition is not reading."""
from datetime import datetime, timezone
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
from urllib.parse import urljoin
from urllib.request import ProxyHandler, build_opener, install_opener

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-instruction/rlhfv-primary-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-instruction-rlhfv-primary-v1.json'


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pdfs = []

    def handle_starttag(self, tag, attrs):
        link = dict(attrs).get('href', '')
        if tag == 'a' and link.endswith('.pdf'):
            self.pdfs.append(urljoin('https://openaccess.thecvf.com', link))


def main():
    assert not MANIFEST.exists()
    spec = importlib.util.spec_from_file_location('primary', ROOT / 'research/acquire-clip-primary-v1.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    install_opener(build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'})))
    records = []
    for name in ['publication.html', 'rlhfv-commit.json', 'muffin-commit.json', 'dataset-api.json']:
        path = OUT / name
        record = json.loads(path.with_name(name + '.request.json').read_text(encoding='utf-8'))
        assert record['sha256'] == helper.identity(path)['sha256']
        records.append(dict(identity=helper.identity(path), request=record, reading_status='acquired_not_read'))
    links = Links()
    links.feed((OUT / 'publication.html').read_text(encoding='utf-8'))
    assert len(links.pdfs) == 2
    renderer = shutil.which('pdftoppm')
    assert renderer
    papers = []
    for name, url in zip(['main', 'supplement'], links.pdfs):
        assert ('/papers/' if name == 'main' else '/supplemental/') in url
        path = OUT / f'{name}-cvpr2024.pdf'
        raw, record = helper.fetch(url, path)
        assert raw.startswith(b'%PDF-')
        records.append(record)
        reader = PdfReader(path)
        count = len(reader.pages)
        texts = []
        for i, page in enumerate(reader.pages, 1):
            dest = OUT / name / 'text' / f'page-{i:02}.txt'
            helper.save(dest, (page.extract_text(extraction_mode='layout') + '\n').encode('utf-8'))
            texts.append(dict(page=i, identity=helper.identity(dest), status='extracted_not_read'))
        images_dir = OUT / name / 'pages'
        images_dir.mkdir(parents=True, exist_ok=True)
        images = sorted(images_dir.glob('page-*.png'))
        if len(images) != count:
            process = subprocess.run([renderer, '-r', '160', '-png', str(path), str(images_dir / 'page')],
                                     capture_output=True, check=True)
            helper.save(OUT / name / 'render.stderr.txt', process.stderr)
        images = sorted(images_dir.glob('page-*.png'))
        assert len(images) == count
        papers.append(dict(name=name, pdf=helper.identity(path), page_count=count, texts=texts,
                           images=[dict(page=i, identity=helper.identity(p), status='rendered_not_viewed')
                                   for i, p in enumerate(images, 1)]))
    commits = {}
    for repo, key in [('RLHF-V/RLHF-V', 'rlhfv'), ('thunlp/muffin', 'muffin')]:
        commit = json.loads((OUT / f'{key}-commit.json').read_text(encoding='utf-8'))['sha']
        commits[repo] = commit
        raw, record = helper.fetch(f'https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1', OUT / f'{key}-tree.json')
        tree = json.loads(raw)
        assert tree['sha'] == commit and not tree['truncated']
        records.append(record)
        if key == 'rlhfv':
            _, record = helper.fetch(f'https://raw.githubusercontent.com/{repo}/{commit}/readme.md', OUT / 'rlhfv-readme.md')
            records.append(record)
    revision = json.loads((OUT / 'dataset-api.json').read_text(encoding='utf-8'))['sha']
    _, record = helper.fetch(f'https://huggingface.co/datasets/openbmb/RLHF-V-Dataset/resolve/{revision}/README.md', OUT / 'dataset-card.md')
    records.append(record)
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='acquired_extracted_rendered_not_read',
                  records=records, papers=papers, commits=commits, dataset_revision=revision, renderer=renderer, dpi=160,
                  script=helper.identity(Path(__file__).resolve()),
                  limitations='No dataset parquet/images, weights, upstream execution, GPU or paid API; current source commits are pinned, not claimed original execution versions.')
    helper.save(MANIFEST, (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST), papers=[dict(name=p['name'], pdf=p['pdf'], pages=p['page_count']) for p in papers], commits=commits)))


if __name__ == '__main__':
    main()
