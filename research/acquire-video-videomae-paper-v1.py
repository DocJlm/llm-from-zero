"""Cache official NeurIPS PDFs and per-page text/PNG; acquisition is not reading."""
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from datetime import datetime, timezone
import hashlib
import json
import shutil
import subprocess
import fitz

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.references/multimodal-video/videomae-paper-v1'
OUT=ROOT/'research/manifests/multimodal-video-videomae-paper-v1.json'
BASE='https://papers.neurips.cc/paper_files/paper/2022/file/416f9cb3276121c42eebb86352a4354a-'


def identity(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def main():
    if DEST.exists() or OUT.exists():raise SystemExit('Preserve original acquisition; inspect prior outcome.')
    renderer=shutil.which('pdftoppm')
    if not renderer:raise SystemExit('Existing Poppler renderer required; no installation.')
    DEST.mkdir(parents=True);(DEST/'text').mkdir();(DEST/'pages').mkdir()
    opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    record={'title':'VideoMAE: Masked Autoencoders are Data-Efficient Learners for Self-Supervised Video Pre-Training',
      'landing_page':'https://papers.neurips.cc/paper_files/paper/2022/hash/416f9cb3276121c42eebb86352a4354a-Abstract-Conference.html',
      'acquired_at':datetime.now(timezone.utc).isoformat(),'papers':[],
      'text_tool':'PyMuPDF Page.get_text(text)','renderer':renderer,'dpi':144,
      'reading_state':'not_read','complete':False}
    for name,suffix in [('main','Paper-Conference.pdf'),('supplement','Supplemental-Conference.pdf')]:
        url=BASE+suffix;p=DEST/(name+'.pdf')
        entry={'name':name,'url':url,'reading_state':'not_read','assets':[]}
        record['papers'].append(entry)
        try:
            with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-primary-reader'}),timeout=40) as r:data=r.read()
            if not data.startswith(b'%PDF-'):raise ValueError('Not a PDF')
            p.write_bytes(data);entry['source']=identity(p)
            with fitz.open(p) as doc:
                entry['pages']=len(doc);entry['metadata']=doc.metadata
                for i,page in enumerate(doc,1):
                    text_path=DEST/'text'/f'{name}-{i:02d}.txt'
                    text_path.write_bytes(page.get_text('text').encode('utf8'))
                    entry['assets'].append({'page':i,'text':identity(text_path),'reading_state':'not_read'})
            subprocess.run([renderer,'-png','-r','144',str(p),str(DEST/'pages'/name)],capture_output=True,check=True)
            images=sorted((DEST/'pages').glob(name+'-*.png'),key=lambda p:int(p.stem.split('-')[-1]))
            assert len(images)==entry['pages']
            for asset,image in zip(entry['assets'],images):asset['image']=identity(image)
        except Exception as exc:
            entry['error']=repr(exc);raise
        finally:
            OUT.write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    record['complete']=True
    OUT.write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    print(json.dumps({'pages':[(p['name'],p['pages']) for p in record['papers']],'read':False,'executed_models':False}))


if __name__=='__main__':main()
