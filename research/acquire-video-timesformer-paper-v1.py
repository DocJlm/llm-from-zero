"""Cache the PMLR main/supplement PDFs and make per-page reading assets."""
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
import hashlib
import json
import shutil
import subprocess
import fitz

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.references/multimodal-video/timesformer-paper-v1'
OUT=ROOT/'research/manifests/multimodal-video-timesformer-paper-v1.json'
URL='https://proceedings.mlr.press/v139/bertasius21a/'


def identity(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def main():
    if DEST.exists() or OUT.exists():raise SystemExit('Prior acquisition refused; inspect original outcome.')
    text_tool=shutil.which('pdftotext');render_tool=shutil.which('pdftoppm')
    if not text_tool or not render_tool:raise SystemExit('Existing Poppler tools required; no automatic installation.')
    DEST.mkdir(parents=True);(DEST/'text').mkdir();(DEST/'pages').mkdir()
    opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    downloads=[];papers=[]
    for name,remote in [('main','bertasius21a.pdf'),('supplement','bertasius21a-supp.pdf')]:
        url=URL+remote;p=DEST/(name+'.pdf')
        try:
            with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-primary-reader'}),timeout=40) as response:
                data=response.read()
            if not data.startswith(b'%PDF-'):raise ValueError('Response is not a PDF')
            p.write_bytes(data);downloads.append({'url':url,**identity(p),'reading_state':'not_read'})
        except Exception as exc:
            downloads.append({'url':url,'error':repr(exc),'reading_state':'not_read'});raise
        finally:
            (DEST/'acquisition-attempts.json').write_text(json.dumps(downloads,indent=2)+'\n',encoding='utf-8')
        with fitz.open(p) as document:
            count=len(document);metadata=document.metadata
        assets=[]
        for i in range(1,count+1):
            target=DEST/'text'/f'{name}-{i:02d}.txt'
            subprocess.run([text_tool,'-f',str(i),'-l',str(i),'-layout','-enc','UTF-8',str(p),str(target)],check=True,capture_output=True)
            assets.append({'page':i,'text':identity(target),'reading_state':'not_read'})
        subprocess.run([render_tool,'-png','-r','144',str(p),str(DEST/'pages'/name)],check=True,capture_output=True)
        pngs=sorted((DEST/'pages').glob(name+'-*.png'),key=lambda p:int(p.stem.split('-')[-1]))
        if len(pngs)!=count:raise ValueError('Rendered page count mismatch')
        for record,png in zip(assets,pngs):record['image']=identity(png)
        papers.append({'name':name,'source':downloads[-1],'pages':count,'pdf_metadata':metadata,'assets':assets,
                       'scope':'Extracted/rendered only; actual text/image reading recorded separately'})
    result={'title':'Is Space-Time Attention All You Need for Video Understanding?',
      'publication':'ICML2021 PMLR139:813-824; main12 pages and separate3-page supplement',
      'landing_page':'https://proceedings.mlr.press/v139/bertasius21a.html','papers':papers,
      'tools':{'pdftotext':text_tool,'pdftoppm':render_tool,'render_dpi':144},
      'upstream_code_or_model_run':False}
    OUT.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'papers':[(p['name'],p['pages']) for p in papers],'reading':'not_read','models_downloaded':False}))


if __name__=='__main__':main()
