from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
paragraphs=[
'**最新续作定位（Lab158双计数器数据与预算事件）**：2026-10-26，Goal active，父12277238。原创2816题/40诊断子集、16对干预、38-token协议、独立100状态评分与预算控制已实现。当前data-v1、references/controls/fixtures-v2、评分包v2，正式369正文+7导航不变。详reading/two-counter-data-v1.md与two-counter-data-acceptance-v1.json。',
'**实际检查**：29测试（600单步/21600三操作）、2816直接/轨迹正对照、四类各2816负对照和24文件重建通过。输入/目标最长40/103；13条件208脚本响应6587token、82强制/32预填，0神经调用。6成员7666B评分包项目外26正对照同、另16篡改policy拒绝。首版policy未绑定缺口与8旧源码/全部v1保留，已修为调用方expected_policy。',
'**直接下一与边界**：按two-counter-data-v1/adoption-next.md锁训练预算分布与足够联合上下文，实现小decoder/SFT诊断12与5+7恢复、真实输出/报告/队列/神经包，再Seed-OSS三正式页。F脚本知道真值，不冒充能力收益；H0/16/32/64仅脚本0/0/2/12（分母16）。旧Lab157/候选/设计/源锁保持，0新论文/Datawhale信用/权重/安装/API/GPU/代理/听核/云费；全部家族/17方向/逐篇与最终公开验收继续，私有备份，未公开/complete。']
changed=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=R/rel;before=(D/'before'/rel).read_bytes();assert p.read_bytes()==before,rel
    text=before.decode('utf8');nl='\r\n' if '\r\n' in text else '\n'
    if rel.endswith('model-source-inbox.json'):
        replacements={
          'early_Thinking_formal_Seed_OSS_sources_checks_and_candidates_done_Lab158_formal_other_branches_pending':'early_Thinking_formal_Seed_OSS_candidates_Lab158_data_and_budget_controls_ready_neural_formal_pending',
          '早期Thinking三正式页已核；Seed-OSS源读/43机制/两候选/双计数器设计完成，接Lab158与正式整合，再现代及其余分支和全书。':'早期Thinking三正式页已核；Seed-OSS两候选与Lab158数据/独立评分/预算事件完成，接神经诊断恢复/真实控制/正式整合，再其余分支和全书。',
          'Seed_OSS_primary_read_and_candidates_checked_Lab158_and_formal_pending_modern_other_branches_pending':'Seed_OSS_Lab158_data_and_policy_bound_budget_audit_ready_neural_formal_modern_branches_pending',
          '按seed-oss-primary-v1/adoption-next.md先Lab158数据/独立评分/计数器/神经恢复与包外，再Seed-OSS正式页与交互；随后现代卡/其余family-queue与整书完整范围。':'按two-counter-data-v1/adoption-next.md锁SFT预算分布、实现神经核心/恢复/真实控制与包外，再Seed-OSS三正式页；随后现代卡/其余family-queue与整书完整范围。'}
        for a,b in replacements.items():assert text.count(a)==1,a;text=text.replace(a,b)
        token='"reading/seed-oss-primary-v1.jsonl"';tail=text[text.index(token)+len(token):];ln='\r\n' if tail.startswith('\r\n') else '\n'
        a='        '+token+ln+'      ]';b='        '+token+','+ln+'        "reading/two-counter-data-v1.md",'+ln+'        "reading/two-counter-data-v1.jsonl"'+ln+'      ]'
        assert text.count(a)==1;text=text.replace(a,b)
        key='      "family_queue": "seed-intake-v1/family-queue.json",'
        record={'reading':'reading/two-counter-data-v1.md','manifest':'manifests/two-counter-data-v1.json','acceptance':'two-counter-data-acceptance-v1.json','lab':'labs/158-two-counter',
          'full_tasks':2816,'diagnostic_subset':40,'intervention_pairs':16,'vocabulary':38,'max_input_tokens':40,'max_reference_target_tokens':103,
          'unit_test_methods':29,'scripted_conditions':13,'scripted_responses':208,'scripted_generated_tokens_current_v2':6587,'forced_tokens_current_v2':82,'prefill_tokens_current_v2':32,
          'portable_members':6,'portable_bytes':7666,'portable_positive_runs':26,'policy_forgery_rejections':16,'requested_policy_bound':True,'historical_v1_preserved':True,
          'actual_neural_forward_calls':0,'neural_core_implemented':False,'formal_integration':False,'public_release':False,'family_complete':False}
        block=json.dumps(record,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',ln)
        assert text.count(key)==1;text=text.replace(key,key+ln+'      "two_counter_data_and_controls": '+block+',');json.loads(text)
    elif rel.endswith('implementation-log.md'):
        text+=nl+nl+'## 2026-10-26：Lab158双计数器数据、独立计数与预算控制'+nl+nl+nl.join('- '+s for s in paragraphs)+nl
    else:
        first=text.index('\n')+1;text=text[:first]+nl+nl.join('> '+s+nl for s in paragraphs)+nl+text[first:]
    p.write_bytes(text.encode('utf8'));changed.append({'path':rel,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
with (D/'maintenance-update.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'files':changed,'formal_content':369,'navigation':7},f,ensure_ascii=False,indent=2);f.write('\n')
print('4 maintenance files updated; formal catalog unchanged')
