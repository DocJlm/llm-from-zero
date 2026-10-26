from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
paras=[
'**最新续作定位（Lab159信息查询参照）**：2026-10-26，Goal active，父e47ffcbd。原创5632题/80诊断子集/24对干预、64编号动作/两预算/环境与独立评分及四解析策略已实现。详Lab159 README/CONTRACT/TRAINING_DESIGN、reading/belief-query-data-v1.md与belief-query-data-acceptance-v1.json；正式372正文+7导航不变。',
'**实际检查**：19测试（3600状态/81预算组合）、5632全量参照及四类各5632负对照、24条件1920诊断响应通过。猜测真值40/80但有依据10/80；minimax查询0/1/2/3/6为20/38/56/72/80。127成员2241147B包外126摘要/35数据重建、80原ID和80改ID响应/评分一致；均解析脚本，0神经调用。',
'**直接下一与边界**：按belief-query-data-v1/adoption-next.md直接做Seed1.6/1.8模型/原文/实验三正式页与交互下载/本地验收，再2.0/2.1（仍未读）、其余家族/分支/17方向/Datawhale逐篇与最终公开验收。完整神经/持久恢复/CPU至多GPU仅设计，遵从PROJECT不加全量训练门槛；静态改ID不冒称中断恢复。旧Lab158/157、源/候选/设计/正式页保持，0新增全文/Datawhale/权重/安装/API/GPU/代理/听核/云费。私有备份，未公开/complete。']
changed=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=R/rel;before=(D/'before'/rel).read_bytes();assert p.read_bytes()==before,rel
    txt=before.decode('utf8');nl='\r\n'if'\r\n'in txt else'\n'
    if rel.endswith('model-source-inbox.json'):
        replacements={
          'early_Thinking_Seed_OSS_formal_modern_1_6_1_8_primary_candidates_checked_other_branches_pending':'early_Thinking_Seed_OSS_formal_modern_1_6_1_8_Lab159_reference_checked_formal_other_branches_pending',
          '早期Thinking及Seed-OSS正式页已核；1.6/1.8原始资料/候选/查询设计与有限数学核验完成，接有界Lab159与正式整合，再2.x/其余分支和全书。':'早期Thinking及Seed-OSS正式页已核；1.6/1.8候选和Lab159标准库参照/独立评分/包外已核，直接正式整合，再2.x/其余分支和全书。',
          'Seed1_6_bilingual_article_Seed1_8_48_page_card_read_candidates_and_finite_checks_done_2_0_2_1_unread':'Seed1_6_1_8_read_candidates_and_Lab159_reference_verified_formal_pending_2_0_2_1_unread',
          '1.6技术文/1.8模型卡与发布文已按实际范围读；接Lab159有界参照与三正式页。2.0/2.1仍缓存未读，1.8未知架构不借1.6或OSS填补。':'1.6技术文/1.8模型卡与发布文已读；Lab159数据/事件/独立评分/包外完成，接三正式页与交互。2.0/2.1仍缓存未读，不借1.6/OSS填1.8未知架构。',
          'modern_Seed1_6_1_8_primary_candidates_design_checks_done_formal_and_2_x_other_branches_pending':'modern_Seed1_6_1_8_Lab159_standard_library_reference_verified_formal_2_x_other_branches_pending',
          '按seed-modern-primary-v1/adoption-next.md接有界标准库Lab159与三正式页，保留神经/多GPU完整设计；再2.0/2.1逐页、其余family-queue和整书完整范围。':'按belief-query-data-v1/adoption-next.md直接做1.6/1.8模型/原文/Lab159三正式页及交互下载验收；神经/多GPU保留完整设计，再2.x逐页/其余family-queue/整书完整范围。'}
        for a,b in replacements.items():assert txt.count(a)==1,a;txt=txt.replace(a,b)
        token='"reading/seed-modern-primary-v1.jsonl"';tail=txt[txt.index(token)+len(token):];ln='\r\n'if tail.startswith('\r\n')else'\n'
        a='        '+token+ln+'      ]';b='        '+token+','+ln+'        "reading/belief-query-data-v1.md",'+ln+'        "reading/belief-query-data-v1.jsonl"'+ln+'      ]'
        assert txt.count(a)==1;txt=txt.replace(a,b)
        key='      "family_queue": "seed-intake-v1/family-queue.json",'
        record={'reading':'reading/belief-query-data-v1.md','manifest':'manifests/belief-query-data-v1.json','acceptance':'belief-query-data-acceptance-v1.json',
          'lab':'159-belief-query','full_tasks':5632,'diagnostic_subset':80,'intervention_pairs':24,'tests':19,'two_box_states':3600,'budget_combinations':81,
          'full_reference_verified':5632,'negative_control_types':4,'negative_rows_per_type':5632,'diagnostic_conditions':24,'diagnostic_responses':1920,
          'package_members':127,'package_bytes':2241147,'rebuilt_data_files':35,'package_original_id_rows':80,'package_renamed_id_rows':80,
          'neural_calls':0,'full_training_completed':False,'persistent_recovery_implemented':False,'new_full_paper_credit':0,'Datawhale_credit':0,
          'standard_library_reference_complete':True,'formal_integration':False,'family_complete':False,'public_release':False}
        block=json.dumps(record,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',ln)
        assert txt.count(key)==1;txt=txt.replace(key,key+ln+'      "belief_query_reference": '+block+',');json.loads(txt)
    elif rel.endswith('implementation-log.md'):
        txt+=nl+nl+'## 2026-10-26：Lab159数据、查询协议与独立参照'+nl+nl+nl.join('- '+x for x in paras)+nl
    else:
        i=txt.index('\n')+1;txt=txt[:i]+nl+nl.join('> '+x+nl for x in paras)+nl+txt[i:]
    p.write_bytes(txt.encode('utf8'));changed.append({'path':rel,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
with(D/'maintenance-update.json').open('x',encoding='utf8',newline='\n')as f:json.dump({'files':changed,'formal_content':372,'navigation':7},f,ensure_ascii=False,indent=2);f.write('\n')
print('4 maintenance files updated; standard-library Lab159 ready for formal integration')
