from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
paragraphs=[
'**最新续作定位（Lab158计划/报告与真实队列）**：2026-10-26，Goal active，父cbceeca3。三seed11命令完整计划、240注册请求分项/配对报告、真实贪心前缀队列/终止恢复与包外迁移完成。详Lab158 RUN_GUIDE/AMENDMENTS_03、reading/two-counter-run-v1.md及two-counter-run-acceptance-v1.json；正式369正文+7导航不变。',
'**实际检查**：13测试、18状态/来源/迁移/锁拒绝；六请求528生成/3强制/2预填，连续/7事务续跑/worker259→86终止恢复事件同，概率最大差2.384e-7。保留孤立响应，分段/终止重算26/146位置，另1未提交生成实证。14成员117972B包外272事务部分队列原/改ID恢复及复开0计算通过。32新干预均失败，成对完整0/16，语义变化null。',
'**直接下一与边界**：按two-counter-run-v1/adoption-next.md正式制作Seed-OSS模型/原始资料带读/Lab158三页及交互/下载/站点验收，再现代卡与其余分支和全书。完整7072请求/seed仅计划，三seed未跑/均值null；诊断报告208旧+32新，额外384干预条件未跑。本轮6431前向/生成（含1未提交）、7934输入位置、248重算，0反向/更新。178旧Lab158文件/旧Lab157/候选/设计/源锁保持，2说明有快照。无新论文/Datawhale信用/上游权重/安装/API/GPU/代理/听核/云费；私有备份，未公开/complete。']
changes=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=R/rel;before=(D/'before'/rel).read_bytes();assert p.read_bytes()==before,rel;text=before.decode('utf8');nl='\r\n' if '\r\n' in text else '\n'
    if rel.endswith('model-source-inbox.json'):
        replacements={
          'early_Thinking_formal_Seed_OSS_Lab158_neural_core_ready_run_layer_formal_other_branches_pending':'early_Thinking_formal_Seed_OSS_Lab158_run_layer_ready_three_formal_pages_pending',
          '早期Thinking三正式页已核；Seed-OSS两候选/Lab158数据和神经诊断恢复/真实13条件/输入专用包完成，接运行层/队列与正式整合，再其余分支和全书。':'早期Thinking三正式页已核；Seed-OSS两候选/Lab158数据、神经、计划/报告/真实可恢复队列和包外已核，直接接三正式页，再其余分支和全书。',
          'Seed_OSS_Lab158_neural_core_recovery_and_input_bundle_done_run_layer_formal_pending':'Seed_OSS_Lab158_plan_reports_queue_recovery_complete_for_formal_adoption_other_branches_pending',
          '按two-counter-core-v1/adoption-next.md补完整计划/报告/真实可恢复输出队列与终止恢复/包外，再Seed-OSS三正式页；随后现代卡/其余family-queue与整书完整范围。':'按two-counter-run-v1/adoption-next.md直接整合Seed-OSS模型/原始资料带读/Lab158正式页、交互与下载和本地站点验收；随后现代卡/其余family-queue与整书完整范围。'}
        for a,b in replacements.items():assert text.count(a)==1,a;text=text.replace(a,b)
        token='"reading/two-counter-core-v1.jsonl"';tail=text[text.index(token)+len(token):];ln='\r\n' if tail.startswith('\r\n') else '\n'
        a='        '+token+ln+'      ]';b='        '+token+','+ln+'        "reading/two-counter-run-v1.md",'+ln+'        "reading/two-counter-run-v1.jsonl"'+ln+'      ]';assert text.count(a)==1;text=text.replace(a,b)
        key='      "family_queue": "seed-intake-v1/family-queue.json",'
        record={'reading':'reading/two-counter-run-v1.md','manifest':'manifests/two-counter-run-v1.json','acceptance':'two-counter-run-acceptance-v1.json','lab':'labs/158-two-counter',
          'full_plan_commands':11,'full_requests_each_seed':7072,'full_completed_seeds':[],'full_mean':None,'diagnostic_registered_requests':240,'reused_core_responses':208,'new_intervention_responses':32,
          'unit_tests':13,'state_source_migration_lock_rejections':18,'queue_generated_tokens':528,'queue_forced_tokens':3,'queue_prefill_tokens':2,
          'termination_exit_code':86,'max_resume_probability_error':2.384185791015625e-7,'portable_members':14,'portable_bytes':117972,'portable_partial_transactions':272,
          'new_model_forward_calls':6431,'new_input_positions':7934,'prefix_recompute_positions':248,'new_backwards':0,'new_optimizer_updates':0,
          'run_layer_implemented':True,'formal_integration':False,'public_release':False,'family_complete':False}
        block=json.dumps(record,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',ln);assert text.count(key)==1;text=text.replace(key,key+ln+'      "two_counter_run_layer": '+block+',');json.loads(text)
    elif rel.endswith('implementation-log.md'):text+=nl+nl+'## 2026-10-26：Lab158完整计划、分项报告与真实前缀恢复队列'+nl+nl+nl.join('- '+s for s in paragraphs)+nl
    else:
        first=text.index('\n')+1;text=text[:first]+nl+nl.join('> '+s+nl for s in paragraphs)+nl+text[first:]
    p.write_bytes(text.encode('utf8'));changes.append({'path':rel,'before_path':(D/'before'/rel).relative_to(R).as_posix(),'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
for name,before in [('README.md',D/'before/labs/158-two-counter/README.md'),('NEURAL_GUIDE.md',D/'before/NEURAL_GUIDE.md')]:
    p=R/'labs/158-two-counter'/name;changes.append({'path':p.relative_to(R).as_posix(),'before_path':before.relative_to(R).as_posix(),'before_sha256':hashlib.sha256(before.read_bytes()).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
with (D/'maintenance-update.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'files':changes,'formal_content':369,'navigation':7},f,ensure_ascii=False,indent=2);f.write('\n')
print('4 maintenance files updated; 2 Lab guides accounted for')
