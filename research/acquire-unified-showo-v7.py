"""Freeze primary Show-o paper and repository discovery metadata without model weights."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil
import subprocess
import requests
import fitz

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.references/multimodal-unified/showo-v7'
OUT=ROOT/'research/manifests/multimodal-unified-showo-primary-v1.json'
assert not DEST.exists() and not OUT.exists()
DEST.mkdir(parents=True)
def identity(p):
 b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
record=dict(title='Show-o: One Single Transformer to Unify Multimodal Understanding and Generation',revision='2408.12528v7',revision_date='2025-09-08',started_at=datetime.now(timezone.utc).isoformat(),state='acquiring',reading_state='not_read',files=[],pages=[])
def fetch(url,name):
 response=requests.get(url,timeout=45);response.raise_for_status();p=DEST/name;p.write_bytes(response.content)
 record['files'].append({**identity(p),'url':url,'final_url':response.url});return p
try:
 pdf=fetch('https://arxiv.org/pdf/2408.12528v7','paper.pdf')
 assert pdf.read_bytes().startswith(b'%PDF-')
 fetch('https://arxiv.org/abs/2408.12528v7','metadata.html')
 fetch('https://api.github.com/repos/showlab/Show-o/commits?until=2025-01-24T00:00:00Z&per_page=100','commits.json')
 renderer=shutil.which('pdftoppm') or str(Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe');assert Path(renderer).exists(),'pdftoppm unavailable'
 subprocess.run([renderer,'-r','110','-png',str(pdf),str(DEST/'page')],check=True,capture_output=True)
 doc=fitz.open(pdf);all_text=[]
 for i,page in enumerate(doc,1):
  text=page.get_text(sort=True);p=DEST/f'page-{i:02}.txt';p.write_text(text,encoding='utf8');all_text.append(text)
  image=DEST/f'page-{i:02}.png'
  if not image.exists():image=DEST/f'page-{i}.png'
  assert image.exists()
  record['pages'].append(dict(page=i,text=identity(p),image=identity(image),reading_state='not_read'))
 p=DEST/'all.txt';p.write_text('\n\f\n'.join(all_text),encoding='utf8');record['files'].append(identity(p))
 record.update(state='acquired',page_count=len(doc),finished_at=datetime.now(timezone.utc).isoformat())
except Exception as error:
 record.update(state='failed',error=repr(error));raise
finally:
 OUT.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({k:record[k] for k in ['revision','state','reading_state']}|{'pages':len(record['pages'])},ensure_ascii=False))
