"""Acquire the fixed ViT v2 PDF and a contemporaneous official code snapshot.

Acquisition and text extraction are not reading. Upstream bytes stay ignored.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from urllib.request import Request, urlopen

from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-vit/primary-v1'


def identity(path):
    raw=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def save(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if path.read_bytes()!=raw:raise RuntimeError('existing acquisition differs: '+str(path))
    else:
        with path.open('xb') as f:f.write(raw)


def fetch(url,path):
    with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=45) as response:
        raw=response.read();meta=dict(url=url,effective_url=response.url,status=response.status,content_type=response.headers.get('Content-Type'))
    save(path,raw)
    return raw,dict(**meta,identity=identity(path),reading_status='acquired_not_read')


def main():
    report=ROOT/'research/manifests/multimodal-vit-primary-v1.json'
    if report.exists():raise RuntimeError('manifest already exists; preserve fixed inputs')
    records=[]
    raw,meta=fetch('https://arxiv.org/abs/2010.11929v2',OUT/'arxiv-v2.html');records.append(meta)
    raw,meta=fetch('https://arxiv.org/pdf/2010.11929v2',OUT/'vit-v2.pdf');records.append(meta)
    assert raw.startswith(b'%PDF-')
    reader=PdfReader(OUT/'vit-v2.pdf');assert len(reader.pages)==22
    texts=[]
    for i,page in enumerate(reader.pages,1):
        path=OUT/'text'/f'page-{i:02}.txt'
        save(path,(page.extract_text(extraction_mode='layout')+'\n').encode('utf-8'))
        texts.append(dict(page=i,identity=identity(path),lines=len(path.read_text(encoding='utf-8').splitlines()),reading_status='extracted_not_read'))
    # This is an explicit historical selection rule, not a claim that the paper
    # identified this exact code revision or that all experiments are reproduced.
    url='https://api.github.com/repos/google-research/vision_transformer/commits?until=2021-06-04T00%3A00%3A00Z&per_page=1'
    raw,meta=fetch(url,OUT/'historical-commit.json');records.append(meta)
    commit=json.loads(raw)[0]['sha']
    raw,meta=fetch(f'https://api.github.com/repos/google-research/vision_transformer/git/trees/{commit}?recursive=1',OUT/'tree.json');records.append(meta)
    tree=json.loads(raw);assert not tree.get('truncated')
    paths=[x['path'] for x in tree['tree'] if x['type']=='blob']
    adopted=[p for p in paths if p in ['README.md','LICENSE','vit_jax/models.py','vit_jax/checkpoint.py','vit_jax/checkpoints.py','vit_jax/configs/models.py','vit_jax/models_test.py']]
    assert 'vit_jax/models.py' in adopted,paths
    for path in adopted:
        _,meta=fetch(f'https://raw.githubusercontent.com/google-research/vision_transformer/{commit}/{path}',OUT/'code'/path);records.append(meta)
    renderer=shutil.which('pdftoppm')
    if not renderer:raise RuntimeError('Poppler renderer unavailable')
    image_dir=OUT/'pages';image_dir.mkdir(exist_ok=True)
    result=subprocess.run([renderer,'-r','130','-png',str(OUT/'vit-v2.pdf'),str(image_dir/'page')],capture_output=True,check=True)
    images=sorted(image_dir.glob('page-*.png'));assert len(images)==22
    manifest=dict(created_utc=datetime.now(timezone.utc).isoformat(),paper='2010.11929v2',pages=22,
                  revision_note='2021-06-03 v2 adds CLS/GAP discussion and corrects Figure5/Table6 compute figures; source text not yet read',
                  records=records,texts=texts,rendered_pages=[dict(page=i+1,identity=identity(p),reading_status='rendered_not_viewed') for i,p in enumerate(images)],
                  code_revision=commit,code_selection='last repository commit before 2021-06-04T00:00:00Z; contemporaneous reference, not paper-pinned provenance',
                  acquired_code_paths=adopted,renderer=renderer,renderer_stderr=result.stderr.decode('utf-8',errors='replace'),
                  status='acquired_extracted_rendered_not_read',models_executed=0,upstream_executed=False)
    save(report,(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps(dict(manifest=identity(report),pdf=identity(OUT/'vit-v2.pdf'),pages=22,code_revision=commit,code_files=adopted),ensure_ascii=False))


if __name__=='__main__':main()
