from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;sys.path.insert(0,str(R/'labs/157-warehouse-route'))
from route_io import write_json
paragraphs=[
'**最新续作定位（Seed早期推理三正式页完成）**：2026-10-26，Goal active，父8db965ba。models/seed-thinking、papers/seed-thinking、labs/warehouse-route及三交互/14下载资源完成本地验收。正式369正文+7导航（180课程/50模型/70带读/68实验/1资源）。详reading/seed-formal-v1.md与seed-formal-acceptance-v1.json。',
'**实际检查**：409测试、1构建、38严格公式/28本地链接、24种明暗22px布局、18答案、6搜索、3收藏/进度恢复/互链、1复制/4下载通过。48截图实际看15；宽表与长公式可有界横向滚动，键盘核通过。122成员源码包项目外121摘要/21数据重建/计划锁/解析8/8通过，原3专用包字节同。0新神经调用/反向/更新。',
'**直接下一与边界**：按seed-formal-v1/adoption-next.md接Seed-OSS README余段/固定配置模板和预算代码，再1.6/1.8/2.x及其余11分支、全部家族/17方向/Datawhale逐篇与最终公开验收。旧Lab228文件/2候选/设计/源锁保持，5旧主线仅加7related；三神经0/16、队列0/8、分组0/64和漏检9正例照实。大chunk留整书性能门；Chrome会话与4217预览已关。0新全文/Datawhale/权重/安装/API/GPU/代理/听核/云费；私有备份，未公开/complete。']
changed=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=R/rel;before=(D/'before'/rel).read_bytes();assert p.read_bytes()==before,rel
    text=before.decode('utf8');nl='\r\n' if '\r\n' in text else '\n'
    if rel.endswith('model-source-inbox.json'):
        replacements={
        'thinking_and_VAPO_read_Lab157_neural_queue_and_plans_ready_formal_pending':'thinking_early_model_paper_Lab157_formal_local_verified_other_Doubao_Seed_branches_pending',
        'Lab157神经/恢复/完整计划/报告/虚拟调度/真实版本队列/组过滤成本已核；直接接两篇及实验正式页、交互/下载与站点验收。':'早期推理两篇及Lab157正式页/交互/下载/本地站点已验收；接Seed-OSS与现代及多模态分支，完整家族与全书验收继续。',
        'initial_reasoning_VAPO_and_Lab157_research_run_layer_done_formal_other_branches_pending':'early_reasoning_three_formal_pages_local_verified_Seed_OSS_modern_multimodal_branches_pending',
        '按warehouse-route-queue-v1/adoption-next.md直接整合两候选与Lab157正式页/交互/站点验收；随后family-queue与整书完整范围继续。':'按seed-formal-v1/adoption-next.md接Seed-OSS余段/配置模板与预算源码，再现代模型卡及其余family-queue和整书完整范围；不把早期三页等同家族完成。'}
        for a,b in replacements.items():assert text.count(a)==1;text=text.replace(a,b)
        token='"reading/warehouse-route-queue-v1.jsonl"';tail=text[text.index(token)+len(token):];ln='\r\n' if tail.startswith('\r\n') else '\n'
        a='        '+token+ln+'      ]';b='        '+token+','+ln+'        "reading/seed-formal-v1.md",'+ln+'        "reading/seed-formal-v1.jsonl"'+ln+'      ]';assert text.count(a)==1;text=text.replace(a,b)
        key='      "family_queue": "seed-intake-v1/family-queue.json",'
        record={'reading':'reading/seed-formal-v1.md','manifest':'manifests/seed-formal-v1.json','acceptance':'seed-formal-acceptance-v1.json',
          'pages':['models/seed-thinking','papers/seed-thinking','labs/warehouse-route'],'components':3,'download_assets':14,'tests_passed':409,
          'layout_combinations':24,'search_checks':6,'bookmarks':3,'source_bundle_members':122,'source_bundle_bytes':3606599,
          'new_model_calls':0,'formal_integration':True,'local_checks_passed':True,'public_release':False,'family_complete':False}
        block=json.dumps(record,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',ln)
        assert text.count(key)==1;text=text.replace(key,key+ln+'      "early_reasoning_formal": '+block+',');json.loads(text)
    elif rel.endswith('implementation-log.md'):
        text+=nl+nl+'## 2026-10-26：Seed早期推理与Lab157三正式页'+nl+nl+nl.join('- '+s for s in paragraphs)+nl
    else:
        first=text.index('\n')+1;text=text[:first]+nl+nl.join('> '+s+nl for s in paragraphs)+nl+text[first:]
    p.write_bytes(text.encode('utf8'));changed.append({'path':rel,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
write_json(D/'maintenance-update.json',{'files':changed,'formal_content':369,'navigation':7})
print('4 maintenance files updated')
