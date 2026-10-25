from pathlib import Path
import copy,datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
for label in ['acquire-v1','extract-v1','render-v1','wmt-acquire-v1','wmt-render-v1','arithmetic-v1','arithmetic-v2','content-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
content=read(D/'content-check.json');assert content['passed'] and content['answers']==24 and content['strict_formulas']==7 and content['local_links']==14
assert read(D/'explanation-checks.json')==read(D/'explanation-checks-v2.json')
assert read(D/'explanation-checks-v2.json')['groups']==15
old=read(R/'research/manifests/hunyuan-world-formal-v1.json')
for row in old['source_locks']+old['old_Lab_locks']+old['candidate_locks']:
    p=R/row['path'];assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],row['path']
assert len(old['source_locks'])==176 and len(old['old_Lab_locks'])==4263 and len(old['candidate_locks'])==5
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs','package.json','package-lock.json','tests','research/hunyuan-world-revisions-v1/candidates'],cwd=R).strip()
newfiles=read(D/'acquisition.json')['files']+read(D/'wmt-acquisition.json')['files'];assert len(newfiles)==26
for row in newfiles:
    p=R/row['path'];raw=p.read_bytes();assert len(raw)==row['bytes'] and sha(p)==row['sha256']
    if 'git_blob' in row:assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob']
    assert subprocess.run(['git','check-ignore','-q',row['path']],cwd=R).returncode==0
specs=[('2509.05209v2',18,list(range(1,19)),[1,4,6,7,8,9,10,11,12],'full','2509.05209v2'),
       ('2512.24092v1',13,list(range(1,14)),[1,2,3,4,6,7,9,10],'full','2512.24092v1'),
       ('2605.22064v2',15,list(range(1,16)),[1,3,4,5,6,8,9,10,11,12,13],'full','2605.22064v2'),
       ('2025.wmt-1.36',7,list(range(1,8)),[2,4,5],'full','wmt25'),
       ('2025.wmt-1.22',59,[1,2,3]+list(range(8,21)),[12,14,18,19,20],'partial','wmt25')]
papers=[]
for version,total,txt,img,status,note in specs:
    base=R/'.references/hunyuan-mt-primary-v1';assert len(list((base/'extracted'/version).glob('page-*.txt')))==total
    for n in txt:assert (base/'extracted'/version/f'page-{n:03d}.txt').stat().st_size>0
    images=[lock(base/'rendered'/version/f'page-{n:02d}.png') for n in img]
    papers.append({'version':version,'pdf_pages':total,'text_pages_read':txt,'image_pages_read':img,'status':status,'note':f'research/hunyuan-mt-primary-v1/notes/{note}.md','images':images})
assert sum(len(p['text_pages_read']) for p in papers)==69 and sum(len(p['image_pages_read']) for p in papers)==36
scopes=[]
for row in newfiles:
    name=row['path'];state='identity_only';extent='metadata identity/version only, not body reading'
    if name.endswith('.pdf'):
        p=next(p for p in papers if Path(name).stem==p['version']);state=p['status'];extent={'text_pages':p['text_pages_read'],'image_pages':p['image_pages_read'],'note':p['note']}
    elif '/repos/' in name:
        if name.endswith('README_CN.md'):state='not_read';extent='cached bilingual counterpart only'
        elif '/Hy-MT2/' in name:state='full_text';extent='all text; embedded external images not separately fetched; notes/repos.md'
        elif name.endswith('README.md'):state='partial';extent='lines1-105; notes/repos.md'
        else:state='partial';extent='lines1-30; notes/repos.md'
    scopes.append({'path':name,'reading_state':state,'extent':extent})
preservation={'passed':True,'old_sources':176,'old_lab_files':4263,'old_candidates':5,'docs_labs_dependencies_tests_unchanged':True}
save(D/'preservation-check.json',preservation)
manifest={'version':'hunyuan-mt-primary-v1','parent_commit':parent,'files':newfiles,'source_locks':old['source_locks']+newfiles,'new_cached_files':26,'new_repository_metadata_files':6,
 'papers':papers,'reading_scopes':scopes,'full_papers':4,'partial_papers':1,'text_pages_read':69,'image_pages_read':36,'upstream_code_read':0,'Datawhale_full_read_credit':0,
 'candidates':[lock(p) for p in sorted((D/'candidates').glob('*.md'))],'notes':[lock(p) for p in sorted((D/'notes').glob('*.md'))],'experiment_design':lock(D/'experiment-design.md'),
 'content_check':lock(D/'content-check.json'),'arithmetic_check':lock(D/'explanation-checks-v2.json'),'preservation':preservation,'formal_content':361,'navigation':7,'new_formal_pages':0,
 'neural_forward':0,'autograd':0,'optimizer_updates':0,'model_weights_downloaded':0,'dependency_installs':0,'GPU_runs':0,'model_API_calls':0,'agents_spawned':0,'whole_book_complete':False,'public_release':False}
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    assert (D/'before'/rel).read_bytes()==(R/rel).read_bytes()==subprocess.check_output(['git','show',parent+':'+rel],cwd=R)
raw=(R/rels[3]).read_bytes().decode('utf8');obj=json.loads(raw);family=next(f for f in obj['families'] if f['family']=='混元 Hunyuan');entry=copy.deepcopy(next(e for e in family['entries'] if e['name']=='翻译与专用模型'))
repo_by={r['identity']['full_name'].split('/')[-1]:r['identity']['commit'] for r in read(D/'acquisition.json')['repositories']}
for s in entry['sources']:
    s['pinned_commit']=repo_by[s['name']]
    s['reading']='README_full_text_LICENSE_full_IFMTBench_README_full_code_pending' if s['name']=='Hy-MT2' else 'README_lines1-105_license_lines1-30_partial'
