"""Cache fixed SVD paper and official repository identity. Acquisition is not reading."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
import hashlib
import json
import shutil
import subprocess
import fitz

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT/'.references/multimodal-video-generation/svd-v1'
MAN = ROOT/'research/manifests/multimodal-video-generation-svd-primary-v1.json'
URL = 'https://arxiv.org/pdf/2311.15127v1'
REPO = 'Stability-AI/generative-models'
REF = 'e8cd657656fa5d61688191730d0e03242bf4ed44'


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not DEST.exists() and not MAN.exists(), 'Inspect previous attempt before restarting.'
    text_tool = shutil.which('pdftotext')
    assert text_tool
    DEST.mkdir(parents=True)
    manifest = dict(title='Stable Video Diffusion: Scaling Latent Video Diffusion Models to Large Datasets',
                    revision='2311.15127v1', revision_date='2023-11-25', started_at=datetime.now(timezone.utc).isoformat(),
                    acquisition_state='started', reading_state='not_read', files=[], pages=[], failures=[],
                    model_weights_downloaded=False, upstream_code_executed=False)

    def save():
        MAN.write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf8')

    save()
    try:
        opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
        with opener.open(Request(URL, headers={'User-Agent': 'llm-from-zero-primary-reader'}), timeout=45) as response:
            data = response.read(50000001)
            final_url = response.url
        assert data.startswith(b'%PDF-') and len(data) <= 50000000
        pdf = DEST/'paper.pdf'
        pdf.write_bytes(data)
        manifest['files'].append(dict(**identity(pdf), url=URL, final_url=final_url))
        save()
        all_text = DEST/'all.txt'
        subprocess.run([text_tool, '-layout', '-enc', 'UTF-8', str(pdf), str(all_text)], check=True)
        pages = all_text.read_text(encoding='utf8').split('\f')
        with fitz.open(pdf) as document:
            assert len(pages) == len(document)+1 and not pages[-1].strip()
            manifest['page_count'] = len(document)
            manifest['pdf_metadata'] = document.metadata
            for number, (page, content) in enumerate(zip(document, pages), 1):
                txt, png = DEST/f'page-{number:02d}.txt', DEST/f'page-{number:02d}.png'
                txt.write_text(content, encoding='utf8', newline='\n')
                page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False).save(png)
                manifest['pages'].append(dict(page=number, text=identity(txt), image=identity(png), reading_state='not_read'))
        manifest['files'].append(identity(all_text))
        save()
        commit = json.loads(subprocess.check_output(['gh', 'api', f'repos/{REPO}/commits/{REF}']))
        tree = json.loads(subprocess.check_output(['gh', 'api', f'repos/{REPO}/git/trees/{commit["sha"]}?recursive=1']))
        assert not tree.get('truncated')
        for name, payload in [('commit.json', commit), ('tree.json', tree)]:
            path = DEST/name
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
            manifest['files'].append(identity(path))
        manifest['repository'] = dict(name=REPO, commit=commit['sha'], commit_date=commit['commit']['committer']['date'],
                                      tree_entries=len(tree['tree']), code_reading_state='not_read')
        manifest['tools'] = dict(pdftotext=text_tool, renderer='PyMuPDF', scale=1.5)
        manifest['acquisition_state'] = 'complete'
        print(json.dumps(dict(paper=manifest['files'][0], pages=manifest['page_count'], repository=manifest['repository'],
                              candidate_files=[r['path'] for r in tree['tree'] if r['type']=='blob' and
                                  ('svd' in r['path'] or 'video' in r['path'] or r['path'] in ['README.md','LICENSE', 'sgm/models/autoencoder.py'])]), ensure_ascii=False))
    except Exception as exc:
        manifest['failures'].append(dict(error=repr(exc), time=datetime.now(timezone.utc).isoformat()))
        raise
    finally:
        save()


if __name__ == '__main__':
    main()
