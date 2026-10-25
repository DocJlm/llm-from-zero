from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sys.path.insert(0,str(R/'labs/157-warehouse-route'))
from route_io import write_json
paragraphs=[
'**最新续作定位（Seed方法采用与Lab157数据层）**：2026-10-26，Goal active，父8ba0552d。VAPO v3全部13页文字、6页原图（2图/1表）已核；复用DAPO旧103源/21产物并扩读一个历史verl文件选段。Lab157原创2816题、诊断40题子集、环境/独立评分、精确规划/均匀策略DP已落盘。详reading/seed-rl-adoption-v1.md/jsonl与seed-rl-adoption-acceptance-v1.json。',
'**实际检查**：11测试方法（含19608序列与16807定长枚举）、25方法算术；2816条参考/最短长度独立核对通过，同构族无跨划分重复。全部目标直报攻击在漏检奖励得1/严格评分得0；解析规划2816/2816不是模型成绩。6成员评分包项目外8题原ID/改ID完整结果一致，21数据文件重新生成逐字一致。0神经前向/反向/更新。',
'**直接下一与边界**：按seed-rl-adoption-v1/adoption-next.md锁输入与神经配置、SFT/PPO小规模真实采样及12与5+7恢复、队列/包外，再Seed两候选和Lab157正式整合。原43源锁/两候选/设计/旧Lab与正式366+7保持；完整CPU三seed/多GPU仍设计。portable-v1误找LICENSE失败已保留并修正为LICENSE.md，v2通过。0新Datawhale信用/权重/安装/API/GPU/代理/听核/云费；其余Seed分支、全部家族/17方向/逐篇与最终公开验收继续，私有备份，未公开/complete。']
changed=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=R/rel;before=(D/'before'/rel).read_bytes();existing=p.read_bytes()
    text=before.decode('utf8');nl='\r\n' if '\r\n' in text else '\n'
    if rel.endswith('model-source-inbox.json'):
        changes={
        'thinking_v3_read_two_candidates_and_original_design_ready_adopted_algorithms_and_lab_pending':'thinking_and_VAPO_read_Lab157_data_scoring_analytic_baselines_ready_neural_and_formal_pending',
        '先对账既有VAPO/DAPO/优势与系统来源，核本实验实际采用的定义/代码，再实现Lab157及两篇正式整合；不用整个veRL审计替代教学推进。':'VAPO全文与采用代码选段已核、DAPO与系统旧记录复用；接Lab157神经配置/真实采样与恢复、队列/包外，再两篇与实验正式整合。',
        'initial_reasoning_report_read_family_inventory_registered_original_lab_and_other_branches_pending':'initial_reasoning_and_adopted_VAPO_read_Lab157_data_stage_done_neural_formal_other_branches_pending',
        '按seed-intake-v1/adoption-next.md核本实验实际采用的VAPO/DAPO/优势与系统来源，再Lab157与两候选正式整合；随后按family-queue续Seed其余关键路线及全书范围。':'按seed-rl-adoption-v1/adoption-next.md续Lab157神经采样/恢复、事件与真实队列/包外、两候选及实验正式整合；随后family-queue与整书范围继续。'}
        for old,new in changes.items():assert text.count(old)==1; text=text.replace(old,new)
        token='"reading/seed-intake-v1.jsonl"';tail=text[text.index(token)+len(token):]
        local_nl='\r\n' if tail.startswith('\r\n') else '\n'
        old='        "reading/seed-intake-v1.jsonl"'+local_nl+'      ]'
        new='        "reading/seed-intake-v1.jsonl",'+local_nl+'        "reading/seed-rl-adoption-v1.md",'+local_nl+'        "reading/seed-rl-adoption-v1.jsonl"'+local_nl+'      ]'
        assert text.count(old)==1;text=text.replace(old,new)
        old='      "family_queue": "seed-intake-v1/family-queue.json",'
        addition={'reading':'reading/seed-rl-adoption-v1.jsonl','manifest':'manifests/seed-rl-adoption-v1.json',
          'acceptance':'seed-rl-adoption-acceptance-v1.json','lab':'labs/157-warehouse-route','full_tasks':2816,
          'diagnostic_subset_tasks':40,'new_full_paper_reading_credit':1,'new_Datawhale_credit':0,
          'neural_implemented':False,'formal_integration':False,'model_runs':0,'family_complete':False}
        block=json.dumps(addition,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',local_nl)
        assert text.count(old)==1;text=text.replace(old,old+local_nl+'      "rl_adoption_and_data": '+block+',')
        json.loads(text)
    elif rel.endswith('implementation-log.md'):
        text=text.rstrip('\r\n')+nl+nl+'## 2026-10-26：Seed方法采用与Lab157数据层'+nl+nl+nl.join('- '+s for s in paragraphs)+nl
    else:
        first=text.index('\n')+1
        text=text[:first]+nl+nl.join('> '+s+nl for s in paragraphs)+nl+text[first:]
    assert existing in (before,text.encode('utf8')), 'unrelated concurrent change: '+rel
    p.write_bytes(text.encode('utf8'))
    changed.append({'path':rel,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
write_json(D/'maintenance-update.json',{'files':changed,'old_bytes_preserved_in':'before/','formal_count_unchanged':366,'navigation_unchanged':7})
print('4 maintenance files updated')
