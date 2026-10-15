"""Cross-check captured browser DOM evidence with saved CPU traces, not a browser driver."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'docs/.vitepress/theme/data/connector-examples.json'
BASE=ROOT/'research/connector-browser-v1'
OUT=ROOT/'research/connector-browser-evidence-check-v1.json'
assert not OUT.exists()
def read(p):return json.loads(p.read_text('utf-8'))
def ident(p):
 b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
data=read(DATA);cases=read(BASE/'cases.json');checks=[]
def check(name,ok):
 assert ok,name
 checks.append(dict(name=name,passed=True))
check('32 actual case selections',len(cases)==32 and {x['id'] for x in cases}==set(data['cases']))
cell_count=0
for row in cases:
 expected=data['cases'][row['id']];r=expected['result'];mode=row['mode']
 if mode=='projection':
  for i,cells in enumerate(row['table']):
   check(row['id']+f'/output{i}',json.loads(cells[2])==r['output'][i])
  check(row['id']+'/parameter count',f"共享参数 {r['parameter_count']} 个" in row['takeaway'])
 elif mode in ['query','resampler']:
  matrix=r['mask'] if mode=='query' else r['probabilities']
  check(row['id']+'/matrix coverage',len(row['matrix'])==sum(map(len,matrix)))
  for cell in row['matrix']:
   v=matrix[cell['row']][cell['column']]
   if mode=='query':ok=cell['text']==('允许' if v else '—')
   else:ok=abs(float(cell['text'])-v)<=.0005000001
   check(row['id']+f"/matrix{cell['row']},{cell['column']}",ok);cell_count+=1
 elif mode=='gates':
  for cells,key in zip(row['table'],['theta_cross','theta_ffw','alpha_cross','alpha_ffw']):
   for s,field in zip(cells[1:],['before','gradients','after']):
    check(row['id']+'/'+key+'/'+field,abs(float(s)-r[field][key])<=.0000005001)
 elif mode=='labels':
  check(row['id']+'/target count',f"{r['target_count']}个有效目标" in row['takeaway'])
  shown=float(row['takeaway'].split('Loss ')[1]);check(row['id']+'/loss',abs(shown-r['loss'])<.00000051)
selections=[]
for file in ['query-selections.json','resampler-selections.json']:
 selections.extend(read(BASE/file))
for item in selections:
 r=data['cases'][item['id']]['result'];i,j=item['row'],item['column'];detail=item['detail']
 if item['id'].startswith('Q'):
  check(item['id']+'/selected mask',('允许读取' if r['mask'][i][j] else '禁止读取') in detail)
  weight=float(detail.split('权重 ')[1].split('来源')[0])
  check(item['id']+'/selected weight',abs(weight-r['weights'][i][j])<.00000051)
 else:
  weight=float(detail.split('权重 ')[1].split('加权')[0])
  check(item['id']+'/selected weight',abs(weight-r['probabilities'][i][j])<.00000051)
media=read(BASE/'media-positions.json')
check('all media positions',len(media)==sum(len(data['cases'][c]['result']['phi']) for c in data['modes']['media']))
for item in media:
 r=data['cases'][item['id']]['result'];i=item['selected']
 check(item['id']+f'/position{i}',abs(float(item['direct'])-r['direct_values'][i])<.00000051 and abs(float(item['history'])-r['history_values'][i])<.00000051)
labels=read(BASE/'label-positions.json')
check('all label positions',len(labels)==sum(len(data['cases'][c]['result']['labels']) for c in data['modes']['labels']))
for item in labels:
 r=data['cases'][item['id']]['result'];i=item['selected'];target=next((x for x in r['targets'] if x['target_position']==i),None)
 check(item['id']+f'/label{i}',f"label {r['labels'][i]}" in item['detail'])
 if target:
  check(item['id']+f'/target{i}',f"logit位置 {target['logit_position']} → 目标位置 {i}，ID {target['target_id']}" in item['prediction'])
 else:check(item['id']+f'/ignored{i}','不作为预测目标' in item['prediction'])
interaction={x['name']:x for x in read(BASE/'interaction-checks.json')}
check('keyboard arrow left',interaction['query-arrow-left']['observed']['focus']=='t2读取t1：允许')
check('copy actually pasted into local field',interaction['copy-paste-roundtrip']['record']['case_id']=='P02' and interaction['copy-paste-roundtrip']['record']['result']==data['cases']['P02']['result'])
check('expanded raw content',interaction['expanded-raw']['record']['result']==data['cases']['D02']['result'])
check('search indexes current article',any('/visual-language-connectors' in x['href'] for x in interaction['local-search']['results']))
check('search navigates to heading','#_4-1-query' in interaction['search-destination']['url'])
check('progress returns to top',0<=interaction['progress-top']['state']['headingTop']<400)
check('bookmark survived reload',interaction['bookmark-reload']['pressed']=='true')
check('library shows bookmark and progress','视觉特征怎样接到语言模型' in interaction['reading-library']['bookmark'] and '页面位置' in interaction['reading-library']['progress'])
check('bookmark restored',interaction['bookmark-cleanup']['pressed']=='false')
check('font changed and restored',interaction['font-size']['changed'][0]=='18' and interaction['font-size']['restored']==['17','1.85'])
responsive=read(BASE/'responsive-v2.json')
check('initial320 overflow preserved',interaction['mobile320']['geometry']['scroll']>interaction['mobile320']['geometry']['client'])
for name in ['mobile390','mobile320','desktop']:
 geometry=responsive[name]
 check(name+' root overflow',geometry['client']==geometry['scroll'])
 check(name+' widget overflow',all(x['client']==x['scroll'] for x in geometry['widgets']))
check('dark toggle',interaction['dark-mode']['checked']=='true')
check('six answers open',len(interaction['six-exercise-disclosures']['answers'])==6 and all(x['open'] for x in interaction['six-exercise-disclosures']['answers']))
check('no captured errors/warnings',not interaction['console-errors']['logs'])
record=dict(status='captured_UI_values_and_interactions_cross_checked',checks=checks,count=len(checks),
 case_selections=len(cases),matrix_cells_checked=cell_count,selected_cell_details=len(selections),
 media_positions=len(media),label_positions=len(labels),data=ident(DATA),
 evidence=[ident(p) for p in sorted(BASE.glob('*.json'))],
 scope='actual browser DOM and user-event selections, compared with fixed CPU traces; no model execution',
 limitations=['initial overlong browser batch timed out and lost in-memory records; persisted captures replaced it',
              'clipboard tool readback empty; actual Control+V into local search field verified P02 JSON instead'],
 resolved_layout_issue='original320 capture had15px root overflow from inherited body min-width320; v2 responsive evidence verifies actual reflow after narrow-width override')
with OUT.open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(report=ident(OUT),checks=len(checks),cases=len(cases),matrix_cells=cell_count,media_positions=len(media),label_positions=len(labels))))
