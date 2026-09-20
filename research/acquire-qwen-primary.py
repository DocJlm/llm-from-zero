"""Pin primary Qwen materials; acquisition is explicitly not reading."""
from datetime import datetime, timezone
import hashlib
import json
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
def get(url, limit=20_000_000):
    with urlopen(Request(url, headers={'User-Agent':'llm-from-zero research'}), timeout=45) as response:
        data=response.read(limit+1)
        assert len(data)<=limit
        return data, response.geturl()

def acquire_paper():
    dest=ROOT/'.references/papers/qwen3-v1'
    dest.mkdir(parents=True, exist_ok=True)
    target=dest/'source.pdf'
    manifest=ROOT/'research/manifests/qwen3-v1.json'
    if manifest.exists():
        print('Preserved qwen3-v1 manifest')
        return
    assert not target.exists(), 'Unmanifested source already exists'
    source_url='https://arxiv.org/pdf/2505.09388v1'
    data, resolved=get(source_url)
    assert data.startswith(b'%PDF-')
    target.write_bytes(data)
    pdf=PdfReader(target)
    renders=pdfium.PdfDocument(target)
    for number, page in enumerate(pdf.pages,1):
        (dest/f'page-{number:03}.txt').write_text(page.extract_text() or '',encoding='utf-8')
        renders[number-1].render(scale=1.5).to_pil().save(dest/f'page-{number:03}.png')
    record={'url':source_url,'resolved_url':resolved,'sha256':hashlib.sha256(data).hexdigest(),
            'bytes':len(data),'pages':len(pdf.pages),'cache':str(target.relative_to(ROOT)),
            'state':'acquired_not_read','acquired_at':datetime.now(timezone.utc).isoformat()}
    manifest.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record))

def acquire_current_readme():
    manifest=ROOT/'research/manifests/qwen3-8-repository-entry.json'
    if manifest.exists():
        print('Preserved qwen3.8 repository entry')
        return
    # gh reuses the already authenticated account without exposing credentials.
    commit=subprocess.run(['gh','api','repos/QwenLM/Qwen3.8/commits/main','--jq','.sha'],
                          capture_output=True,text=True,encoding='utf-8',check=True).stdout.strip()
    assert len(commit)==40 and all(c in '0123456789abcdef' for c in commit)
    dest=ROOT/'.references/QwenLM/Qwen3.8'/commit
    dest.mkdir(parents=True,exist_ok=True)
    files=[]
    for name in ['README.md','LICENSE']:
        data,url=get(f'https://raw.githubusercontent.com/QwenLM/Qwen3.8/{commit}/{name}',2_000_000)
        target=dest/name
        with target.open('xb') as stream: stream.write(data)
        files.append({'file':name,'url':url,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
    record={'repository':'QwenLM/Qwen3.8','commit':commit,'files':files,
            'state':'acquired_not_read','acquired_at':datetime.now(timezone.utc).isoformat()}
    manifest.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record))

if __name__=='__main__':
    acquire_paper()
    acquire_current_readme()
