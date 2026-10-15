"""Acquire fixed primary reports for1605; acquisition/rendering is not reading."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,shutil,subprocess
from urllib.request import Request,urlopen
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 'qwen2-vl':dict(arxiv='2409.12191v2',date='2024-10-03',title="Qwen2-VL: Enhancing Vision-Language Model's Perception of the World at Any Resolution",
                 blog='https://qwenlm.github.io/blog/qwen2-vl/'),
 'internvl15':dict(arxiv='2404.16821v2',date='2024-04-29',title='How Far Are We to GPT-4V? Closing the Gap to Commercial Multimodal Models with Open-Source Suites',
                  blog='https://internvl.github.io/blog/2024-04-30-InternVL-1.5/')}


def identity(p):
 b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def save(p,data):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(data)


def main():
 parser=argparse.ArgumentParser();parser.add_argument('key',choices=SOURCES);args=parser.parse_args()
 src=SOURCES[args.key];out=ROOT/'.references/multimodal-resolution'/f'{args.key}-primary-v1'
 manifest=ROOT/'research/manifests'/f'multimodal-resolution-{args.key}-primary-v1.json'
 assert not out.exists() and not manifest.exists()
 out.mkdir(parents=True)
 records=[]
 try:
  for url,name in [(f"https://arxiv.org/abs/{src['arxiv']}",'publication.html'),
                   (f"https://arxiv.org/pdf/{src['arxiv']}",'paper-arxiv-v2.pdf'),(src['blog'],'author-blog.html')]:
   with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-research/1.0'}),timeout=60) as response:
    chunks=[];size=0
    while True:
     chunk=response.read(1024*1024)
     if not chunk:break
     size+=len(chunk)
     if size>64*1024*1024:raise ValueError('report exceeds explicit64MiB acquisition limit')
     chunks.append(chunk)
    target=out/name;save(target,b''.join(chunks))
    records.append(dict(url=url,effective_url=response.geturl(),http_status=response.status,
      acquired_utc=datetime.now(timezone.utc).isoformat(),identity=identity(target),reading_status='acquired_not_read'))
  pdf=out/'paper-arxiv-v2.pdf';assert pdf.read_bytes().startswith(b'%PDF-')
  reader=PdfReader(pdf);texts=[]
  for n,page in enumerate(reader.pages,1):
   path=out/'text'/f'page-{n:02d}.txt'
   save(path,((page.extract_text(extraction_mode='layout') or '')+'\n').encode('utf-8'))
   texts.append(dict(page=n,identity=identity(path),status='extracted_not_read'))
  renderer=shutil.which('pdftoppm');assert renderer
  folder=out/'pages';folder.mkdir()
  run=subprocess.run([renderer,'-r','150','-png',str(pdf),str(folder/'page')],capture_output=True)
  save(out/'render.stderr.txt',run.stderr);assert run.returncode==0,run.stderr.decode(errors='replace')
  images=sorted(folder.glob('page-*.png'));assert len(images)==len(reader.pages)
  result=dict(created_utc=datetime.now(timezone.utc).isoformat(),key=args.key,publication=src['title'],
    version=src['arxiv'],version_date=src['date'],status='acquired_extracted_rendered_not_read',
    records=records,pdf=identity(pdf),page_count=len(reader.pages),texts=texts,
    images=[dict(page=n,identity=identity(p),status='rendered_not_viewed') for n,p in enumerate(images,1)],
    dpi=150,renderer=renderer,script=identity(Path(__file__)),weights_downloaded=False,models_executed=False)
  save(manifest,(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
  print(json.dumps(dict(key=args.key,pages=len(reader.pages),pdf=identity(pdf),manifest=identity(manifest))))
 except Exception as exc:
  save(out/'acquisition-error.json',(json.dumps(dict(type=type(exc).__name__,message=str(exc),completed=records),ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
  raise


if __name__=='__main__':main()
