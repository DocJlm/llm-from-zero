"""Acquire the fixed arXiv v2 camera-ready paper after CVF HTML returned403."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util
import json
import shutil
import subprocess
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-llava15/primary-v1'
MANIFEST=ROOT/'research/manifests/multimodal-llava15-primary-v1.json'


def main():
    assert not MANIFEST.exists()
    spec=importlib.util.spec_from_file_location('acquire',ROOT/'research/acquire-clip-primary-v1.py')
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    records=[]
    for url,name in [('https://arxiv.org/abs/2310.03744v2','publication.html'),('https://arxiv.org/pdf/2310.03744v2','paper-arxiv-v2.pdf')]:
        _,record=helper.fetch(url,OUT/name);records.append(record)
    paper=OUT/'paper-arxiv-v2.pdf';assert paper.read_bytes().startswith(b'%PDF-')
    reader=PdfReader(paper);assert len(reader.pages)==15
    texts=[]
    for n,page in enumerate(reader.pages,1):
        p=OUT/'text'/f'page-{n:02d}.txt';helper.save(p,(page.extract_text(extraction_mode='layout')+'\n').encode('utf-8'))
        texts.append(dict(page=n,identity=helper.identity(p),status='extracted_not_read'))
    renderer=shutil.which('pdftoppm');assert renderer
    folder=OUT/'pages';folder.mkdir(parents=True,exist_ok=True)
    if len(list(folder.glob('page-*.png')))!=15:
        process=subprocess.run([renderer,'-r','150','-png',str(paper),str(folder/'page')],capture_output=True,check=True)
        helper.save(OUT/'render.stderr.txt',process.stderr)
    images=sorted(folder.glob('page-*.png'));assert len(images)==15
    result=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='acquired_extracted_rendered_not_read',
                publication='Improved Baselines with Visual Instruction Tuning; arXiv2310.03744v2 camera-ready2024-05-15',
                version_boundary='LLaVA1.5; distinct from original Visual Instruction Tuning',
                acquisition_note='CVF HTML403 turn680view0; switched to independent public author arXiv fixed-v2 source, no retry against access control',
                records=records,pdf=helper.identity(paper),page_count=15,texts=texts,
                images=[dict(page=n,identity=helper.identity(p),status='rendered_not_viewed') for n,p in enumerate(images,1)],
                dpi=150,renderer=renderer,weights_downloaded=False,models_executed=False)
    helper.save(MANIFEST,(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST),paper=helper.identity(paper),pages=15)))


if __name__=='__main__':main()
