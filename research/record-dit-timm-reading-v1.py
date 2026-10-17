"""Record only the dependency ranges actually read during the DiT section2-4 work."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import json
import re

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-dit/timm-1.0.22-v1'
OUT=ROOT/'research/reading/multimodal-dit-timm-ledger-v1.json'
NOTE=ROOT/'research/reading/multimodal-dit-timm-v1.md'
assert not OUT.exists()
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
manifest=json.loads((ROOT/'research/manifests/multimodal-dit-timm-v1.json').read_text(encoding='utf-8'))
assert manifest['complete'] and not manifest['failures']
for row in manifest['files']:
    assert ident(ROOT/row['source']['path'])==row['source']
    if 'installed' in row:
        assert ident(ROOT/row['installed']['path'])==row['installed']
        assert hashlib.sha256(Path(row['live_path']).read_bytes()).hexdigest()==row['source']['sha256']
        assert row['installed_equal_official']
local=Path(importlib.metadata.distribution('timm').locate_file('timm/layers/trace_utils.py'))
snapshot=BASE/'installed/timm/layers/trace_utils.py'
assert not snapshot.exists();snapshot.write_bytes(local.read_bytes())
assert len(snapshot.read_text(encoding='utf-8').splitlines())==13
observations={name.strip():observation for name,scope,observation in
              re.findall(r'^\| ([^|]+) \| ([^|]+) \| (.+) \|$',NOTE.read_text(encoding='utf-8'),re.M)}
plan=[('timm/models/vision_transformer.py',1,175,False,'744157'),
      ('timm/layers/patch_embed.py',1,150,False,'6220df'),
      ('timm/layers/attention.py',1,231,True,'6220df'),
      ('timm/layers/mlp.py',1,290,True,'fe8fe9'),
      ('timm/layers/config.py',1,165,True,'fe8fe9'),
      ('timm/layers/helpers.py',1,43,True,'fe8fe9'),
      ('timm/layers/format.py',1,58,True,'fe8fe9'),
      ('LICENSE',1,201,True,'6bee9f'),
      ('本地timm/layers/trace_utils.py',1,13,True,'6bee9f')]
rows=[]
for name,start,end,full,tool in plan:
    p=snapshot if name.startswith('本地') else BASE/'upstream'/name
    lines=p.read_text(encoding='utf-8').splitlines(keepends=True)
    assert len(lines)>=end and (not full or len(lines)==end)
    segment=''.join(lines[start-1:end]).encode('utf-8')
    rows.append({'name':name,'source':ident(p),'line_start':start,'line_end':end,
                 'file_total_lines':len(lines),'status':'full_text_read' if full else 'partial_text_read',
                 'read_fragment_sha256':hashlib.sha256(segment).hexdigest(),
                 'observation':observations[name],'tool':tool,
                 'official_tag_match':not name.startswith('本地')})
full=[r for r in rows if r['status']=='full_text_read'];partial=[r for r in rows if r['status']=='partial_text_read']
assert len(full)==7 and sum(r['line_end'] for r in full)==1001
assert len(partial)==2 and sum(r['line_end'] for r in partial)==325
report={'created_at':datetime.now(timezone.utc).isoformat(),'reader':'main author','independent':False,
        'note':ident(NOTE),'commit':manifest['commit'],'tag':manifest['tag'],'files':rows,
        'full_files':7,'full_lines':1001,'partial_files':2,'partial_lines':325,
        'original_dit_training_environment':False,'new_pdf_reading':False,'new_datawhale_credit':False,
        'not_claimed':['whole timm repository','unread remainder of two partial files','all imported dependencies',
                       'pretrained weights','VAE execution','original ImageNet training or FID reproduction'],
        'execution_reports':['research/dit-components-check-v1.json','research/dit-gradient-cfg-check-v1.json']}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'full_files':7,'full_lines':1001,'partial_files':2,'partial_lines':325}))
