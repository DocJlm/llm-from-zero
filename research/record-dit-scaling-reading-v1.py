"""Bind two actually viewed tutorial images and metadata-only citation checks."""
from pathlib import Path
from datetime import datetime,timezone
from html.parser import HTMLParser
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
NOTE=ROOT/'research/reading/multimodal-dit-scaling-teaching-v1.md'
OUT=ROOT/'research/reading/multimodal-dit-scaling-ledger-v1.json'
assert not OUT.exists()
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
manifest=json.loads((ROOT/'research/manifests/multimodal-dit-scaling-teaching-v1.json').read_text(encoding='utf-8'))
assert manifest['complete'] and len(manifest['files'])==4 and not manifest['failures']
for f in manifest['files']:assert ident(ROOT/f['source']['path'])==f['source']
note=NOTE.read_text(encoding='utf-8')
observations=[note.split('图1的具体观察：',1)[1].split('\n\n图2',1)[0],
              note.split('图2的具体观察：',1)[1].split('\n\n这只关闭',1)[0]]
images=[]
for row,obs in zip(manifest['files'][:2],observations):
    assert row['source']['path'].endswith('.png')
    images.append({'source':row['source'],'original_path':row['original_path'],'git_blob':row['git_blob'],
                   'status':'image_pixels_viewed','tool':'tools.view_image via functions.exec after e6fd91',
                   'observation':obs})
class Meta(HTMLParser):
    def __init__(self):super().__init__();self.values={}
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='meta' and attrs.get('name','').startswith('citation_'):
            self.values.setdefault(attrs['name'],[]).append(attrs.get('content',''))
metadata=[]
for row,expected,version in zip(manifest['files'][2:],['Likelihood-Based Diffusion Language Models','RWKV: Reinventing RNNs for the Transformer Era'],['v1','v2']):
    parser=Meta();parser.feed((ROOT/row['source']['path']).read_text(encoding='utf-8'))
    assert expected in parser.values.get('citation_title',[])
    metadata.append({'source':row['source'],'url':row['url'],'title':expected,'version_seen':version,
                     'status':'title_authors_version_abstract_only','paper_full_read':False,
                     'observation':'Confirm source identity; 2305.13048 is a wrong bibliography target for the cited diffusion-language work.'})
chapter=ROOT/'.references/datawhalechina/diy-llm/docs/zh/chapter9/chapter9_Scaling_Laws.md'
assert ident(chapter)['sha256']=='ed64fa91bcab0e2ff2afe96bf1faeafcada066413fd3a3a45faf593ebe878da3'
report={'created_at':datetime.now(timezone.utc).isoformat(),'reader':'main author','independent':False,
        'note':ident(NOTE),'datawhale_commit':manifest['datawhale_commit'],'images':images,'metadata_only':metadata,
        'tutorial_revisit':{'source':ident(chapter),'ranges':[[548,570],[938,938]],'tool':'ab8040',
                            'previous_full_read_record':'research/reading/language-batch11o.jsonl'},
        'new_image_files_viewed':2,'new_full_tutorial_read_credit':False,'new_full_paper_read_credit':False,
        'remaining':'Other tutorial image gaps are unchanged; only section9.5 pair is closed.'}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'images_viewed':2,'metadata_pages':2,'new_full_paper_credit':False,'new_full_tutorial_credit':False}))
