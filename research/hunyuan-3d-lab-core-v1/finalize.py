from pathlib import Path
import datetime,hashlib,json,subprocess,re,sys
D=Path(__file__).resolve().parent;R=D.parents[1];L=R/'labs/154-star-surface'
sys.path.insert(0,str(L))
from star3d.io import source_signature
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,obj):
    with p.open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs'],cwd=R)
labels=['core-v1','core-v2','generation-v1','weights-v1','pipeline-v1','data-check-v1']
labels += [prefix+v+'-v1' for prefix in ['train-','resume-'] for v in ['shared','no-consistency','single-view','independent-views']]
for name in labels:assert read(D/(name+'.status.json'))['exit_code']==0,name
core1=read(L/'results/core-v1/checks.json');core2=read(L/'results/core-v2/checks.json');pipe=read(L/'results/pipeline-v1/checks.json');data=read(L/'results/data-check-v1/checks.json')
assert len(core1['checks'])==22 and len(core2['checks'])==23 and core1['passed'] and core2['passed']
assert pipe['passed_engineering_checks'] and data['passed'] and len(pipe['training_recovery'])==4
assert all(x['bitwise_tensor_state_equal'] and x['tensor_leaves']==89 and x['steps_6_through_12_queries_losses_learning_rates_equal'] for x in pipe['training_recovery'])
counts={'neural_top_level_forwards':16,'encoder_only_calls':5,'query_only_calls':16,'autograd_calls':8,'optimizer_updates':0,'full_training_runs':0}
training=[]
for folder in sorted((L/'results').glob('*-v1')):
    if folder.name.startswith(('train-','resume-')):
        result=read(folder/'result.json');assert result['source_signature']==source_signature()
        for k in ['neural_top_level_forwards','autograd_calls','optimizer_updates']:counts[k]+=result[k]
        training.append({'path':folder.relative_to(R).as_posix(),**result})
assert counts['neural_top_level_forwards']==168 and counts['autograd_calls']==84 and counts['optimizer_updates']==76
manifest=read(R/'research/manifests/hunyuan-3d-lab-core-v1.json')
for x in manifest['files']+[manifest['source_snapshot'],manifest['reused_primary_source']]:assert lock(R/x['path'])['sha256']==x['sha256'],x['path']
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old
summary='''
> **最新续作定位（Lab154原创三维实验核心）**：2026-10-25，Goal active，父0e7543ae。labs/154-star-surface已建立解析数据、两网络四配置、CPU诊断/恢复及包外场推理。见hunyuan-3d-lab-core-v1/adoption-next.md、Lab的README/AMENDMENTS_01；五候选仍在hunyuan-3d25-adoption-v1/candidates。

> **实际证据**：20对象/40输入包/140真值视图检查通过；当前core23检查（历史22另保留）。四配置各12步并从5步新进程续7步，四组89张量叶及后续采样/loss/lr逐位一致，checkpoint容器hash不同。实际168顶层前向、另5encoder/16query、84反传、76更新，0完整训练。推理改名/包外/分块恢复一致，坏块拒绝；仅Python socket阻止/输入hash检查，不称OS沙箱。

> **未完成与下一**：16³诊断场全为内部、没有零面，未生成合格资产。先实现marching tetrahedra、UV/glTF和真正文件回读分项评分/正负对照，再完整训练入口/验证选点与多GPU配置执行约定、包外资产重建、五篇/实验页交互正式集成。正式349+7不变。glTF本批只新增3.8文字阅读，buffer未读；0论文全文/新Datawhale信用。无代理/安装/权重下载/API/GPU/费用/浏览器，旧审阅试听不扩。全部家族/17方向/逐篇与公开验收继续，保持私有备份，未公开/complete。

'''
raw=(R/rels[3]).read_bytes().decode('utf8');obj=json.loads(raw);family=next(x for x in obj['families'] if x['family']=='混元 Hunyuan')
old_state,old_next=family['state'],family['next'];entry=next(x for x in family['entries'] if x['name']=='三维与世界表示')
entry.update(state='five_3D_candidates_protocol_and_Lab154_core_done_assets_scoring_formal_pending',
 next='按hunyuan-3d-lab-core-v1/adoption-next.md完成Lab154网格/glTF/文件评分/包外资产重建与五篇正式集成，再世界表示。',
 reading='reading/hunyuan-3d-lab-core-v1.md',manifest='manifests/hunyuan-3d-lab-core-v1.json',acceptance='hunyuan-3d-lab-core-acceptance-v1.json',
 experiment_core_implemented=True,experiment_implemented=False,experiment_implementation_state='data_models_cpu_recovery_field_inference_only',
 experiment_lab='labs/154-star-surface',experiment_design_execution_validated=False,
 new_neural_calls=168,new_encoder_only_calls=5,new_query_only_calls=16,new_autograd_calls=84,new_optimizer_updates=76,
 full_training_runs=0,diagnostic_field_has_zero_crossing=False,asset_export_verified=False,
 current_core_checks=23,historical_core_checks=22,training_recovery_variants=4)
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_formal_done_3D_Lab154_core_done_assets_formal_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    before,after=frag.rsplit(token,1);frag=before+json.dumps(new,ensure_ascii=False)+after
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-3d-lab-core-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
for a,b in zip(json.loads(raw)['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='三维与世界表示':assert ae==be
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode()+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：Lab154原创三维实验核心\n\n'+summary.replace('> **','**').rstrip()+'\n').encode())
(R/rels[3]).write_bytes(newraw.encode())
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'docs_old_labs_and_candidates_unchanged':True,
 'before_files_match_parent':[lock(D/'before'/x) for x in rels],'other_families_and_Hunyuan_entries_unchanged':True})
