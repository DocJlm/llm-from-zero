from pathlib import Path
import json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sources=[{'title':'Seed1.6中文技术介绍','url':'https://seed.bytedance.com/zh/blog/seed1-6-%E7%B3%BB%E5%88%97%E6%A8%A1%E5%9E%8B%E6%8A%80%E6%9C%AF%E4%BB%8B%E7%BB%8D','version':'2025-06-25文章；中英正文与不同图表已对照，视为同一作品'},
 {'title':'Seed1.8模型卡','url':'https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/research/Seed-1.8-Modelcard.pdf','version':'固定SHA79bcbf9c开头版本；48页文字/23页原图已读，模型卡不是完整训练配方'},
 {'title':'Seed1.8发布说明','url':'https://seed.bytedance.com/en/blog/official-release-of-seed1-8-a-generalized-agentic-model','version':'2025-12-18发布文章正文已读，嵌入图片未另计阅读'}]
newids=['model-seed-adaptive','paper-seed-adaptive','lab-belief-query']
entries=[('model','seed-adaptive','Seed1.6与1.8：何时多想，何时去查','分清计算预算、信息来源与任务完成，从版本材料走到原创可核验实验。',156),
 ('paper','seed-adaptive','Seed1.6与1.8资料带读：把预算、工具和验收放回原位置','对照技术文章、模型卡图表与案例附录，保留版本、单位和完成范围。',172),
 ('lab','belief-query','信息查询实验：猜对了，为什么还不算有依据','原创5632题、解析查询、独立世界枚举评分及CPU至多GPU完整设计。',173)]
for kind,slug,title,desc,order in entries:
    id=kind+'-'+slug
    meta={'id':id,'title':title,'description':desc,'kind':kind,'part':'Seed与推理训练','order':order,'sourceChecked':'2026-10-26',
          'prerequisites':[{'id':'model-seed-oss','title':'Seed-OSS预算与输出上限','link':'/zh-cn/models/seed-oss'}]if kind=='model'else[{'id':'model-seed-adaptive','title':'Seed1.6与1.8专题','link':'/zh-cn/models/seed-adaptive'}],
          'related':[x for x in newids if x!=id]+['model-seed-oss','course-limited-tools','course-writing-research-reports'],'sources':sources}
    if kind=='model':meta.update(family='Seed',versions=['Seed1.6-Thinking','Seed1.6-AdaptiveCoT','Seed1.8'])
    if kind=='paper':meta['sources']=sources+[{'title':'LiveCodeBench Pro v1','url':'https://arxiv.org/html/2506.11928v1#S7.SS2','version':'仅元信息/摘要/表头及7.2指标定义选段，不计全文阅读'}]
    if kind=='lab':
        meta.update(code='labs/159-belief-query/README.md',hardware='标准库CPU解析参照已检查；神经/SFT/RL、持久恢复与CPU至多GPU为完整设计')
        body=(D/'lab-body.md').read_text(encoding='utf8')
    else:
        body=(R/'research/seed-modern-primary-v1/candidates'/f'{kind}-seed-adaptive-agent.md').read_text(encoding='utf8').split('---',2)[2].lstrip()
        body=body.replace('(paper-seed-adaptive-agent.md)','(/zh-cn/papers/seed-adaptive)').replace('(model-seed-adaptive-agent.md)','(/zh-cn/models/seed-adaptive)').replace('(../experiment-design.md)','(/zh-cn/labs/belief-query)').replace('原创实验设计','原创盒子实验')
        if kind=='model':body=body.replace('## 5. 工具带来新观察，也带来新成本','<SeedAdaptiveChoiceLab />\n\n## 5. 工具带来新观察，也带来新成本')
        else:body=body.replace('## 8. 阅读检查','<div id="belief-workbench"></div>\n\n<SeedBeliefEvidenceLab />\n\n上面的三盒子交互只显示可见区间对应的可能世界。完整5632题、查询收费与预算截断在[信息查询实验](/zh-cn/labs/belief-query)中独立复查。\n\n## 8. 阅读检查')
    path=R/'docs/zh-cn'/('models'if kind=='model'else'papers'if kind=='paper'else'labs')/(slug+'.md')
    with path.open('x',encoding='utf8',newline='\n')as f:f.write('---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+body)
old=[('docs/zh-cn/models/seed-oss.md',['model-seed-adaptive','lab-belief-query']),
 ('docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md',['model-seed-adaptive']),
 ('docs/zh-cn/course/11-reinforcement/reasoning-model-pipeline.md',['model-seed-adaptive']),
 ('docs/zh-cn/course/15-applications/limited-tools.md',['paper-seed-adaptive','lab-belief-query']),
 ('docs/zh-cn/course/17-independent-research/writing-research-reports.md',['paper-seed-adaptive'])]
for rel,related in old:
    p=R/rel;s=(D/'before'/rel).read_bytes().decode('utf8');m=re.search(r'"related": \[(.*?)\]',s,re.S)
    if m:
        prior=m.group(1);nl='\r\n'if'\r\n'in prior else'\n';indent=re.search(r'\n( +)"',prior).group(1)
        insert=prior.rstrip()+','+nl+(','+nl).join(indent+json.dumps(v)for v in related)+nl+'  ';s=s[:m.start(1)]+insert+s[m.end(1):]
    else:
        m=re.search(r'^related:\r?\n(?:  - [^\n]*\n)+',s,re.M);assert m,rel;nl='\r\n'if'\r\n'in m.group()else'\n'
        s=s[:m.end()]+''.join('  - '+v+nl for v in related)+s[m.end():]
    p.write_bytes(s.encode('utf8'))
p=R/'docs/.vitepress/theme/index.js';s=(D/'before/docs/.vitepress/theme/index.js').read_bytes().decode();marker="    app.component('OneParameterLab', OneParameterLab)";assert s.count(marker)==1
nl='\r\n'if'\r\n'in s else'\n';s=s.replace(marker,nl.join("    app.component('"+x+"', defineAsyncComponent(() => import('./components/"+x+".vue')))"for x in ['SeedAdaptiveChoiceLab','SeedBeliefEvidenceLab','SeedBeliefBudgetLab'])+nl+marker);p.write_bytes(s.encode())
print('3 pages, 3 components, 5 old pages with 7 related links')
