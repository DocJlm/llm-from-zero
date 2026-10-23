from pathlib import Path
import ast,difflib,hashlib,json,re
from html.parser import HTMLParser
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-followups-v1';O=R/'.references/minimax-m2-primary-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def normalized(text):return re.sub(r'MiniMax-M2(?:\.[157])?','MiniMax-M2-VERSION',text)
def brandless(s):return re.sub(r'<svg\b[\s\S]*?</svg>','[BRAND SVG OMITTED]',s,flags=re.I)
mapping=[]
for name in ['m21','m25','m27']:
 hf=C/name/'hf';github=C/name/'github';old=json.loads((O/'hf/config.json').read_bytes());new=json.loads((hf/'config.json').read_bytes())
 mapping.append({'model':name,'kind':'config_presence','removed_keys':[k for k in old if k not in new],'added_keys':[k for k in new if k not in old],'changed_existing':{k:{'old':old[k],'new':new[k]} for k in old.keys()&new.keys() if old[k]!=new[k]}})
 a=(hf/'README.md').read_text(encoding='utf8');b=(github/'README.md').read_text(encoding='utf8');diff='\n'.join(difflib.unified_diff(brandless(a).splitlines(),brandless(b).splitlines(),fromfile=name+'/HFREADME',tofile=name+'/GitREADME',lineterm=''))+'\n';dp=C/name/'hf-git-readme.diff';dp.write_text(diff,encoding='utf8')
 mapping.append({'model':name,'kind':'HF_Git_README','exact_bytes_equal':a==b,'diff_path':dp.relative_to(R).as_posix(),'diff_lines':len(diff.splitlines()),'state':'diff_pending_read'})
 for rel in ['chat_template.jinja','docs/tool_calling_guide.md','docs/transformers_deploy_guide.md','docs/sglang_deploy_guide.md','docs/vllm_deploy_guide.md']:
  here=hf/rel;base=C/('m21' if name=='m25' else 'm25' if name=='m27' else 'm21')/'hf'/rel
  if name=='m21':continue
  first=normalized(base.read_text(encoding='utf8'));second=normalized(here.read_text(encoding='utf8'));same=first==second
  row={'model':name,'kind':'normalized_identifier_mapping','path':here.relative_to(R).as_posix(),'baseline':base.relative_to(R).as_posix(),'normalized_equal':same,'scope':'Only MiniMax-M2.x identifier substitution;not weight equality'}
  if not same:
   delta='\n'.join(difflib.unified_diff(first.splitlines(),second.splitlines(),fromfile=str(base.relative_to(R)),tofile=str(here.relative_to(R)),lineterm=''))+'\n';dp=C/name/('normalized-delta-'+rel.replace('/','-')+'.txt');dp.write_text(delta,encoding='utf8');row.update(diff_path=dp.relative_to(R).as_posix(),diff_lines=len(delta.splitlines()))
  mapping.append(row)
 for rel in ['LICENSE','LICENSE-MODEL']:
  if (github/rel).exists() and (hf/rel).exists():mapping.append({'model':name,'kind':'license_distribution_comparison','path':(hf/rel).relative_to(R).as_posix(),'github_path':(github/rel).relative_to(R).as_posix(),'exact_bytes_equal':(github/rel).read_bytes()==(hf/rel).read_bytes()})
blocks=[]
for name in ['m21','m25','m27']:
 for p in (C/name/'hf/docs').glob('*.md'):
  if p.stem.endswith('_cn'):continue
  text=p.read_text(encoding='utf8')
  for i,m in enumerate(re.finditer(r'```python\s*\n([\s\S]*?)```',text),1):
   row={'model':name,'path':p.relative_to(R).as_posix(),'block':i,'source_start_line':text[:m.start(1)].count('\n')+1,'sha256':hashlib.sha256(m[1].encode()).hexdigest()}
   try:ast.parse(m[1]);row['AST']='pass'
   except SyntaxError as e:row.update(AST='fail',message=e.msg,source_error_line=row['source_start_line']+e.lineno-1)
   blocks.append(row)
media=json.loads((D/'media-tree-acquisition.json').read_bytes());oldmedia={}
for batch in ['minimax-m2-primary-v1','minimax-m2-code-v1']:
 for x in json.loads((R/'research'/batch/'cache-file-index.json').read_bytes()):
  if Path(x['path']).suffix.lower() in ['.png','.jpg','.jpeg','.webp']:oldmedia.setdefault(x['sha256'],[]).append(x['path'])
images=[]
for x in media:
 if x.get('mime','').startswith('image/'):
  images.append({'path':x['path'],'sha256':x['sha256'],'same_old_bytes':oldmedia.get(x['sha256'],[]),'same_batch_bytes':[y['path'] for y in media if y.get('sha256')==x['sha256'] and y['path']!=x['path']],'state':'downloaded_not_viewed'})
class Text(HTMLParser):
 def __init__(self):super().__init__();self.parts=[]
 def handle_data(self,data):self.parts.append(data)
html=(C/'python311-typing.html').read_text(encoding='utf8');start=html.index('<dt class="sig sig-object py" id="typing.Unpack">');end=html.index('</dd>',start)+5;section=html[start:end];parsed=Text();parsed.feed(section);pt=C/'python311-Unpack-section.txt';pt.write_text(''.join(parsed.parts),encoding='utf8')
(D/'source-reconciliation.json').write_text(json.dumps({'mapping':mapping,'python_code_blocks':blocks,'images':images,'typing_scope':{'source_path':'.references/minimax-m2-followups-v1/python311-typing.html','derived_path':pt.relative_to(R).as_posix(),'scope':'Only typing.Unpack section extracted;not fulltypingdocs read','state':'pending_read'}},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'mapping':mapping,'Python_AST_pass':sum(x['AST']=='pass' for x in blocks),'Python_AST_fail':sum(x['AST']=='fail' for x in blocks),'images':len(images),'duplicate_old':sum(bool(x['same_old_bytes']) for x in images),'typing_section':pt.relative_to(R).as_posix()},ensure_ascii=False))
