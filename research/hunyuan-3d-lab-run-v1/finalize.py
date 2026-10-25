from pathlib import Path
import json,hashlib,datetime,subprocess,re,zipfile,sys
D=Path(__file__).resolve().parent;R=D.parents[1];L=R/'labs/154-star-surface'
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
parent=read(D/'start.json')['parent_commit'];assert git('rev-parse','HEAD').decode().strip()==parent
assert not git('diff','--name-only',parent,'--','docs','labs/154-star-surface/star3d','labs/154-star-surface/star3d_assets','package.json','package-lock.json')
labels=['shared-v1','view-v1','no-consistency-v1','single-view-v1','resume-shared-v1','resume-view-v1','shared-v2','resume-shared-v2','protocol-v2','protocol-v3','run-files-v1']
for name in labels:assert read(D/(name+'.status.json'))['exit_code']==0,name
assert read(D/'protocol-v1.status.json')['exit_code']==1
assert read(D/'ddp-v1.status.json')['exit_code']==1 and 'unsupported gloo device' in (D/'ddp-v1.log').read_text('utf8')
assert not (L/'results/run-v2-ddp-v1/result.json').exists()
for name in ['recovery-shared-v1','recovery-view-v1','recovery-shared-v2']:
    x=read(D/(name+'.json'));assert x['passed'] and x['tensor_leaves']==111
checks=read(L/'results/run-files-v1/checks.json');protocol=read(L/'results/run-protocol-v3/checks.json')
assert checks['passed'] and len(checks['checks'])==32 and protocol['passed'] and len(protocol['checks'])==20
runs=read(D/'actual-runs.json');assert len(runs)==8
totals={k:sum(x['counts'][k] for x in runs) for k in runs[0]['counts']}
assert totals=={'training_forward_calls':78,'autograd_calls':78,'optimizer_calls':39,'validation_encoder_calls':104,'validation_query_calls':320}
for row in runs:
    assert row['selected']['step']==3 and row['selected']['success_rate']==0
    for val in row['validation']:assert val['success']==0 and val['total']==4
assert checks['counts']=={'encoder_calls':16,'query_calls':212}
seed=read(L/'results/run-files-v1/actual-seed-summary.json');assert not seed['complete'] and seed['missing_seeds']==[29,43] and seed['mean_rate'] is None
assert len(read(L/'planned-runs.json')['runs'])==24 and all(x['status']=='not_run' for x in read(L/'planned-runs.json')['runs'])
oldcore=read(R/'research/manifests/hunyuan-3d-lab-core-v1.json')
oldassets=read(R/'research/manifests/hunyuan-3d-lab-assets-v1.json')
old={x['path']:x for x in oldcore['files']+oldassets['new_or_changed_lab_files']}
for rel,x in old.items():
    if rel!='labs/154-star-surface/README.md':assert sha(R/rel)==x['sha256'],rel
