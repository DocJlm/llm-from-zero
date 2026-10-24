from pathlib import Path
import importlib.util,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-code-v1'
spec=importlib.util.spec_from_file_location('fetcher',R/'research/hunyuan-vision-ocr-primary-v1/acquire-intake.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.D=D;m.C=C
sha='50e35cc0ca18ec19b80653690de553e6decf74f5'
base='src/transformers/models/hunyuan_vl'
listing=m.batch([('transformers/module-list.json',f'https://api.github.com/repos/huggingface/transformers/contents/{base}?ref={sha}')]);m.save('transformers-list-acquisition.json',listing)
files=m.read(C/'transformers/module-list.json');names=[x['path'] for x in files if x['type']=='file' and x['name'].endswith('.py')]
names += ['src/transformers/image_processing_backends.py','src/transformers/image_processing_utils.py','src/transformers/modeling_rope_utils.py','LICENSE']
rows=m.batch([('transformers/'+n,'https://raw.githubusercontent.com/huggingface/transformers/'+sha+'/'+n) for n in names])
m.save('acquisition-transformers.json',{'repo':'huggingface/transformers','sha':sha,'reason':'Inspect native HunYuanVL imported by current OCR training; pinned version for study, not installation or tested full-framework compatibility','sources':rows,'download_not_read':True});assert all(x.get('status')==200 for x in rows)
