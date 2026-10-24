"""Record bounded workflow acceptance and reversible maintenance updates."""
from pathlib import Path
import ast,fnmatch,hashlib,json,subprocess,sys
root=Path(__file__).resolve().parents[2];d=Path(__file__).parent;lab=root/'labs/153-beat-preservation';runs=lab/'results/recovery-v1'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(b):return hashlib.sha256(b).hexdigest()
def spec(p):
    raw=p.read_bytes();return {'path':p.relative_to(root).as_posix(),'bytes':len(raw),'sha256':sha(raw)}
def write(p,x):
    assert not p.exists(),p;p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def canonical(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf8')
parent=read(d/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()==parent
portable=read(d/'portable-result.json');assert portable['passed'] and portable['exact_artifact_count']==150 and portable['complete_state_trees_equal']==10
assert read(d/'verify-portable-v1.status.json')['exit_code']==0
workflow=portable['workflow'];assert workflow['passed'] and workflow['terminal_commands']==20
assert all(x['exit_code']==x['expected_exit_code'] for x in workflow['commands']) and sum(x['exit_code']==1 for x in workflow['commands'])==1
package=read(d/'package-manifest.json');assert package['file_count']==9593 and package['zip_bytes']==34921519
assert sha((d/'beat-preservation-workflow-v1.zip').read_bytes())==package['zip_sha256']
current=[p for p in lab.rglob('*') if p.is_file() and not p.relative_to(lab).as_posix().startswith('runtime-views-v1/') and '__pycache__' not in p.parts and not fnmatch.fnmatch(p.name,'*.pt*') and p.suffix!='.pyc']
assert {p.relative_to(lab).as_posix() for p in current}=={m['path'] for m in package['members']}
for m in package['members']:
    raw=(lab/m['path']).read_bytes();assert len(raw)==m['bytes'] and sha(raw)==m['sha256'],m['path']
core=read(root/'research/beat-preservation-core-v1/package-manifest.json');modified_core={'README.md','SOURCES.md','training-design.md','views.py'};preserved=0
for m in core['members']:
    if m['path'] not in modified_core:assert sha((lab/m['path']).read_bytes())==m['sha256'],m['path'];preserved+=1
assert preserved==7204
checks={name:read(runs/name/'results.json') for name in ['training-check-v1','sampling-recovery-v1','generation-state-check-v1','read-audit-check-v1','evaluation-check-v2']}
assert all(x['passed'] for x in checks.values())
assert checks['training-check-v1']['bad_checkpoint_count']==37 and all(x['tensor_leaves']==187 and x['all_payload_fields_exact'] for x in checks['training-check-v1']['state_comparisons'])
assert checks['sampling-recovery-v1']['continuations']==20 and checks['generation-state-check-v1']['case_count']==46
assert checks['read-audit-check-v1']['boundary_check_count']==8 and len(checks['evaluation-check-v2']['cases'])==13
scores={arm:read(runs/(arm+'-scores-v2')/'results.json') for arm in ('timed','pooled')}
for arm,score in scores.items():
    assert score['overall']['requested']==32 and score['overall']['successes']['protocol']==32
    assert all(value==0 for key,value in score['overall']['successes'].items() if key!='protocol')
    assert score['overall']['rates']['preservation']['denominator']==28 and not score['full_learning_executed'] and not score['full_test_executed']
account=read(d/'execution-accounting.json');assert account['maximum_steps']==6
local_tensors=read(d/'local-tensor-files.json');portable_tensors=read(d/'portable-tensor-files.json');assert local_tensors['files']==135 and portable_tensors['files']==130
ignored=['labs/153-beat-preservation/results/recovery-v1/'+m['path'] for m in local_tensors['members']]+['labs/153-beat-preservation/runtime-views-v1/'+key+'/manifest.json' for key in ['trainG','trainE','devG','devE','testG','testE','smokeG','smokeE']]
result=subprocess.run(['git','check-ignore','--stdin','-z'],input=('\0'.join(ignored)+'\0').encode(),stdout=subprocess.PIPE,cwd=root)
assert result.returncode==0 and {x.decode() for x in result.stdout.split(b'\0') if x}==set(ignored)
status={p.name:read(p) for p in d.glob('*.status.json')};assert all(s['exit_code']==0 for s in status.values())
for p in list(lab.glob('*.py'))+list(d.rglob('*.py')):ast.parse(p.read_bytes(),filename=str(p))
# Verify that the pre-correction runtime sources are actually the old ones.
common=['protocol.py','views.py','read_audit.py','runtime_data.py','checkpoint.py','model.py','runtime-contract.json']
extras={'train153-v1':['training.py','train.py','sampling.py','scene.py'],'sample153-v1':['training.py','train.py','sampling.py','scene.py','generation.py','sample.py']}
historical={}
for kind,extra in extras.items():
    identity=sha(canonical({name:sha((d/'first-runtime-source'/name).read_bytes()) for name in common+extra}))
    folders=['timed-cont','timed-part','pooled-cont'] if kind=='train153-v1' else ['timed-G','timed-E']
    assert all(read(runs/name/'summary.json')['source_sha256']==identity for name in folders);historical[kind]=identity
formal=list((root/'docs/zh-cn').rglob('*.md'));navigation=[p for p in formal if p.name=='index.md' or p==root/'docs/zh-cn/reading.md'];assert len(formal)==352 and len(navigation)==7
before_paths=['.gitignore','HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']+['labs/153-beat-preservation/'+name for name in sorted(modified_core)]
for name in before_paths:assert (d/'before'/name).read_bytes()==subprocess.check_output(['git','show',parent+':'+name],cwd=root),name
ignore_before=(d/'before/.gitignore').read_bytes();assert (root/'.gitignore').read_bytes()==ignore_before+b'labs/153-beat-preservation/**/*.pt*\r\nlabs/153-beat-preservation/runtime-views-v1/\r\n'
allowed_pre={'.gitignore'}|{'labs/153-beat-preservation/'+name for name in modified_core}
assert set(subprocess.check_output(['git','diff','--name-only',parent],cwd=root).decode().splitlines())==allowed_pre

notice='''> **最新续作定位（Lab153完整CPU流程完成）**：2026-10-25，Goal active，父3560a127。两组连续6与2+4的187张量及全部状态一致；20采样续跑、37训练坏状态、46生成坏状态/文件改变、13评分反例与8读取/结构检查通过。详reading/beat-preservation-recovery-v1.md与beat-preservation-recovery-acceptance-v1.json。
>
> **结果与包外**：64主要输出协议全过，事件/时刻/顺序/峰值/背景/波形/严格成功全0，E保留0/56。9593成员34921519B包外20命令（19成功+1预期覆盖拒绝），6953数据/八视图重建、150实际产物逐字节同。最长仍6步，2000步三seed/GPU仍设计；本地38与包外24次更新均为重复诊断，不能相加当完整学习。
>
> **直接下一**：按beat-preservation-recovery-v1/adoption-next.md接混元声音专题、Foley/AuK两带读、Lab153正式页与两交互。正式345+7未增；完整首版其他家族/17方向/Datawhale逐篇/公开验收继续。
>
> **边界与保持**：余弦末次应用值和评分自报分母已修正，旧源/运行保留；135本地/130包外pt仅本地，6212运行视图可重建。旧7204核心文件及旧正式页/其他Lab的Git内容保持，四核心说明/读取校验有before。无新上游通读、Datawhale信用、权重下载/安装/推理API/GPU/代理/费用/听核。旧试听审阅不扩，无新browser/preview，旧Chrome空白页关闭未知。私有备份，未公开/complete。
>

'''
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'];pending=[]
for name in maintenance:
    p=root/name;before=(d/'before'/name).read_bytes();assert p.read_bytes()==before,name
    if name.endswith('model-source-inbox.json'):
        text=before.decode('utf8');old=json.loads(before)
        changes={
         'language_OCR_image_video_formal_done_audio_core_implemented_training_sampling_formal_remaining_pending':'language_OCR_image_video_formal_done_audio_CPU_workflow_done_audio_formal_remaining_pending',
         'Lab153核心与包外重建已完成；接训练/采样恢复、64有限请求与实际读取审计，再声音正式页/交互。其余多模态/专用、全部家族、Datawhale、17方向与整书公开验收继续。':'Lab153完整CPU流程和包外重建已完成，64有限输出严格成功全0；接声音专题、两带读、实验正式页及交互。其余多模态/专用、全部家族、Datawhale、17方向与整书公开验收继续。',
         'video_formal_done_audio_core_v1_design_v2_done_training_sampling_formal_pending':'video_formal_done_audio_CPU_workflow_done_audio_formal_pending',
         '按beat-preservation-core-v1/adoption-next.md接Lab153训练/采样恢复与文件评分，再三正文与实验正式页/交互，继续全书既定范围。':'按beat-preservation-recovery-v1/adoption-next.md接混元声音专题、两带读、Lab153正式页与两交互，继续全书既定范围。',
         '"audio_reading": "reading/beat-preservation-core-v1.md"':'"audio_reading": "reading/beat-preservation-recovery-v1.md",\r\n          "audio_core_reading": "reading/beat-preservation-core-v1.md"',
         '"audio_acceptance": "beat-preservation-core-acceptance-v1.json"':'"audio_acceptance": "beat-preservation-recovery-acceptance-v1.json",\r\n          "audio_core_acceptance": "beat-preservation-core-acceptance-v1.json"',
         '"audio_adoption_next": "beat-preservation-core-v1/adoption-next.md"':'"audio_adoption_next": "beat-preservation-recovery-v1/adoption-next.md"',
         '"audio_experiment_implemented": false':'"audio_experiment_implemented": true',
         '"audio_full_workflow_implemented": false':'"audio_full_workflow_implemented": true',
         '"audio_core_optimizer_updates": 0':'"audio_core_optimizer_updates": 0,\r\n          "audio_workflow_package_members": 9593,\r\n          "audio_CPU_main_requests": 64,\r\n          "audio_CPU_main_protocol_passes": 64,\r\n          "audio_CPU_main_strict_passes": 0,\r\n          "audio_CPU_longest_updates": 6,\r\n          "audio_full_learning_executed": false,\r\n          "audio_execution_record": "beat-preservation-recovery-v1/execution-accounting.json"',
         '        "reading/beat-preservation-core-v1.md"':'        "reading/beat-preservation-core-v1.md",\r\n        "reading/beat-preservation-recovery-v1.md"'
        }
        for a,b in changes.items():assert text.count(a)==1,a;text=text.replace(a,b,1)
        after=text.encode('utf8');new=json.loads(after)
        assert len(old['families'])==len(new['families'])
        allowed_entry={'state','next','audio_reading','audio_core_reading','audio_acceptance','audio_core_acceptance','audio_adoption_next','audio_experiment_implemented','audio_full_workflow_implemented','audio_workflow_package_members','audio_CPU_main_requests','audio_CPU_main_protocol_passes','audio_CPU_main_strict_passes','audio_CPU_longest_updates','audio_full_learning_executed','audio_execution_record'}
        for a,b in zip(old['families'],new['families']):
            if a['family']!='混元 Hunyuan':assert a==b,a['family'];continue
            assert {k:v for k,v in a.items() if k not in ('entries','state','next','reading_records')}=={k:v for k,v in b.items() if k not in ('entries','state','next','reading_records')}
            assert len(a['entries'])==len(b['entries'])
            for x,y in zip(a['entries'],b['entries']):
                if 'audio_reading' not in x:assert x==y
                else:assert {k:v for k,v in x.items() if k not in allowed_entry}=={k:v for k,v in y.items() if k not in allowed_entry}
        assert {k:v for k,v in old.items() if k!='families'}=={k:v for k,v in new.items() if k!='families'}
    elif name.endswith('implementation-log.md'):
        suffix='\r\n\r\n## 2026-10-25：Lab153完整CPU流程与包外验收\r\n\r\n'+notice.replace('\n','\r\n');after=(before+suffix.encode()).rstrip(b'\r\n')+b'\r\n';assert after.startswith(before)
    else:
        pos=before.index(b'\n')+1;after=before[:pos]+b'\r\n'+notice.replace('\n','\r\n').encode()+before[pos:]
    pending.append((p,after))
for p,raw in pending:p.write_bytes(raw)
records=[{'path':name,'before_sha256':sha((d/'before'/name).read_bytes()),'after_sha256':sha((root/name).read_bytes())} for name in before_paths]
write(d/'preservation-check.json',{'passed':True,'parent_commit':parent,'core_files_unchanged':preserved,'four_modified_core_paths':sorted(modified_core),'before_matches_parent':True,'other_families_and_Hunyuan_entries_unchanged':True,'files':records,'old_ignored_caches_not_reaudited':True})
manifest={'version':'beat-preservation-recovery-v1','parent_commit':parent,'source_files':[spec(p) for p in sorted(lab.iterdir()) if p.is_file()],'historical_runtime_source_identities':historical,'package':{'path':'research/beat-preservation-recovery-v1/beat-preservation-workflow-v1.zip','sha256':package['zip_sha256'],'bytes':package['zip_bytes'],'members':package['file_count']},'new_upstream_full_readings':0,'new_Datawhale_readings':0}
write(root/'research/manifests/beat-preservation-recovery-v1.json',manifest)
acceptance={'passed':True,'scope':'full original CPU workflow implemented and bounded six-step tests; full learning/GPU/formal integration pending','date':'2026-10-25','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','this_goal_turn':'progress','formal_content':345,'navigation':7,'new_formal_pages':0,
 'checks':{'full_training_state_comparisons':2,'tensor_leaves_each':187,'bad_training_checkpoints':37,'sampling_continuations':20,'bad_sampling_states_or_files':46,'actual_read_and_structure_checks':8,'evaluation_file_cases':13,'frozen_denominators':True,'actual_opens_checked':10,'portable_commands':20,'portable_expected_overwrite_refusals':1,'package_members_verified':9593,'data_rebuilt_same_bytes':6953,'view_contract_rebuilt_equal':True,'exact_portable_artifacts':150,'main_WAVs_equal':64,'main_raw_controls_equal':64,'complete_state_trees_equal':10,'scores_equal':2,'previous_core_files_preserved':7204,'other_families_preserved':True,'syntax_parsed':True},
 'quality':{arm:s['overall'] for arm,s in scores.items()},'execution':{'local':account['local']['totals'],'portable':account['portable']['totals'],'max_steps':6,'local_tensor_files':135,'portable_tensor_files':130,'full_learning_completed':False,'full_test_completed':False,'GPU_calls':0,'external_inference_calls':0,'downloaded_weights':0,'dependency_installs':0,'new_agents':0,'audio_listening':False,'new_upstream_full_readings':0,'new_Datawhale_readings':0},
 'corrections_preserved':['First cosine implementation reached the floor only after the final update; current applied final rate is exactly 1e-5. Original first-six weights match.','Evaluation initially used a self-declared request list; current denominators come from the frozen external registry. Thresholds unchanged.','Portable training checker explicitly marks historical pre-correction checkpoints unavailable instead of silently recreating them.'],
 'public_release':False,'package_sha256':package['zip_sha256'],'next':'beat-preservation-recovery-v1/adoption-next.md','terminal_statuses':{name:s['exit_code'] for name,s in status.items()},
 'evidence':[spec(p) for p in [d/'package-manifest.json',d/'portable-result.json',d/'execution-accounting.json',d/'local-tensor-files.json',d/'portable-tensor-files.json',d/'preservation-check.json',root/'research/manifests/beat-preservation-recovery-v1.json',root/'research/reading/beat-preservation-recovery-v1.md']]+[spec(runs/name/'results.json') for name in checks]}
write(root/'research/beat-preservation-recovery-acceptance-v1.json',acceptance)
print(json.dumps({'passed':True,'package_members':9593,'portable_exact_artifacts':150,'local_updates':38,'portable_updates':24,'formal_content':345,'goal':'active'}))
