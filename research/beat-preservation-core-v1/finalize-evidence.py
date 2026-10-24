"""Close the bounded core batch only after terminal portable verification."""
from pathlib import Path
import ast,json,hashlib,subprocess,copy
root=Path(__file__).resolve().parents[2];d=Path(__file__).parent;lab=root/'labs/153-beat-preservation'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,obj):
    assert not p.exists(),p
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def sha(b):return hashlib.sha256(b).hexdigest()
def spec(p):
    b=p.read_bytes();return {'path':p.relative_to(root).as_posix(),'bytes':len(b),'sha256':sha(b)}
parent=read(d/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()==parent
assert read(d/'verify-portable-v1.status.json')['exit_code']==0
portable=read(d/'portable-result.json');assert portable['passed']
pack=read(d/'package-manifest.json');assert pack['file_count']==7208
assert sha((d/'beat-preservation-core-v1.zip').read_bytes())==pack['zip_sha256']
assert {p.relative_to(lab).as_posix() for p in lab.rglob('*') if p.is_file()}=={m['path'] for m in pack['members']}
for m in pack['members']:
    b=(lab/m['path']).read_bytes();assert len(b)==m['bytes'] and sha(b)==m['sha256'],m['path']
plan=read(lab/'plan.json');origin=root/plan['origin'];assert sha(origin.read_bytes())==plan['origin_sha256']
old_plan=read(origin)
assert plan['version']=='beat-preservation-plan-v1' and old_plan['version']=='beat-preservation-design-v1'
inherited=['template_sampling_seed','split_seed','templates','split_templates','smoke_world_ids']
for k in inherited:assert plan[k]==old_plan[k],k
worlds=[json.loads(line) for line in (lab/'data-v1/worlds.jsonl').read_text(encoding='utf8').splitlines()]
assert len(worlds)==len(old_plan['worlds'])==768
for actual,planned in zip(worlds,old_plan['worlds']):
    for k,v in planned.items():assert actual[k]==v,(actual['world_id'],k)
data=read(lab/'results/data-check-v2/results.json');assert data['passed'] and data['verified_files']==6953
model=read(lab/'results/model-check-v1/results.json');assert model['passed'] and len(model['checks'])==26
protocol=read(lab/'results/protocol-check-v1/results.json');assert protocol['passed'] and protocol['check_count']==51
reference=read(lab/'results/reference-v1/results.json');assert reference['passed'] and reference['case_count']==29 and reference['oracle_passes']==8
alignment=read(lab/'results/alignment-v1/results.json');assert alignment['passed'] and alignment['events']==96
statuses={p.name:read(p) for p in sorted(d.glob('*.status.json'))}
expected_nonzero={'check-data-v1.status.json':1,'portable-overwrite-refusal-v1.status.json':1,'finalize-evidence-v2.status.json':1}
for name,s in statuses.items():assert s['exit_code']==expected_nonzero.get(name,0),(name,s)
assert set(expected_nonzero).issubset(statuses)
formal=list((root/'docs/zh-cn').rglob('*.md'));navigation=[p for p in formal if p.name=='index.md' or p==root/'docs/zh-cn/reading.md']
assert len(formal)==352 and len(navigation)==7

notice='''> **最新续作定位（Lab153设计v2与核心完成）**：2026-10-25，Goal active，父2b926662。768世界/6144请求独立核验；79524参数两组模型、26模型/51协议/29评分夹具通过，96事件时间对齐表完成。详reading/beat-preservation-core-v1.md与beat-preservation-core-acceptance-v1.json。
>
> **包外与范围**：7208成员核心包逐项核验，6953数据文件包外重建同字节；本地11forward入口/5完成/1autograd，包外另1次batch8前向，0更新。8规则正确与21负例不代表神经质量；1展开图192帧静态目检，无新听核。首次列表/元组比较错误保留，原数据未改。
>
> **直接下一**：按beat-preservation-core-v1/adoption-next.md接连续6与2+4训练状态、32步Euler采样恢复、64有限请求文件评分与实际读取审计，再声音专题/两带读/Lab正式页交互。完整2000步三seed与GPU仍设计，正式345+7不变；G/E物理根分开、G说明已补幅度。
>
> **保持**：旧正式页/Lab/候选Git内容不改；无新上游通读/Datawhale信用、权重/安装/API/GPU/代理/费用。旧试听审阅不扩，无新browser/preview，旧Chrome空白页关闭未知。全部家族/17方向/逐篇阅读/整书公开验收继续，私有备份，未complete。
>

'''
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
records=[];pending=[]
for name in maintenance:
    p=root/name;before=(d/'before'/name).read_bytes();assert p.read_bytes()==before,name
    historical=subprocess.check_output(['git','show',parent+':'+name],cwd=root);assert historical==before,name
    if name.endswith('model-source-inbox.json'):
        text=before.decode('utf8');old=read(p)
        replacements={
          'language_OCR_image_video_formal_done_audio_adopted_code_design_done_implementation_formal_and_remaining_pending':'language_OCR_image_video_formal_done_audio_core_implemented_training_sampling_formal_remaining_pending',
          '实施原创音画时间/选择性修改Lab153完整CPU流程，再声音正式页/交互；其余多模态/专用、全部家族、Datawhale、17方向与整书公开验收继续。':'Lab153核心与包外重建已完成；接训练/采样恢复、64有限请求与实际读取审计，再声音正式页/交互。其余多模态/专用、全部家族、Datawhale、17方向与整书公开验收继续。',
          'video_formal_done_audio_adopted_code_candidates_v2_and_complete_experiment_design_done_implementation_formal_pending':'video_formal_done_audio_core_v1_design_v2_done_training_sampling_formal_pending',
          '按hunyuan-audio-code-v1/adoption-next.md实施原创Lab153，再三正文与实验正式页/交互，继续全书既定范围。':'按beat-preservation-core-v1/adoption-next.md接Lab153训练/采样恢复与文件评分，再三正文与实验正式页/交互，继续全书既定范围。',
          '"audio_reading": "reading/hunyuan-audio-code-v1.md"':'"audio_reading": "reading/beat-preservation-core-v1.md",\r\n          "audio_code_reading": "reading/hunyuan-audio-code-v1.md"',
          '"audio_acceptance": "hunyuan-audio-code-acceptance-v1.json"':'"audio_acceptance": "beat-preservation-core-acceptance-v1.json",\r\n          "audio_code_acceptance": "hunyuan-audio-code-acceptance-v1.json"',
          '"audio_adoption_next": "hunyuan-audio-code-v1/adoption-next.md"':'"audio_adoption_next": "beat-preservation-core-v1/adoption-next.md"',
          '"audio_experiment_design": "hunyuan-audio-code-v1/experiment-design.md"':'"audio_experiment_design": "../labs/153-beat-preservation/training-design.md"',
          '"audio_experiment_implemented": false':'"audio_experiment_implemented": false,\r\n          "audio_core_implemented": true,\r\n          "audio_full_workflow_implemented": false,\r\n          "audio_core_parameters": 79524,\r\n          "audio_core_package_members": 7208,\r\n          "audio_core_optimizer_updates": 0',
          '"audio_small_component_forwards_this_batch"':'"audio_code_prior_batch_small_component_forwards"',
          '"audio_optimizer_updates_this_batch"':'"audio_code_prior_batch_optimizer_updates"',
          '"reading/hunyuan-audio-code-files-v1.jsonl"':'"reading/hunyuan-audio-code-files-v1.jsonl",\r\n        "reading/beat-preservation-core-v1.md"'
        }
        for old_s,new_s in replacements.items():assert text.count(old_s)==1,old_s;text=text.replace(old_s,new_s,1)
        after=text.encode('utf8');new=json.loads(after)
        assert len(new['families'])==len(old['families'])
        for old_f,new_f in zip(old['families'],new['families']):
            if old_f['family']!='混元 Hunyuan':assert old_f==new_f,old_f['family']
        assert {k:v for k,v in old.items() if k!='families'}=={k:v for k,v in new.items() if k!='families'}
    elif name.endswith('implementation-log.md'):
        append='\r\n\r\n## 2026-10-25：Lab153原创完整设计v2与核心实现\r\n\r\n'+notice.replace('\n','\r\n');after=before+append.encode('utf8')
    else:
        boundary=before.index(b'\n')+1;after=before[:boundary]+b'\r\n'+notice.replace('\n','\r\n').encode('utf8')+before[boundary:]
    pending.append((p,after));records.append({'path':name,'before_sha256':sha(before),'after_sha256':sha(after),'old_bytes':len(before),'new_bytes':len(after)})
for p,after in pending:p.write_bytes(after)
write(d/'maintenance-preservation.json',{'passed':True,'other_families_identical':True,'before_matches_parent':True,'files':records})
changed=subprocess.check_output(['git','diff','--name-only',parent],cwd=root).decode('utf8').splitlines();assert set(changed)==set(maintenance),changed
sources=[spec(p) for p in sorted(lab.iterdir()) if p.is_file()]
for p in list(lab.glob('*.py'))+list(d.glob('*.py')):ast.parse(p.read_bytes(),filename=str(p))
write(root/'research/manifests/beat-preservation-core-v1.json',{'version':'core-v1','design':'v2','parent_commit':parent,'sources':sources,'origin_plan':spec(origin),'package':{'path':'research/beat-preservation-core-v1/beat-preservation-core-v1.zip','sha256':pack['zip_sha256'],'members':pack['file_count'],'bytes':pack['zip_bytes']},'upstream_reading_credit_added':0,'Datawhale_credit_added':0})
acceptance={'passed':True,'scope':'original core implementation only; full training/sampling/recovery/formal integration pending','date':'2026-10-25','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','this_goal_turn':'progress',
 'checks':{'original_data':data,'model_checks':len(model['checks']),'protocol_checks':51,'scoring_fixtures':29,'oracle_passes':8,'negative_cases_correctly_failed':21,'alignment_events':96,'static_sheet_frames':192,'package_members':pack['file_count'],'portable_data_equal':6953,'portable_batch8_forward':True,'overwrite_refusal_unchanged':True,'syntax_parsed':True,'old_tracked_content_outside_four_maintenance_files_unchanged':True,'other_families_unchanged':True},
 'execution':{'local':model['counts'],'portable':{'forward_entries':1,'forward_completed':1,'autograd_calls':0,'optimizer_updates':0},'full_learning':False,'neural_quality_evaluated':False,'GPU':0,'new_weights':0,'installs':0,'API':0,'fees':0,'new_agents':0,'listening':False,'video_playback':False,'new_upstream_full_readings':0,'new_Datawhale_readings':0},
 'failures_preserved':[{'status':'check-data-v1.status.json','cause':'checker compared JSON list against tuple; generator unchanged'},{'status':'portable-overwrite-refusal-v1.status.json','cause':'expected refusal on existing output directory'},{'record':'finalization-v1-failure.json','cause':'evidence guard initially compared deliberately different design/plan version labels'},{'status':'finalize-evidence-v2.status.json','cause':'guard also assumed compact implementation plan contained all design metadata; corrected to compare 5 inherited fields and all 768 actual worlds against source design'}],
 'formal_content':345,'navigation':7,'new_formal_pages':0,'public_release':False,'package_sha256':pack['zip_sha256'],'terminal_statuses':{name:s['exit_code'] for name,s in statuses.items()},'next':'beat-preservation-core-v1/adoption-next.md',
 'evidence':[spec(p) for p in [d/'package-manifest.json',d/'portable-result.json',d/'visual-review.json',d/'maintenance-preservation.json',root/'research/manifests/beat-preservation-core-v1.json',lab/'results/model-check-v1/results.json',lab/'results/protocol-check-v1/results.json',lab/'results/reference-v1/results.json',lab/'results/alignment-v1/results.json']]}
write(root/'research/beat-preservation-core-acceptance-v1.json',acceptance)
print(json.dumps({'passed':True,'formal_content':345,'navigation':7,'package_members':7208,'data_equal':6953,'maintenance':len(records),'goal':'active'}))
