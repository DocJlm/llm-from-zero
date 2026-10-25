from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;sys.path.insert(0,str(R/'labs/157-warehouse-route'))
from route_io import write_json
paragraphs=[
'**最新续作定位（Lab157计划/报告与版本队列）**：2026-10-26，Goal active，父cb3012bb。21配置147命令计划、固定分母报告、3虚拟调度案例、真实0/2/4版本前缀队列与有限分组采样完成。详Lab157 QUEUE_GUIDE/AMENDMENTS_03、reading/warehouse-route-queue-v1.md及warehouse-route-queue-acceptance-v1.json。',
'**实际检查**：11控制、10状态/来源拒绝；连续/7事件续跑/实际worker259→86终止后恢复全状态同，完成复开0加载/推理。56生成token含8旧前缀重采，保留48，评分0/8；逐token概率重算误差0、3条最终建议混用2/4。15成员包外移动部分队列/改ID/独立评分/跨进程锁通过。64真实分组输出296token，严格0/64/0保留组，漏检9正例/7保留组，0该条件优化更新。',
'**直接下一与边界**：按warehouse-route-queue-v1/adoption-next.md直接制作Seed家族/Thinking带读/Lab157三正式页与交互、下载和站点验收，再Seed其余分支及全书。完整CPU0seed完成、均值null，GPU/DDP为设计；新快照额外4actor/6critic更新、40反向，队列全部尝试含包外/未提交累计400token，概率审计另56次。首轮控制文件读失败保留、不冒称强制终止，修复后通过。158旧Lab文件仅两说明更新有快照；正式366+7与源锁保持，0新全文/Datawhale/上游权重/安装/API/GPU/代理/听核/云费；私有备份，未公开/complete。']
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
       'labs/157-warehouse-route/README.md','labs/157-warehouse-route/NEURAL_GUIDE.md'];changed=[]
for rel in paths:
    p=R/rel;before=(D/'before'/rel).read_bytes();assert p.read_bytes()==before,rel
    text=before.decode('utf8');nl='\r\n' if '\r\n' in text else '\n'
    if rel.endswith('model-source-inbox.json'):
        replacements={
        'thinking_and_VAPO_read_Lab157_neural_recovery_portable_ready_queue_and_formal_pending':'thinking_and_VAPO_read_Lab157_neural_queue_and_plans_ready_formal_pending',
        'Lab157三组神经诊断/恢复与项目外推理已核；接完整计划/报告、事件与真实版本队列/组过滤成本，再两篇与实验正式整合。':'Lab157神经/恢复/完整计划/报告/虚拟调度/真实版本队列/组过滤成本已核；直接接两篇及实验正式页、交互/下载与站点验收。',
        'initial_reasoning_and_VAPO_read_Lab157_neural_core_done_queue_formal_other_branches_pending':'initial_reasoning_VAPO_and_Lab157_research_run_layer_done_formal_other_branches_pending',
        '按warehouse-route-core-v1/adoption-next.md续完整计划/报告、事件与真实版本队列/组过滤成本，再两候选及实验正式整合；随后family-queue与整书范围继续。':'按warehouse-route-queue-v1/adoption-next.md直接整合两候选与Lab157正式页/交互/站点验收；随后family-queue与整书完整范围继续。'}
        for a,b in replacements.items():assert text.count(a)==1;text=text.replace(a,b)
        token='"reading/warehouse-route-core-v1.jsonl"';tail=text[text.index(token)+len(token):];ln='\r\n' if tail.startswith('\r\n') else '\n'
        a='        '+token+ln+'      ]';b='        '+token+','+ln+'        "reading/warehouse-route-queue-v1.md",'+ln+'        "reading/warehouse-route-queue-v1.jsonl"'+ln+'      ]'
        assert text.count(a)==1;text=text.replace(a,b)
        key='      "family_queue": "seed-intake-v1/family-queue.json",'
        record={'reading':'reading/warehouse-route-queue-v1.jsonl','manifest':'manifests/warehouse-route-queue-v1.json','acceptance':'warehouse-route-queue-acceptance-v1.json',
          'lab':'labs/157-warehouse-route','full_plan_jobs':21,'full_plan_commands':147,'full_completed_seeds':[],
          'queue_generated_tokens':56,'queue_discarded_prefix_tokens':8,'queue_successes':0,'queue_denominator':8,
          'actual_terminal_worker_exit':86,'probability_replay_max_error':0.,'group_samples':64,'group_tokens':296,
          'strict_retained_groups':0,'flawed_retained_groups':7,'formal_integration':False,'family_complete':False}
        block=json.dumps(record,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',ln)
        assert text.count(key)==1;text=text.replace(key,key+ln+'      "run_layer_and_queue": '+block+',');json.loads(text)
    elif rel.endswith('implementation-log.md'):
        text+=nl+nl+'## 2026-10-26：Lab157计划、报告与版本队列'+nl+nl+nl.join('- '+s for s in paragraphs)+nl
    elif rel.endswith('README.md'):
        old='完整CPU三seed、事件/实际队列、GPU/DDP和正式网站验收继续按[原设计](../../research/seed-intake-v1/experiment-design.md)推进。'
        new='完整命令计划、虚拟调度、真实版本队列与组过滤成本已实现，见[运行与队列说明](QUEUE_GUIDE.md)。完整CPU三seed/GPU/DDP仍为设计，下一步为正式页面和站点验收。'
        assert text.count(old)==1;text=text.replace(old,new)
    elif rel.endswith('NEURAL_GUIDE.md'):
        old='当前完成CPU诊断、三组断点恢复和独立目录推理。完整CPU三seed、事件队列、真正续生成队列与GPU/DDP仍按原设计继续，不把12步诊断写成充分训练。'
        new='当前完成CPU诊断、三组断点恢复和独立目录推理；新增完整计划/报告、虚拟调度、真实版本队列及分组采样，见[运行与队列说明](QUEUE_GUIDE.md)。完整CPU三seed与GPU/DDP仍为设计，不把12步诊断写成充分训练。'
        assert text.count(old)==1;text=text.replace(old,new)
        old='后续继续事件与实际队列、完整运行报告、CPU至多GPU设计和正式网页整合。';new='运行层与队列见QUEUE_GUIDE；下一步为正式网页整合。'
        assert text.count(old)==1;text=text.replace(old,new)
    else:
        first=text.index('\n')+1;text=text[:first]+nl+nl.join('> '+s+nl for s in paragraphs)+nl+text[first:]
    p.write_bytes(text.encode('utf8'));changed.append({'path':rel,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
write_json(D/'maintenance-update.json',{'files':changed,'formal_content_unchanged':366,'navigation_unchanged':7})
print('6 scoped maintenance/guide files updated')