save(D/'execution-summary.json',{'counts':counts,'training':training,'core_current':23,'core_historical':22,
 'only_arithmetic_and_synthetic_fixture_checks_are_not_training':True,'all_exec_handles_terminal':True,
 'wrapper_label_rejections_before_training':3,'pretrained_model_calls':0,'API_GPU_cloud_cost':0,
 'asset_quality_passed':False,'field_failure_observation':pipe['diagnostic_field_statistics']})
save(D/'maintenance-update.json',{'files':[lock(R/x) for x in rels],'old_markdown_bytes_retained':True,'inbox_scope':'3D entry and family state/next/reading_records'})
evidence=[lock(p) for p in sorted(D.glob('*.json'))]+[lock(R/'research/manifests/hunyuan-3d-lab-core-v1.json'),lock(R/'research/reading/hunyuan-3d-lab-core-v1.md'),lock(D/'source-snapshot.zip'),lock(D/'generation-source-snapshot.zip'),lock(D/'adoption-next.md')]
save(R/'research/hunyuan-3d-lab-core-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':parent,'goal':'active','passed_Lab154_core_engineering':True,'current_core_checks':23,'historical_checks':22,'execution_counts':counts,
 'data_objects':20,'input_packages':40,'truth_views_checked':140,'training_recovery_variants':4,'per_variant_tensor_leaves':89,
 'checkpoint_tensor_values_bitwise_equal':True,'checkpoint_container_bytes_identical':False,
 'field_input_rename_resume_outside_workspace_equal':True,'field_corruption_rejected':True,'OS_sandbox_claim':False,
 'new_lab':154,'lab_complete':False,'full_experiment_acceptance':False,'asset_export_or_reloaded_asset_quality':False,
 'formal_content':349,'navigation':7,'new_formal_pages':0,'new_full_paper_credit':0,'new_Datawhale_credit':0,
 'family_complete':False,'whole_book_complete':False,'public_release':False,'evidence':evidence})
print(json.dumps({'passed':True,'new_lab':154,'core_checks':23,'updates':76,'asset_quality':False,'goal':'active'}))
