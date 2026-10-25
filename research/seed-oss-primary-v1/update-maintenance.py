from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
paragraphs=[
'**最新续作定位（Seed-OSS原始资料与候选）**：2026-10-26，Goal active，父ac880faf。固定README余段、模型卡/许可/推理例程、三HF配置模板及Transformers采用路径已读；45源锁含43新缓存。两篇八节六答案候选与双计数器八节实验设计完成，正式369正文+7导航不变。详reading/seed-oss-primary-v1.md/jsonl与seed-oss-primary-acceptance-v1.json。',
'**实际检查**：43机制检查、11严格公式/9本地链接通过。36B仅meta形状：36151104512参数/771名称与索引一致、0大模型计算。26976参数随机小结构实际13CPU前向/63输入位置/8生成token/1反向/0更新；缓存误差3.725e-8。19预算输入含异常、0预填/标签/贪心与工具首项边界已核；生成配置警告保留。',
'**直接下一与边界**：按seed-oss-primary-v1/adoption-next.md实现Lab158独立数据/评分/逐token计数、小神经恢复与包外，再Seed-OSS三正式页/交互/本地验收；随后现代卡与其余11分支、全部家族/17方向/Datawhale逐篇及最终公开验收。当前Lab158未创建；旧Lab157/正式页/依赖与旧源锁保持，0新论文/Datawhale信用/上游权重/安装/API/GPU/代理/听核/云费。会话终态，无预览；仅私有备份，未公开/complete。']
changed=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=R/rel;before=(D/'before'/rel).read_bytes();assert p.read_bytes()==before,rel
    txt=before.decode('utf8');nl='\r\n' if '\r\n' in txt else '\n'
    if rel.endswith('model-source-inbox.json'):
        replacements={
          'thinking_early_model_paper_Lab157_formal_local_verified_other_Doubao_Seed_branches_pending':'early_Thinking_formal_Seed_OSS_sources_checks_and_candidates_done_Lab158_formal_other_branches_pending',
          '早期推理两篇及Lab157正式页/交互/下载/本地站点已验收；接Seed-OSS与现代及多模态分支，完整家族与全书验收继续。':'早期Thinking三正式页已核；Seed-OSS源读/43机制/两候选/双计数器设计完成，接Lab158与正式整合，再现代及其余分支和全书。',
          'early_reasoning_three_formal_pages_local_verified_Seed_OSS_modern_multimodal_branches_pending':'Seed_OSS_primary_read_and_candidates_checked_Lab158_and_formal_pending_modern_other_branches_pending',
          '按seed-formal-v1/adoption-next.md接Seed-OSS余段/配置模板与预算源码，再现代模型卡及其余family-queue和整书完整范围；不把早期三页等同家族完成。':'按seed-oss-primary-v1/adoption-next.md先Lab158数据/独立评分/计数器/神经恢复与包外，再Seed-OSS正式页与交互；随后现代卡/其余family-queue与整书完整范围。'}
        for a,b in replacements.items():assert txt.count(a)==1,a;txt=txt.replace(a,b)
        token='"reading/seed-formal-v1.jsonl"';tail=txt[txt.index(token)+len(token):];ln='\r\n' if tail.startswith('\r\n') else '\n'
        a='        '+token+ln+'      ]';b='        '+token+','+ln+'        "reading/seed-oss-primary-v1.md",'+ln+'        "reading/seed-oss-primary-v1.jsonl"'+ln+'      ]'
        assert txt.count(a)==1;txt=txt.replace(a,b)
        key='      "family_queue": "seed-intake-v1/family-queue.json",'
        record={'reading':'reading/seed-oss-primary-v1.md','manifest':'manifests/seed-oss-primary-v1.json','acceptance':'seed-oss-primary-acceptance-v1.json',
          'source_locks':45,'new_cached_files':43,'full_paper_credit':0,'Datawhale_credit':0,'checks':43,'candidate_pages':2,'candidate_answers':12,'strict_formulas':11,'local_links':9,
          'full_meta_parameters':36151104512,'tiny_random_parameters':26976,'tiny_CPU_forward_calls':13,'tiny_input_positions':63,'tiny_generated_tokens':8,'tiny_backward_calls':1,'optimizer_updates':0,
          'experiment_design':'seed-oss-primary-v1/experiment-design.md','Lab158_implemented':False,'formal_integration':False,'public_release':False,'family_complete':False}
        block=json.dumps(record,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',ln)
        assert txt.count(key)==1;txt=txt.replace(key,key+ln+'      "seed_oss_primary": '+block+',');json.loads(txt)
    elif rel.endswith('implementation-log.md'):
        txt+=nl+nl+'## 2026-10-26：Seed-OSS原始资料、机制与候选'+nl+nl+nl.join('- '+s for s in paragraphs)+nl
    else:
        first=txt.index('\n')+1;txt=txt[:first]+nl+nl.join('> '+s+nl for s in paragraphs)+nl+txt[first:]
    p.write_bytes(txt.encode('utf8'));changed.append({'path':rel,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
with (D/'maintenance-update.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'files':changed,'formal_content':369,'navigation':7},f,ensure_ascii=False,indent=2);f.write('\n')
print('4 maintenance files updated; formal catalog unchanged')