files=[p for p in L.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
changed=[p for p in files if p.relative_to(R).as_posix() not in old or sha(p)!=old[p.relative_to(R).as_posix()]['sha256']]
source=list(L.glob('*.py'))+list(L.glob('*.md'))+list((L/'configs').glob('*.json'))+[L/'planned-runs.json']
source += [p for folder in ['star3d','star3d_assets','star3d_run'] for p in (L/folder).glob('*.py')]
with zipfile.ZipFile(D/'runtime-current.zip','x',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(source):z.write(p,p.relative_to(L).as_posix())
save(D/'runtime-current-manifest.json',{p.relative_to(L).as_posix():sha(p) for p in sorted(source)})
with zipfile.ZipFile(D/'runtime-initial.zip') as z:
    for rel,h in read(D/'runtime-initial-manifest.json').items():assert hashlib.sha256(z.read(rel)).hexdigest()==h
sys.path.insert(0,str(L));from star3d_run.common import signature,load_torch
state=load_torch(L/'results/run-v2-shared-v2/checkpoint-000006.pt');assert state['training_signature']==signature('training')
first=load_torch(L/'results/run-v2-shared-v1/checkpoint-000006.pt');assert state['training_signature']!=first['training_signature']
assert read(L/'results/run-v2-shared-v1/result.json')['parameter_sha256']==read(L/'results/run-v2-shared-v2/result.json')['parameter_sha256']
save(D/'execution-accounting.json',{'training':totals,'standalone_inference':checks['counts'],'total_encoder_calls':120,'total_query_calls':532,
    'pure_tensor_autograd_calls_all_protocol_attempts':9,'full_training_runs':0,'DDP_training_updates':0,'GPU_calls':0,'new_agents':0,
    'source_signatures':{'initial_training':first['training_signature'],'current_training':state['training_signature'],'prediction':signature('prediction')},
    'shared_before_after_fix_parameters_equal':True,'same_software_device_recovery_only':True})
save(D/'primary-sources.json',{'access':'selected web-tool text; urllib HTML download failed403; no local HTML snapshot',
    'sources':[{'url':'https://docs.pytorch.org/docs/2.9/distributed.html','read':'backend table, Windows, backend choice, initialization/environment sections; partial'},
               {'url':'https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html','read':'class, data sharding, per-process devices, gradient average and map_location notes; partial'}],
    'new_full_paper_credit':0,'new_Datawhale_credit':0})
import torch,numpy,PIL
save(D/'runtime-environment.json',{'python':sys.version,'executable':sys.executable,'torch':str(torch.__version__),'torch_path':torch.__file__,
    'numpy':numpy.__version__,'Pillow':PIL.__version__,'gloo_available_flag':torch.distributed.is_gloo_available(),
    'actual_Gloo_init':'failed before training; see ddp-v1.log','CUDA_executed':False})
save(R/'research/manifests/hunyuan-3d-lab-run-v1.json',{'parent_commit':parent,'new_or_changed_lab_files':[lock(p) for p in sorted(changed)],
    'sources':[lock(p) for p in sorted(source)],'snapshots':[lock(D/x) for x in ['runtime-initial.zip','runtime-current.zip','runtime-initial-manifest.json','runtime-current-manifest.json']],
    'preserved_lab_files':len(old)-1,'source_reading':lock(R/'research/reading/hunyuan-3d-lab-run-v1.md'),'next':lock(D/'adoption-next.md')})
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    before=(D/'before'/rel).read_bytes();assert before==(R/rel).read_bytes()==git('show',parent+':'+rel)
summary='''
> **最新续作定位（Lab154运行、C与队列完成）**：2026-10-25，Goal active，父a6ee43c0。新增run_cli/star3d_run：完整CPU/GPU预算入口、全局有效点梯度累积、验证集选点/状态恢复、C逐视图与共同像素评分、对象队列/失败分母/Wilson/三seed汇总。见hunyuan-3d-lab-run-v1/adoption-next.md及Lab RUN_GUIDE/AMENDMENTS_03。

> **实际检查**：四配置6步和共享修订重跑、三组3→6恢复；各111张量叶与全状态/后续日志一致。当前20协议、32推理/队列检查通过。共39次重复诊断更新、78训练前向/反传，另120encoder/532query及9纯张量autograd；0完整训练。双CPU进程Gloo初始化失败，0更新；GPU未运行。初版及当前源码快照并存，旧检查点恢复须匹配签名。

> **结果与直接下一**：共享/A/B验证均无零面，C验证和测试共同像素率0/4、三维联合率null；缺seed29/43，均值为空。下一正式集成五篇混元3D候选及Lab154读者页/交互，验资源包/导航/公式/搜索/移动阅读。正式349+7仍不变。World正文仍未读，其余家族/17方向/Datawhale逐篇与公开验收继续；本批0新全文信用/依赖/权重/API/GPU/费用/代理/浏览器。私有备份，未公开/complete。

'''
raw=(R/rels[3]).read_bytes().decode('utf8');obj=json.loads(raw);family=next(x for x in obj['families'] if x['family']=='混元 Hunyuan')
old_state,old_next=family['state'],family['next'];entry=next(x for x in family['entries'] if x['name']=='三维与世界表示')
entry.update(state='Lab154_runtime_C_queue_verified_formal_pending',next='按hunyuan-3d-lab-run-v1/adoption-next.md正式集成五篇与Lab154读者页/交互并验收，再世界表示。',
    reading='reading/hunyuan-3d-lab-run-v1.md',manifest='manifests/hunyuan-3d-lab-run-v1.json',acceptance='hunyuan-3d-lab-run-acceptance-v1.json',
    experiment_implemented=False,experiment_implementation_state='runtime_C_queue_done_formal_pending',full_budget_entrypoints_implemented=True,
    current_run_protocol_checks=20,current_run_files_checks=32,checkpoint_recovery_pairs=3,checkpoint_tensor_leaves_per_pair=111,
    new_neural_calls=78,new_encoder_only_calls=120,new_query_only_calls=532,new_autograd_calls=78,new_pure_tensor_autograd_calls=9,new_optimizer_updates=39,
    full_training_runs=0,DDP_initialization='failed_before_training',GPU_executed=False,trained_model_asset_quality_passed=False)
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for before,after in [(old_state,'language_OCR_image_video_audio_formal_done_3D_runtime_verified_formal_pending'),(old_next,entry['next'])]:
    token=json.dumps(before,ensure_ascii=False);assert token in frag;a,b=frag.rsplit(token,1);frag=a+json.dumps(after,ensure_ascii=False)+b
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-3d-lab-run-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
for a,b in zip(obj['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for x,y in zip(a['entries'],b['entries']):
            if x['name']!='三维与世界表示':assert x==y
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode()+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：Lab154运行层与C对照\n\n'+summary.replace('> **','**').rstrip()+'\n').encode())
(R/rels[3]).write_bytes(newraw.encode())
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'old_lab_files_preserved_except_README':len(old)-1,
    'frozen_modules_docs_dependencies_unchanged':True,'other_family_entries_unchanged':True,'old_markdown_bytes_retained':True})
save(D/'maintenance-update.json',{'files':[lock(R/x) for x in rels],'inbox_scope':'3D entry and Hunyuan state/next/reading_records'})
evidence=[lock(p) for p in sorted(D.glob('*.json'))]+[lock(R/'research/manifests/hunyuan-3d-lab-run-v1.json'),lock(R/'research/reading/hunyuan-3d-lab-run-v1.md'),lock(D/'adoption-next.md')]
save(R/'research/hunyuan-3d-lab-run-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit':parent,'goal':'active','passed_runtime_CPU_and_file_queue_checks':True,'protocol_checks':20,'file_queue_checks':32,'recovery_pairs':3,
    'new_training_forwards':78,'new_training_autograd':78,'new_optimizer_updates':39,'new_encoder_calls':120,'new_query_calls':532,'pure_tensor_autograd':9,
    'full_training_runs':0,'DDP_passed':False,'DDP_failure':'unsupported gloo device at initialization','GPU_executed':False,
    'trained_quality_passed':False,'actual_seed17_C_test_success':[0,4],'actual_missing_seeds':[29,43],
    'formal_content':349,'navigation':7,'new_formal_pages':0,'lab_complete':False,'family_complete':False,'whole_book_complete':False,'public_release':False,'evidence':evidence})
print(json.dumps({'passed':True,'protocol':20,'files':32,'recovery_pairs':3,'preserved_old_files':len(old)-1,'new_or_changed_lab_files':len(changed),'goal':'active'}))
