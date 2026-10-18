from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
def identity(path):
    b=(ROOT/path).read_bytes();return {'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
lora=json.loads((ROOT/'research/manifests/adaptation-primary-lora-v2.json').read_text(encoding='utf-8'))
assert identity(lora['pdf']['path'])==lora['pdf']
pages=[]
for i in [1,4,5,10,23,24]:
    old=next(p for p in lora['pages'] if p['page']==i)
    for k in ['text','image']:assert identity(old[k]['path'])==old[k]
    pages.append({'page':i,'text':old['text'],'image':old['image'],'text_reread':True,'image_viewed':True})
code=identity('.references/adaptation-primary/microsoft/LoRA/loralib/layers.py');assert code['sha256']=='ea9fa6bd0930dfbf5af08440f6c71aeab3408cf07d3cca7620c86c45ea730797'
pineau=identity('.references/research-methods/pineau-2021/paper.pdf');assert pineau['sha256']=='09e3ba1d1c3dc7111bc3dc112f40c5d0f3d9dbc4b8198ef8bdc48eb852f4da29'
manifest={'date':'2026-10-19','scope':'selected-region rereading of existing fixed sources, not new full-paper reading or execution','sources':[
{'id':'lora-v2','url':'https://arxiv.org/abs/2106.09685v2','version':'2106.09685v2','file':lora['pdf'],'pages':pages,'prior_full_reading':'research/reading/adaptation-primary-lora-reading.jsonl'},
{'id':'loralib-fixed','url':'https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/layers.py','version':'c4593f060e6a368d7bb5af5273b8e42810cdef90','file':code,'read_line_ranges':[[12,31],[90,153]],'execution':False,'paper_time_snapshot':False},
{'id':'pineau-2021','url':'https://jmlr.org/papers/v22/20-303.html','version':'JMLR22(164),2021','file':pineau,'pages':[{'page':i,'text':identity(f'.references/research-methods/pineau-2021/page-{i:02d}.txt'),'image':identity(f'.references/research-methods/pineau-2021/page-{i:02d}.png'),'text_reread':True,'image_viewed':i==12} for i in [12,13]],'prior_full_reading':'research/reading/research-methods-pineau-ledger-v1.json'}],'actual_model_execution':False,'new_datawhale_reading':False}
p=ROOT/'research/manifests/research-evidence-sources-v1.json';assert not p.exists();p.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'sources':3,'reread_pdf_pages':8,'viewed_pdf_pages':7,'code_ranges':2,'executed_upstream':False}))
