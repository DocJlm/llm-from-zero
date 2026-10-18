"""Acquire fixed Self Forcing v2 and official source identity; acquisition is not reading."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
import hashlib
import json
import shutil
import subprocess
import fitz

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT/'.references/multimodal-video-generation/self-forcing-v2'
MAN = ROOT/'research/manifests/multimodal-video-generation-self-forcing-primary-v1.json'
URL = 'https://arxiv.org/pdf/2506.08009v2'
REPO = 'guandeh17/Self-Forcing'
# Initial main lookup: 8db5b0; pin the observed identity for future acquisition.
REF = '33593df3e81fa3ec10239271dd2c100facac6de1'


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not DEST.exists() and not MAN.exists(), 'Inspect previous attempt before retry.'
    text_tool = shutil.which('pdftotext')
    assert text_tool
    DEST.mkdir(parents=True)
    record = dict(title='Self Forcing: Bridging the Train-Test Gap in Autoregressive Video Diffusion',
                  revision='2506.08009v2', revision_date='2025-11-10', started_at=datetime.now(timezone.utc).isoformat(),
                  state='acquiring', reading_state='not_read', files=[], pages=[], failures=[],
                  upstream_code_run=False, model_weights_or_datasets_downloaded=False)

    def save():
        MAN.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf8')

    save()
    try:
        opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
        with opener.open(Request(URL, headers={'User-Agent': 'llm-from-zero-primary-reader'}), timeout=45) as response:
            data = response.read(60000001)
            final_url = response.url
        assert data.startswith(b'%PDF-') and len(data) <= 60000000
        pdf = DEST/'paper.pdf'; pdf.write_bytes(data)
        record['files'].append(dict(**identity(pdf), url=URL, final_url=final_url)); save()
        all_text = DEST/'all.txt'
        subprocess.run([text_tool, '-layout', '-enc', 'UTF-8', str(pdf), str(all_text)], check=True)
        pages = all_text.read_text(encoding='utf8').split('\f')
        with fitz.open(pdf) as document:
            assert len(pages) == len(document)+1 and not pages[-1].strip()
            record['page_count'] = len(document)
            record['pdf_metadata'] = document.metadata
            for number, (page, content) in enumerate(zip(document, pages), 1):
                txt, png = DEST/f'page-{number:02d}.txt', DEST/f'page-{number:02d}.png'
                txt.write_text(content, encoding='utf8', newline='\n')
                page.get_pixmap(matrix=fitz.Matrix(1.5,1.5), alpha=False).save(png)
                record['pages'].append(dict(page=number, text=identity(txt), image=identity(png), reading_state='not_read'))
        record['files'].append(identity(all_text)); save()
        commit = json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/commits/{REF}']))
        tree = json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/git/trees/{commit["sha"]}?recursive=1']))
        assert not tree.get('truncated')
        for name,payload in [('commit.json',commit),('tree.json',tree)]:
            path=DEST/name; path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
            record['files'].append(identity(path))
        record['repository'] = dict(name=REPO,commit=commit['sha'],commit_date=commit['commit']['committer']['date'],tree_entries=len(tree['tree']))
        record['tools'] = dict(pdftotext=text_tool,renderer='PyMuPDF',scale=1.5)
        record['state'] = 'complete'
        print(json.dumps(dict(pdf=record['files'][0],pages=record['page_count'],repository=record['repository'],
                              candidate_files=[dict(path=r['path'],bytes=r.get('size')) for r in tree['tree'] if r['type']=='blob' and
                                  (any(s in r['path'].lower() for s in ['causal','self_forcing','training','rolling']) or r['path'] in ['README.md','LICENSE'])]),ensure_ascii=False))
    except Exception as exc:
        record['failures'].append(dict(error=repr(exc),time=datetime.now(timezone.utc).isoformat()))
        raise
    finally:
        save()


if __name__=='__main__':main()
