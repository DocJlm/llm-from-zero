from pathlib import Path
import json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sources=[{'title':'Seed-OSS官方README与模型卡','url':'https://github.com/ByteDance-Seed/seed-oss/tree/98e12be7c784c46ea98a4f816babb09965899ae0','version':'固定2025-09-15提交；README/模型卡/许可与采用推理示例已读'},
 {'title':'Seed-OSS-36B-Instruct配置与模板','url':'https://huggingface.co/ByteDance-Seed/Seed-OSS-36B-Instruct/tree/497f1dca95ebdec98e41d517b9f060ee753c902f','version':'固定HF版本；配置、模板、词表标记与索引核查，未下载上游权重'},
 {'title':'Transformers v4.57.3 SeedOss实现','url':'https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/seed_oss/modeling_seed_oss.py','version':'采用因果语言模型路径；分类尾部与modular实现不计通读'}]
ids=['model-seed-oss','paper-seed-oss','lab-two-counter']
def pre(id,title,link):return {'id':id,'title':title,'link':link}
for kind,slug,title,desc,order in [('model','seed-oss','Seed-OSS：隐藏宽度、思考预算与输出上限','用固定配置、模板和真实小模型证据，区分查询形状、思考声明与执行上限。',155),('paper','seed-oss','Seed-OSS原始资料带读：从模型卡走到生成入口','逐层核对README、配置、权重索引、聊天模板和生成代码；本篇不是技术论文带读。',171),('lab','two-counter','双计数器实验：预算到了，答案还没写完','原创有限状态任务，独立评分、真实短训练、预算控制、恢复成本与CPU至多GPU设计。',172)]:
 id=kind+'-'+slug
 meta={'id':id,'title':title,'description':desc,'kind':kind,'part':'Seed与推理训练','order':order,'sourceChecked':'2026-10-26','prerequisites':[pre('course-causal-attention','因果注意力','/zh-cn/course/06-transformer/causal-attention')] if kind=='model' else [pre('model-seed-oss','Seed-OSS模型专题','/zh-cn/models/seed-oss')], 'related':[x for x in ids if x!=id]+['model-seed-thinking','course-inference-kv-cache','course-inference-prefill-decode'],'sources':sources}
 if kind=='model':meta.update(family='Seed',versions=['Seed-OSS-36B-Base','Seed-OSS-36B-Base-woSyn','Seed-OSS-36B-Instruct'])
 if kind=='lab':meta.update(code='labs/158-two-counter/README.md',hardware='CPU小规模数据/训练/恢复/推理已检查；完整CPU三seed、单GPU与DDP为设计')
 if kind=='lab':body=(D/'lab-body.md').read_text(encoding='utf8')
 else:
  candidate=R/'research/seed-oss-primary-v1/candidates'/f'{kind}-seed-oss.md'
  body=candidate.read_text(encoding='utf8').split('---',2)[2].lstrip()
  body=body.replace('(../experiment-design.md)','(/zh-cn/labs/two-counter)').replace('(paper-seed-oss.md)','(/zh-cn/papers/seed-oss)').replace('(model-seed-oss.md)','(/zh-cn/models/seed-oss)')
  body=body.replace('原创实验设计','原创双计数器实验').replace('双计数器实验设计','双计数器实验')
  if kind=='model':body=body.replace('## 4. 512K上下文要付哪一笔内存','<SeedOssShapeLab />\n\n## 4. 512K上下文要付哪一笔内存')
  else:body=body.replace('## 8. 阅读检查','可继续在[实验页的逐token交互](/zh-cn/labs/two-counter#_2-同一份输出-要记三本账)区分预填、生成、强制，以及只存在于模型文本中的自报。实验页同时保留真实短模型各条件0/16的结果。\n\n## 8. 阅读检查')
 path=R/'docs/zh-cn'/('models' if kind=='model' else 'papers' if kind=='paper' else 'labs')/(slug+'.md')
 path.write_text('---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+body,encoding='utf8',newline='\n')
for rel,related in [('docs/zh-cn/models/seed-thinking.md',['model-seed-oss']),('docs/zh-cn/course/06-transformer/causal-attention.md',['model-seed-oss']),('docs/zh-cn/course/09-modern-architectures/rotary-and-long-context.md',['model-seed-oss']),('docs/zh-cn/course/13-inference-deployment/kv-cache.md',['model-seed-oss','lab-two-counter']),('docs/zh-cn/course/13-inference-deployment/prefill-and-decode.md',['paper-seed-oss','lab-two-counter'])]:
 p=R/rel;s=(D/'before'/rel).read_bytes().decode('utf8');m=re.search(r'"related": \[(.*?)\]',s,re.S)
 if m:
  old=m.group(1);nl='\r\n' if '\r\n' in old else '\n';indent=re.search(r'\n( +)"',old).group(1)
  insert=old.rstrip()+','+nl+(','+nl).join(indent+json.dumps(v) for v in related)+nl+'  '
  s=s[:m.start(1)]+insert+s[m.end(1):]
 else:
  m=re.search(r'^related:\r?\n(?:  - [^\n]*\n)+',s,re.M);assert m
  nl='\r\n' if '\r\n' in m.group() else '\n'
  s=s[:m.end()]+''.join('  - '+v+nl for v in related)+s[m.end():]
 p.write_bytes(s.encode('utf8'))
p=R/'docs/.vitepress/theme/index.js';s=(D/'before/docs/.vitepress/theme/index.js').read_bytes().decode();marker="    app.component('OneParameterLab', OneParameterLab)";assert s.count(marker)==1
nl='\r\n' if '\r\n' in s else '\n';s=s.replace(marker,nl.join("    app.component('"+x+"', defineAsyncComponent(() => import('./components/"+x+".vue')))" for x in ['SeedOssShapeLab','SeedOssBudgetLab','SeedOssRecoveryLab'])+nl+marker);p.write_bytes(s.encode())
print('three pages, three components, five backlinks integrated')
