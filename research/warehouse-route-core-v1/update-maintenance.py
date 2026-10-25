from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;sys.path.insert(0,str(R/'labs/157-warehouse-route'))
from route_io import write_json
paragraphs=[
'**最新续作定位（Lab157神经核心与恢复）**：2026-10-26，Goal active，父b3c03373。actor261003/critic260353参数、SFT/完整奖励PPO/漏检奖励PPO、CPU断点恢复与项目外推理已实现。见Lab157 NEURAL_GUIDE/AMENDMENTS_02、reading/warehouse-route-core-v1.md及warehouse-route-core-acceptance-v1.json。',
'**实际检查**：12机制、4原子写故障注入、12坏checkpoint拒绝通过；三组连续12与5+7全状态同（353/633/633张量叶），PPO步5保留第三批第一遍；3组完成复开0新推理/更新。12成员包三模型各16题原ID/改ID输出同，包外评分同。三组验证0/8、测试/OOD0/16；漏检组32实际采样含warmup有2错误正例，不声称学会利用漏洞或能力收益。',
'**直接下一与边界**：按warehouse-route-core-v1/adoption-next.md补完整计划/报告、事件模拟、实际版本续生成队列与组过滤成本，再Seed两候选和实验正式整合。完整CPU三seed21配置/GPU/DDP仍设计。旧数据/源锁/正式366+7保持。两次WinError32/5失败与完整临时状态保留，有限重试后core-v3通过；训练累计含重试302优化器更新/1208反向，另机制7反向（含1纯张量）/1critic更新。0新全文/Datawhale/上游权重/安装/API/GPU/代理/听核/云费；全书范围继续，私有备份，未公开/complete。']
changed=[]
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','labs/157-warehouse-route/README.md']
for rel in paths:
    p=R/rel;before=(D/'before'/rel).read_bytes();assert p.read_bytes()==before,rel
    text=before.decode('utf8');nl='\r\n' if '\r\n' in text else '\n'
    if rel.endswith('model-source-inbox.json'):
        replacements={
        'thinking_and_VAPO_read_Lab157_data_scoring_analytic_baselines_ready_neural_and_formal_pending':'thinking_and_VAPO_read_Lab157_neural_recovery_portable_ready_queue_and_formal_pending',
        'VAPO全文与采用代码选段已核、DAPO与系统旧记录复用；接Lab157神经配置/真实采样与恢复、队列/包外，再两篇与实验正式整合。':'Lab157三组神经诊断/恢复与项目外推理已核；接完整计划/报告、事件与真实版本队列/组过滤成本，再两篇与实验正式整合。',
        'initial_reasoning_and_adopted_VAPO_read_Lab157_data_stage_done_neural_formal_other_branches_pending':'initial_reasoning_and_VAPO_read_Lab157_neural_core_done_queue_formal_other_branches_pending',
        '按seed-rl-adoption-v1/adoption-next.md续Lab157神经采样/恢复、事件与真实队列/包外、两候选及实验正式整合；随后family-queue与整书范围继续。':'按warehouse-route-core-v1/adoption-next.md续完整计划/报告、事件与真实版本队列/组过滤成本，再两候选及实验正式整合；随后family-queue与整书范围继续。'}
        for old,new in replacements.items():assert text.count(old)==1;text=text.replace(old,new)
        token='"reading/seed-rl-adoption-v1.jsonl"';tail=text[text.index(token)+len(token):];ln='\r\n' if tail.startswith('\r\n') else '\n'
        old='        '+token+ln+'      ]';new='        '+token+','+ln+'        "reading/warehouse-route-core-v1.md",'+ln+'        "reading/warehouse-route-core-v1.jsonl"'+ln+'      ]'
        assert text.count(old)==1;text=text.replace(old,new)
        key='      "family_queue": "seed-intake-v1/family-queue.json",'
        record={'reading':'reading/warehouse-route-core-v1.jsonl','manifest':'manifests/warehouse-route-core-v1.json','acceptance':'warehouse-route-core-acceptance-v1.json',
          'lab':'labs/157-warehouse-route','actor_parameters':261003,'critic_parameters':260353,'state_match_tensor_leaves':[353,633,633],
          'validation_successes':[0,0,0],'validation_denominator':8,'test_OOD_successes':[0,0,0],'test_OOD_denominator':16,
          'neural_core_implemented':True,'queue_implemented':False,'formal_integration':False,'family_complete':False}
        block=json.dumps(record,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',ln)
        assert text.count(key)==1;text=text.replace(key,key+ln+'      "neural_core": '+block+',');json.loads(text)
    elif rel.endswith('implementation-log.md'):
        text+=nl+nl+'## 2026-10-26：Lab157神经核心与恢复'+nl+nl+nl.join('- '+s for s in paragraphs)+nl
    elif rel.endswith('README.md'):
        old=[s for s in text.splitlines() if s.startswith('本阶段实现的是')];assert len(old)==1
        text=text.replace(old[0],'数据层已实现标准库有限任务、独立评分与解析基线。新增小Transformer、SFT/PPO诊断、完整断点恢复与项目外推理，实际命令和结果见[神经实验说明](NEURAL_GUIDE.md)及[阶段澄清](AMENDMENTS_02.md)。完整CPU三seed、事件/实际队列、GPU/DDP和正式网站验收继续按[原设计](../../research/seed-intake-v1/experiment-design.md)推进。')
    else:
        first=text.index('\n')+1;text=text[:first]+nl+nl.join('> '+s+nl for s in paragraphs)+nl+text[first:]
    p.write_bytes(text.encode('utf8'));changed.append({'path':rel,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
write_json(D/'maintenance-update.json',{'files':changed,'formal_count_unchanged':366,'navigation_unchanged':7})
print('5 scoped files updated')
