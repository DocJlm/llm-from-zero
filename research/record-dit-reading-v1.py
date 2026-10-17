"""Bind the actual, individually authored reading observations to pinned files."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-dit/primary-v1'
NOTE=ROOT/'research/reading/multimodal-dit-primary-v1.md'
OUT=ROOT/'research/reading/multimodal-dit-primary-ledger-v1.json'
assert not OUT.exists()
def ident(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
text=NOTE.read_text(encoding='utf-8')
paper_parts=[text.split('## 正式论文逐页观察',1)[1].split('## 补充材料逐页观察',1)[0],
             text.split('## 补充材料逐页观察',1)[1].split('## 代码逐文件观察',1)[0]]
sources={}
for name in ['multimodal-dit-primary-v1.json','multimodal-dit-execution-v1.json']:
    m=json.loads((ROOT/'research/manifests'/name).read_text(encoding='utf-8'))
    assert m['complete'] and not m['failures']
    for f in m['files']:
        assert ident(ROOT/f['path'])=={k:f[k] for k in ('path','bytes','sha256')}
        sources[f['path']]=f
papers=[]
tool_groups=[[(1,2,'68b008'),(3,4,'01b82e'),(5,6,'92ac2a'),(7,8,'3715d0'),(9,11,'ab29b8')],
             [(1,2,'22938b'),(3,6,'5d6dea'),(7,10,'4bd660'),(11,14,'5bef08')]]
for stem,count,part,groups in zip(['dit-formal','dit-supp'],[11,14],paper_parts,tool_groups):
    obs={int(n):s.strip() for n,s in re.findall(r'^\| (\d+) \| (.+) \|$',part,re.M)}
    assert sorted(obs)==list(range(1,count+1))
    pages=[]
    for i in range(1,count+1):
        tool=next(k for a,b,k in groups if a<=i<=b)
        pages.append({'page':i,'status':'full_text_and_page_image_read',
                      'text':ident(BASE/stem/f'page-{i:02}.txt'),
                      'image':ident(BASE/stem/f'page-{i:02}.png'),
                      'text_tool':tool,'page_image_viewed':True,'observation':obs[i]})
    papers.append({'source':ident(BASE/(stem+'.pdf')),'pages':pages,'count':count})

code_part=text.split('## 代码逐文件观察',1)[1].split('## 相关Datawhale',1)[0]
rows=re.findall(r'^\| ([^|]+?) /([^|]+?) \| (.+) \|$',code_part,re.M)
assert len(rows)==13
tree=json.loads((BASE/'tree.json').read_text(encoding='utf-8'))
blob={r['path']:r for r in tree['tree'] if r['type']=='blob'}
code=[]
for name,scope,observation in rows:
    name=name.strip();p=BASE/'repo'/name;b=p.read_bytes()
    actual_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    assert actual_blob==blob[name]['sha'] and len(b)==blob[name]['size']
    row={'source':ident(p),'git_blob':actual_blob,'observation':observation}
    if name.endswith('.ipynb'):
        cells=json.loads(b)['cells']
        assert len(cells)==7
        assert sum(c['cell_type']=='code' for c in cells)==3
        assert all(c.get('execution_count') is None and not c.get('outputs') for c in cells)
        row.update(status='all_markdown_code_and_saved_output_fields_read',cells=7,
                   markdown_cells=4,code_cells=3,saved_outputs=0,executed_in_this_run=False,
                   tool='e73690')
    else:
        lines=len(b.decode('utf-8').splitlines());assert lines==int(scope)
        row.update(status='full_text_read',lines=lines)
    code.append(row)
assert sum(r.get('lines',0) for r in code)==2650
report={'created_at':datetime.now(timezone.utc).isoformat(),
        'reader':'main author','independent_review':False,'note':ident(NOTE),
        'commit':tree['sha'],'papers':papers,'code':code,
        'summary':{'pdf_pages_read':25,'full_text_files':12,'full_text_lines':2650,'notebook_cells':7},
        'excluded':['timestep_sampler.py','CODE_OF_CONDUCT.md','CONTRIBUTING.md',
                    'README external sample images','timm/diffusers dependencies','weights','datasets','linked papers'],
        'datawhale':{'new_full_read_credit':False,'prior_record':'research/reading/language-batch11o.jsonl',
                     'revisited_source_lines':[548,567],'remote_images_viewed':False},
        'execution_evidence':'research/dit-execution-check-v1.json',
        'full_models_run':False,'weights_downloaded':False}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report['summary']))
