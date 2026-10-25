from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
paragraphs=[
'**最新续作定位（Lab158神经核心与恢复）**：2026-10-26，Goal active，父afa07760。原创25312参数decoder、四条件SFT配对、CPU诊断/恢复、13条件真实生成与输入专用包完成；详Lab158 NEURAL_GUIDE/AMENDMENTS_02、reading/two-counter-core-v1.md及two-counter-core-acceptance-v1.json。正式369正文+7导航不变。',
'**实际检查**：17机制、16坏checkpoint拒绝；连续12与新进程5+7的137张量/961普通叶及四验证文件同，完成复开0新计算。验证0/8、13条件均0/16；19559生成logprob全重算最大误差2.384e-7。12成员112352B包项目外416输入原/改ID及CLI16条同、16篡改条件拒绝。两对照24更新/96反向，机制另7反向含1纯张量；单模型最长12步。',
'**直接下一与边界**：按two-counter-core-v1/adoption-next.md补完整运行计划/分项与配对报告、真实可恢复输出队列/终止恢复/包外，再Seed-OSS三正式页。训练预算U/0/64，16/32未见；三seed2000步/GPU/DDP未跑。101旧Lab158文件保持、README有快照；旧Lab157/候选/设计/源锁保持。0新论文/Datawhale信用/上游权重/安装/API/GPU/代理/听核/云费，全部家族/17方向/逐篇与最终公开验收继续；私有备份，未公开/complete。']
changed=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=R/rel;before=(D/'before'/rel).read_bytes();assert p.read_bytes()==before,rel
    text=before.decode('utf8');nl='\r\n' if '\r\n' in text else '\n'
    if rel.endswith('model-source-inbox.json'):
        replacements={
          'early_Thinking_formal_Seed_OSS_candidates_Lab158_data_and_budget_controls_ready_neural_formal_pending':'early_Thinking_formal_Seed_OSS_Lab158_neural_core_ready_run_layer_formal_other_branches_pending',
          '早期Thinking三正式页已核；Seed-OSS两候选与Lab158数据/独立评分/预算事件完成，接神经诊断恢复/真实控制/正式整合，再其余分支和全书。':'早期Thinking三正式页已核；Seed-OSS两候选/Lab158数据和神经诊断恢复/真实13条件/输入专用包完成，接运行层/队列与正式整合，再其余分支和全书。',
          'Seed_OSS_Lab158_data_and_policy_bound_budget_audit_ready_neural_formal_modern_branches_pending':'Seed_OSS_Lab158_neural_core_recovery_and_input_bundle_done_run_layer_formal_pending',
          '按two-counter-data-v1/adoption-next.md锁SFT预算分布、实现神经核心/恢复/真实控制与包外，再Seed-OSS三正式页；随后现代卡/其余family-queue与整书完整范围。':'按two-counter-core-v1/adoption-next.md补完整计划/报告/真实可恢复输出队列与终止恢复/包外，再Seed-OSS三正式页；随后现代卡/其余family-queue与整书完整范围。'}
        for a,b in replacements.items():assert text.count(a)==1,a;text=text.replace(a,b)
        token='"reading/two-counter-data-v1.jsonl"';tail=text[text.index(token)+len(token):];ln='\r\n' if tail.startswith('\r\n') else '\n'
        a='        '+token+ln+'      ]';b='        '+token+','+ln+'        "reading/two-counter-core-v1.md",'+ln+'        "reading/two-counter-core-v1.jsonl"'+ln+'      ]';assert text.count(a)==1;text=text.replace(a,b)
        key='      "family_queue": "seed-intake-v1/family-queue.json",'
        record={'reading':'reading/two-counter-core-v1.md','manifest':'manifests/two-counter-core-v1.json','acceptance':'two-counter-core-acceptance-v1.json','lab':'labs/158-two-counter',
          'parameters':25312,'conditioning':['U-trace','S64-trace','U-direct','S0-direct'],'unseen_training_prompt_budgets':[16,32],'mechanism_tests':17,'checkpoint_rejections':16,
          'state_match_tensor_leaves':137,'state_match_primitive_leaves':961,'validation_successes':0,'validation_denominator':8,'conditions':13,'test_OOD_successes_each':0,'test_OOD_denominator_each':16,
          'probability_replay_tokens':19559,'probability_replay_max_error':2.384185791015625e-7,'portable_members':12,'portable_bytes':112352,'portable_neural_input_rows':416,'portable_CLI_rows':16,
          'full_completed_seeds':[],'neural_core_implemented':True,'output_queue_implemented':False,'formal_integration':False,'public_release':False,'family_complete':False}
        block=json.dumps(record,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',ln);assert text.count(key)==1;text=text.replace(key,key+ln+'      "two_counter_neural_core": '+block+',');json.loads(text)
    elif rel.endswith('implementation-log.md'):
        text+=nl+nl+'## 2026-10-26：Lab158神经核心、完整恢复与输入专用包'+nl+nl+nl.join('- '+s for s in paragraphs)+nl
    else:
        first=text.index('\n')+1;text=text[:first]+nl+nl.join('> '+s+nl for s in paragraphs)+nl+text[first:]
    p.write_bytes(text.encode('utf8'));changed.append({'path':rel,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
old=(D/'before/labs/158-two-counter/README.md').read_bytes();new=(R/'labs/158-two-counter/README.md').read_bytes()
changed.append({'path':'labs/158-two-counter/README.md','before_sha256':hashlib.sha256(old).hexdigest(),'after_sha256':hashlib.sha256(new).hexdigest()})
with (D/'maintenance-update.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'files':changed,'formal_content':369,'navigation':7},f,ensure_ascii=False,indent=2);f.write('\n')
print('4 maintenance files and Lab README accounted for')
