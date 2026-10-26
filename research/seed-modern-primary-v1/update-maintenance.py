from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
paragraphs=[
'**最新续作定位（Seed1.6／1.8资料与候选）**：2026-10-26，Goal active，父22fb6b6a。1.6技术文中英/13张不同图、1.8模型卡48页文字/23页原图及发布文正文已核；LCB Pro仅指标选段。两篇八节六答案候选、信息查询八节实验设计与数学参照落盘，正式372正文+7导航不变。详reading/seed-modern-primary-v1.md及seed-modern-primary-acceptance-v1.json。',
'**实际检查**：当前checks-v2的20组检查通过，84672状态/392000世界判定及独立查询树一致、4455条五预算参照轨迹、十类坏输入；10严格公式/7本地链接/1原文锚点通过。45源文件记录+97派生锁、63阅读观察。PDF提取两次失败、汇总状态遗漏及首版Claude列名误抄均保留修订，不把脚本轨迹当模型成绩。',
'**直接下一与边界**：按seed-modern-primary-v1/adoption-next.md做有界标准库Lab159数据/动作合同/独立评分/包外，再三正式页；神经/CPU至多GPU完整设计保留，按PROJECT不强制每个家族跑全量训练。2.0/2.1仍未读，再其余分支/全家族17方向/Datawhale逐篇与最终公开验收。旧Lab158/157、125源锁和正式页保持；本批0神经/权重/安装/API/GPU/代理/听核/云费。私有备份，未公开/complete。']
changed=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=R/rel;before=(D/'before'/rel).read_bytes();assert p.read_bytes()==before,rel
    txt=before.decode('utf8');nl='\r\n' if '\r\n' in txt else '\n'
    if rel.endswith('model-source-inbox.json'):
        replacements={
          'early_Thinking_and_Seed_OSS_formal_local_checks_done_modern_and_other_branches_pending':'early_Thinking_Seed_OSS_formal_modern_1_6_1_8_primary_candidates_checked_other_branches_pending',
          '早期Thinking和Seed-OSS/Lab158三正式页及交互/源码包/本地站点已核；接现代卡/其余分支和全书，完整训练仍仅设计。':'早期Thinking及Seed-OSS正式页已核；1.6/1.8原始资料/候选/查询设计与有限数学核验完成，接有界Lab159与正式整合，再2.x/其余分支和全书。',
          'README_lines_1_180_read_remaining_code_configs_and_data_scope_pending':'fixed_sources_and_adopted_paths_read_Lab158_three_formal_pages_local_verified',
          '续读README、固定HF配置/词表/模板与预算源码，分开Base、woSyn、Instruct；不默认下载36B权重。':'以seed-oss-primary/seed-oss-formal记录为准；三正式页已本地核验，完整三seed/GPU仍设计，发布前再做全书终审。',
          'official_release_inventory_and_three_model_cards_cached_bodies_unread':'Seed1_6_bilingual_article_Seed1_8_48_page_card_read_candidates_and_finite_checks_done_2_0_2_1_unread',
          '1.6/1.8旧落地页只返回导航壳，改核官方博客与模型卡；三份已缓存卡片须逐页正文/图表核读，未公开架构不猜测。':'1.6技术文/1.8模型卡与发布文已按实际范围读；接Lab159有界参照与三正式页。2.0/2.1仍缓存未读，1.8未知架构不借1.6或OSS填补。',
          'Seed_OSS_Lab158_three_formal_pages_local_acceptance_complete_modern_other_branches_pending':'modern_Seed1_6_1_8_primary_candidates_design_checks_done_formal_and_2_x_other_branches_pending',
          '按seed-oss-formal-v1/adoption-next.md接现代Seed1.6/1.8/2.0/2.1卡片正文与图表、其余family-queue及整书完整范围；已缓存不算通读。':'按seed-modern-primary-v1/adoption-next.md接有界标准库Lab159与三正式页，保留神经/多GPU完整设计；再2.0/2.1逐页、其余family-queue和整书完整范围。'}
        for a,b in replacements.items():assert txt.count(a)==1,a;txt=txt.replace(a,b)
        token='"reading/seed-oss-formal-v1.jsonl"';tail=txt[txt.index(token)+len(token):];ln='\r\n' if tail.startswith('\r\n') else '\n'
        a='        '+token+ln+'      ]'
        b='        '+token+','+ln+'        "reading/seed-modern-primary-v1.md",'+ln+'        "reading/seed-modern-primary-v1.jsonl"'+ln+'      ]'
        assert txt.count(a)==1;txt=txt.replace(a,b)
        key='      "family_queue": "seed-intake-v1/family-queue.json",'
        record={'reading':'reading/seed-modern-primary-v1.md','manifest':'manifests/seed-modern-primary-v1.json',
          'acceptance':'seed-modern-primary-acceptance-v1.json','source_file_records':45,'derived_files':97,'reading_observations':63,
          'new_full_model_card_credit':1,'new_technical_article_work_credit':1,'launch_article_body_credit':1,
          'new_full_research_paper_credit':0,'Datawhale_credit':0,'Seed1_8_text_pages':48,'Seed1_8_original_pages':23,
          'Seed1_6_unique_images':13,'Seed2_0_read':False,'Seed2_1_read':False,'candidate_pages':2,'candidate_answers':12,
          'current_checks':'seed-modern-primary-v1/checks-v2/summary.json','grouped_checks':20,'enumerated_states':84672,
          'fixture_episodes':4455,'strict_formulas':10,'local_links':7,'neural_calls':0,'experiment_design':'seed-modern-primary-v1/experiment-design.md',
          'Lab159_complete':False,'formal_integration':False,'public_release':False,'family_complete':False}
        block=json.dumps(record,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',ln)
        assert txt.count(key)==1;txt=txt.replace(key,key+ln+'      "seed_modern_primary": '+block+',');json.loads(txt)
    elif rel.endswith('implementation-log.md'):
        txt+=nl+nl+'## 2026-10-26：Seed1.6／1.8资料、候选与信息查询设计'+nl+nl+nl.join('- '+s for s in paragraphs)+nl
    else:
        first=txt.index('\n')+1;txt=txt[:first]+nl+nl.join('> '+s+nl for s in paragraphs)+nl+txt[first:]
    p.write_bytes(txt.encode('utf8'));changed.append({'path':rel,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
with (D/'maintenance-update.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'files':changed,'formal_content':372,'navigation':7},f,ensure_ascii=False,indent=2);f.write('\n')
print('4 maintenance files updated; formal catalog unchanged; stale SeedOSS entry reconciled to prior evidence')
