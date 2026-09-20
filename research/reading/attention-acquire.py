"""Acquire fixed primary evidence for chapters 601-602; never marks reading."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request,urlopen
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('--nanogpt-commit',required=True)
args=parser.parse_args()
if len(args.nanogpt_commit)!=40 or any(c not in '0123456789abcdef' for c in args.nanogpt_commit):
    raise ValueError('Provide the observed fixed Git commit.')
sources=[
 ('attention-is-all-you-need-v1','https://arxiv.org/pdf/1706.03762v1','pdf'),
 ('pytorch-sdpa-2.8','https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.scaled_dot_product_attention.html','html'),
 ('pytorch-rnn-2.8','https://docs.pytorch.org/docs/2.8/generated/torch.nn.RNN.html','html'),
 ('nanogpt-model',f'https://raw.githubusercontent.com/karpathy/nanoGPT/{args.nanogpt_commit}/model.py','py'),
]
for label,url,extension in sources:
    directory=ROOT/'.references/attention-primary'/label
    manifest=ROOT/'research/manifests'/f'attention-{label}.json'
    if manifest.exists():
        print(f'Preserved {manifest.name}')
        continue
    directory.mkdir(parents=True,exist_ok=True)
    path=directory/('source.'+extension)
    if path.exists(): raise FileExistsError(path)
    with urlopen(Request(url,headers={'User-Agent':'llm-from-zero primary reading'}),timeout=60) as response:
        data=response.read()
    if extension=='pdf' and not data.startswith(b'%PDF-'): raise ValueError('Not PDF')
    path.write_bytes(data)
    record={'url':url,'acquired_date':'2026-09-19','cache_path':path.relative_to(ROOT).as_posix(),
            'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'state':'acquired_not_read'}
    if extension=='pdf':
        text_pdf=PdfReader(path)
        record['pages']=len(text_pdf.pages)
        visual=pdfium.PdfDocument(path)
        for number,page in enumerate(text_pdf.pages,1):
            (directory/f'page-{number:03}.txt').write_text(page.extract_text() or '',encoding='utf-8')
            visual_page=visual[number-1]
            bitmap=visual_page.render(scale=1.6)
            bitmap.to_pil().save(directory/f'page-{number:03}.png')
            bitmap.close()
            visual_page.close()
        visual.close()
    if label=='nanogpt-model': record['commit']=args.nanogpt_commit
    manifest.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record,ensure_ascii=False))
