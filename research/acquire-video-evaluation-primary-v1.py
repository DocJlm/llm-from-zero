"""Acquire fixed FVD/VBench primary PDFs; acquisition does not count as reading."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
import hashlib
import json
import shutil
import subprocess
import fitz

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-video-generation/evaluation-v1'
MAN=ROOT/'research/manifests/multimodal-video-evaluation-primary-v1.json'
SOURCES=[
    ('fvd-v2','Towards Accurate Generative Models of Video: A New Metric & Challenges','arXiv1812.01717v2,2019-03-27',
     'https://arxiv.org/pdf/1812.01717v2'),
    ('vbench-cvpr2024','VBench: Comprehensive Benchmark Suite for Video Generative Models','CVPR2024 proceedings final',
     'https://openaccess.thecvf.com/content/CVPR2024/papers/Huang_VBench_Comprehensive_Benchmark_Suite_for_Video_Generative_Models_CVPR_2024_paper.pdf'),
    ('vbench-cvpr2024-supp','VBench supplementary material','CVPR2024 official supplementary',
     'https://openaccess.thecvf.com/content/CVPR2024/supplemental/Huang_VBench_Comprehensive_Benchmark_CVPR_2024_supplemental.pdf')]


def identity(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def main():
    assert not BASE.exists() and not MAN.exists()
    text_tool=shutil.which('pdftotext');assert text_tool
    BASE.mkdir(parents=True)
    report=dict(started_at=datetime.now(timezone.utc).isoformat(),state='acquiring',papers=[],failures=[],
                reading_state='not_read',models_datasets_videos_downloaded=False,web_tools=['turn860view0','turn860view1','51f329'])
    def one(spec):
        key,title,version,url=spec;directory=BASE/key;directory.mkdir()
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-primary-reader'}),timeout=45) as response:
            data=response.read(60_000_001);final_url=response.url
        assert data.startswith(b'%PDF-') and len(data)<=60_000_000
        pdf=directory/'paper.pdf';pdf.write_bytes(data);all_text=directory/'all.txt'
        subprocess.run([text_tool,'-layout','-enc','UTF-8',str(pdf),str(all_text)],check=True)
        contents=all_text.read_text(encoding='utf8').split('\f');pages=[]
        with fitz.open(pdf) as doc:
            assert len(contents)==len(doc)+1 and not contents[-1].strip()
            for n,(page,content) in enumerate(zip(doc,contents),1):
                txt=directory/f'page-{n:02d}.txt';png=directory/f'page-{n:02d}.png'
                txt.write_text(content,encoding='utf8',newline='\n')
                page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(png)
                pages.append(dict(page=n,text=identity(txt),image=identity(png),reading_state='not_read'))
            metadata=doc.metadata
        return dict(key=key,title=title,version=version,pdf=dict(**identity(pdf),url=url,final_url=final_url),
                    text=identity(all_text),pages=pages,page_count=len(pages),metadata=metadata,reading_state='not_read')
    with ThreadPoolExecutor(max_workers=3) as pool:
        for spec,future in zip(SOURCES,[pool.submit(one,s) for s in SOURCES]):
            try:report['papers'].append(future.result())
            except Exception as exc:report['failures'].append(dict(source=spec[0],error=repr(exc)))
    report['state']='complete' if not report['failures'] else 'partial'
    report['tools']=dict(text=text_tool,renderer='PyMuPDF',scale=1.5)
    with MAN.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(papers=[dict(key=p['key'],pdf=p['pdf'],pages=p['page_count']) for p in report['papers']],failures=report['failures']),ensure_ascii=False))
    if report['failures']:raise SystemExit(1)


if __name__=='__main__':main()
