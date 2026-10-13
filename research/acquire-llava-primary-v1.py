"""Acquire the fixed NeurIPS2023 LLaVA paper; extraction/rendering are not reading."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util
import json
import shutil
import subprocess
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-llava/primary-v1'
MANIFEST=ROOT/'research/manifests/multimodal-llava-primary-v1.json'
PUBLICATION='https://proceedings.neurips.cc/paper_files/paper/2023/hash/6dcf277ea32ce3288914faf369fe6de0-Abstract-Conference.html'
PDF='https://proceedings.neurips.cc/paper_files/paper/2023/file/6dcf277ea32ce3288914faf369fe6de0-Paper-Conference.pdf'


def main():
    if MANIFEST.exists():raise RuntimeError('preserve existing manifest')
    spec=importlib.util.spec_from_file_location('acquire',ROOT/'research/acquire-clip-primary-v1.py')
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    records=[]
    for url,name in [(PUBLICATION,'publication.html'),(PDF,'paper-neurips2023.pdf')]:
        _,record=helper.fetch(url,OUT/name);records.append(record)
    paper=OUT/'paper-neurips2023.pdf'
    assert paper.read_bytes().startswith(b'%PDF-')
    reader=PdfReader(paper)
    assert len(reader.pages)==25
    texts=[]
    for number,page in enumerate(reader.pages,1):
        file=OUT/'text'/f'page-{number:02}.txt'
        helper.save(file,(page.extract_text(extraction_mode='layout')+'\n').encode('utf-8'))
        texts.append(dict(page=number,identity=helper.identity(file),reading_status='extracted_not_read'))
    renderer=shutil.which('pdftoppm')
    if not renderer:raise RuntimeError('Poppler required for page images')
    image_dir=OUT/'pages';image_dir.mkdir(parents=True,exist_ok=True)
    images=sorted(image_dir.glob('page-*.png'))
    if len(images)!=25:
        process=subprocess.run([renderer,'-r','150','-png',str(paper),str(image_dir/'page')],capture_output=True,check=True)
        helper.save(OUT/'render.stderr.txt',process.stderr)
    images=sorted(image_dir.glob('page-*.png'))
    assert len(images)==25
    result=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='acquired_extracted_rendered_not_read',
                publication='Visual Instruction Tuning, NeurIPS2023 fixed proceedings PDF, main/references/appendices in25pages',
                version_boundary='Original LLaVA paper; not Improved Baselines/LLaVA1.5 or later checkpoint documentation',
                records=records,pdf=helper.identity(paper),page_count=25,texts=texts,
                images=[dict(page=n,identity=helper.identity(p),reading_status='rendered_not_viewed') for n,p in enumerate(images,1)],
                renderer=renderer,dpi=150,code_acquired=False,weights_downloaded=False,models_executed=False)
    helper.save(MANIFEST,(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST),paper=helper.identity(paper),pages=25),ensure_ascii=False))


if __name__=='__main__':main()
