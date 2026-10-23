from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,x):(D/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
batches=['minimax01-formal-v1','minimax-m1-formal-v1','minimax-m2-formal-v1','minimax-followups-formal-v1','minimax-m3-formal-v1','minimax-h3-formal-v1','minimax-music3-formal-v1','minimax-speech-formal-v1','maxproof-formal-v1']
latest={};history={}
for batch in batches:
 for row in json.loads((R/'research'/batch/'final-source-lock.json').read_bytes()):
  history.setdefault(row['path'],[]).append({'batch':batch,'sha256':row['sha256']});latest[row['path']]={**row,'latest_batch':batch}
for path,row in latest.items():assert sha(R/path)==row['sha256'],path
catalog=json.loads((R/'docs/.vitepress/theme/data/catalog.json').read_bytes());ids={x['id'] for x in catalog}
selection=[r for r in catalog if ('minimax' in r['id'] or r['id']=='paper-maxproof' or r['id'] in ['lab-lightning-state','lab-cispo-weights','lab-prefix-requests','lab-workflow-selection','lab-sparse-blocks','lab-av-layout','lab-music-hierarchy','lab-reference-voice','lab-proof-population'])]
rows=[]
for c in selection:
 p=R/'docs/zh-cn'/(c['slug']+'.md');s=p.read_text(encoding='utf8');h=re.findall(r'^## (.+)$',s,re.M)
 assert len(h)==8 and s.count('<summary>')==6 and p.relative_to(R).as_posix() in latest
 assert all(x in ids for x in c.get('related',[]))
 rows.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'id':c['id'],'kind':c['kind'],'headings':h,'answers':6,'related':c.get('related',[]),'sources':c.get('sources',[]),'acceptance_batch':latest[p.relative_to(R).as_posix()]['latest_batch'],'current_full_prose_reread':False})
counts={kind:sum(r['kind']==kind for r in rows) for kind in ['model','paper','lab']};assert counts=={'model':8,'paper':5,'lab':9}
save('minimax-scope-check.json',{'passed':True,'scope':'Existing22formal page coverage, metadata links,latest source locks andprior bounded acceptance records; notnew fullbook/manual prose audit','counts':counts,'source_files_verified':len(latest),'source_files':list(latest.values()),'pages':rows,'changed_lock_history':{p:v for p,v in history.items() if len({x['sha256'] for x in v})>1},'family_release_complete':False,'remaining':['release-time current-source recheck','wholebook content/source/license/performance audit','upstream speech/music media listening remains unclaimed; no adopted listening-dependent quality claim','complete training andGPU designs exist; execution optional; online/P-R GPU extension remains design-only'],'new_reading_credit':0})
names=['language-batch11o.jsonl','language-batch28b.jsonl','systems-batch37-self01.jsonl','systems-batch37-self02.jsonl','systems-batch37-self03.jsonl','systems-batch38-self02.jsonl','minimax-m1-pages-v1.jsonl'];old=[]
for name in names:
 p=R/'research/reading'/name
 for n,line in enumerate(p.read_bytes().splitlines(),1):
  s=line.decode()
  if not any(k in s.lower() for k in ['hunyuan','混元']):continue
  row=json.loads(s);path=row.get('path','')
  category='direct_Hunyuan_tutorial_or_figure' if '/Hunyuan' in path or '/Hy3/' in path else 'cross_family_context_or_reference_only'
  old.append({'record_file':p.relative_to(R).as_posix(),'line':n,'row_sha256':hashlib.sha256(line).hexdigest(),'classification':category,'existing':row,'new_full_read_credit':False})
save('existing-reading-reconciliation.json',{'scope':'Seven actual-reading JSONL files found by targeted keyword search; inventories andsummary duplicates excluded','records':old,'matched_records':len(old),'new_Datawhale_credit':0,'observations':['A13B tutorial16/Top1 conflicts withits64/Top8 passage; mustcheck version-specific primary.','Hy3 tutorial modelnames/paths/ports mismatched; actual officialsource notproved by tutorial.','Hunyuan3D tutorials text alreadyread butlinkedmedia/source notallread.','Two scaling chapterlanguages haveprior readnotes; notnew Large-report reading.']})
org=json.loads((R/'.references/hunyuan-intake-v1/organization.json').read_bytes());save('official-repository-inventory.json',{'date':'2026-10-23','count':len(org),'pagination':'per_page100 returned90; no secondpage needed','scope':'Officialorganization metadata inventory only; notreading orrequirement tocoverall90repos','repositories':[{k:x.get(k) for k in ['name','full_name','html_url','description','default_branch','archived','pushed_at']} for x in org]})
print({'passed':True,'MiniMax_pages':len(rows),'latest_source_files':len(latest),'old_reading_rows':len(old),'official_metadata_repos':len(org)})