entry.update(state='primary_reports_read_candidates_and_experiment_design_code_pending',reading='reading/hunyuan-mt-primary-v1.md',manifest='manifests/hunyuan-mt-primary-v1.json',acceptance='hunyuan-mt-primary-acceptance-v1.json',
 next='按hunyuan-mt-primary-v1/adoption-next.md核实际采用评测/训练源码与HF配置，再原创实验与四候选正式整合；全部既定范围继续。')
entry['primary_intake']={'full_reports':4,'partial_official_findings':True,'text_pages':69,'image_pages':36,'candidates':4,'answers':24,'formulas':7,'arithmetic_groups':15,'experiment_design':True,'new_lab':False,'model_executed':False,'formal_integration':False,'unknowns':['WMT13_vs12_directions','quantization_table_metric_identity','public_FCPT_training_completeness','competition_checkpoint_mapping']}
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "翻译与专用模型"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for a,b in [(family['state'],'language_multimodal_formal_done_translation_primary_read_code_and_lab_pending'),(family['next'],entry['next'])]:
    token=json.dumps(a,ensure_ascii=False);front,back=frag.rsplit(token,1);frag=front+json.dumps(b,ensure_ascii=False)+back
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-mt-primary-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
assert {k:v for k,v in obj.items() if k!='families'}=={k:v for k,v in updated.items() if k!='families'}
for a,b in zip(obj['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='翻译与专用模型':assert ae==be
        for k in a.keys()-{'state','next','entries','reading_records'}:assert a[k]==b[k]
summary='''
> **最新续作定位（混元翻译三代原文与首批候选）**：2026-10-25，Goal active，父5c26de35。Hunyuan-MT/1.5/2与WMT提交论文4篇全文，WMT官方总结16/59页部分；共69文字/36原图。三仓库固定，26缓存文件含6元数据。详reading/hunyuan-mt-primary-v1.md与对应acceptance。

> **写作与核查**：4候选32节24答案/7公式14本地链接通过；15组原创纯算术，含32稀疏块全回读。预约通知实验协议明确语义/约束双评分、划分/教师学生/候选成本/恢复与包外、CPU至多GPU设计；尚无新Lab/模型运行。自动榜30/31、人评/受限组、双KL与量化表口径分别保留。

> **直接下一与边界**：按hunyuan-mt-primary-v1/adoption-next.md先核IFMTBench实际代码/数据及训练入口/HF配置，再原创实验与正式整合。正式361+7、Lab4263文件、旧5候选/176源锁/依赖保持。1.5/2的WMT13/12方向与主表/量化表差异未知不补。0新权重/安装/神经/API/GPU/代理/费用/Datawhale/听核，无浏览器或预览；私有备份，全部家族/17方向/逐篇与公开验收继续，未公开/complete。

'''
save(R/'research/manifests/hunyuan-mt-primary-v1.json',manifest)
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode('utf8')+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：混元翻译原文与候选\n\n'+summary.replace('> **','**').rstrip()+'\n').encode('utf8'))
(R/rels[3]).write_bytes(newraw.encode('utf8'))
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in rels],'scope':'translation entry and Hunyuan routing only; other family entries preserved','passed':True})
save(R/'research/hunyuan-mt-primary-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active',
 'passed_primary_research_batch':True,'formal_acceptance':False,'formal_content':361,'navigation':7,'full_papers':4,'partial_papers':1,'text_pages':69,'image_pages':36,'new_cached_files':26,
 'candidates':4,'sections':32,'answers':24,'strict_formulas':7,'local_links':14,'arithmetic_groups':15,'experiment_design':True,'new_lab':False,'model_executed':False,'GPU_runs':0,'dependencies_installed':0,
 'preservation':preservation,'new_Datawhale_credit':0,'whole_book_complete':False,'public_release':False,'family_complete':False,'browser_or_preview_started':False,'old_authorization_extended':False,
 'evidence':[lock(R/'research/manifests/hunyuan-mt-primary-v1.json'),lock(R/'research/reading/hunyuan-mt-primary-v1.md'),lock(D/'adoption-next.md')]+[lock(p) for p in sorted(D.glob('*.json'))]})
print(json.dumps({'passed':True,'full_papers':4,'partial_papers':1,'text_pages':69,'image_pages':36,'new_cached_files':26,'all_source_locks':202,'candidates':4,'formal_content':361,'maintenance_files':4,'goal':'active'}))
