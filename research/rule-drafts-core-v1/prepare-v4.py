from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for p in [L/'README.md',L/'training-design.md',D/'experiment-design.md']:
 s=p.read_text(encoding='utf8')
 if p.name=='README.md':s=s.replace('CURRENT、HISTORY、PAIR、EVENT、REVOKED、MISSING分别问','六类任务CURRENT、HISTORY、PAIR、EVENT、REVOKED、MISSING分别问').replace('PAIR可以有一个NA。','PAIR可以有一个NA。MISSING只是分类元数据；模型输入仍用普通CURRENT查询，与存在规则的题目相同，不直接告诉模型答案未知。当前数据版本为data-v2。')
 else:s=s.replace('缺失规则拒答。历史查询','缺失规则拒答。缺失类别只放元数据，输入使用与已知规则相同的CURRENT查询，避免仅凭任务名猜NA。历史查询')
 p.write_text(s,encoding='utf8')
p=L/'SOURCES.md';p.write_text(p.read_text(encoding='utf8')+'\n数据v2移除输入中MISSING任务名，缺失与已知规则统一CURRENT查询；任务类别保留在元数据供分组评分。原v1的512缺失题存在名称捷径，旧源/数据/核心包均保留；当前core-v4包采用data-v2和已修复的MTP计算。\n',encoding='utf8')
p=D/'adoption-next.md';s=p.read_text(encoding='utf8').replace('data-v1、model-v3、targets-v3','data-v2、model-v4、targets-v3').replace('当前源码/原文','数据v2去掉缺失题输入中的MISSING类别捷径（统一CURRENT），v1旧源/包保留。当前源码/原文');p.write_text(s,encoding='utf8')
p=L/'source-contracts.json';v=json.loads(p.read_bytes());v['implementation']='original-rule-drafts148-core-v4';v['data_version']='data-v2-no-missing-label-in-input';v['differences'].append('Missing-rule category metadata never appears as MISSING query kind in model input');p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
with (L/'runtime-source-v4.json').open('x',encoding='utf8') as f:json.dump({'version':'rule-drafts148-core-v4','files':[{'name':p.name,'sha256':sha(p)} for p in sorted(L.glob('*.py'))]},f,indent=2);f.write('\n')
s=(D/'package-v3.py.txt').read_text(encoding='utf8');s=s.replace("['model-v1','model-v2']","['model-v1','model-v2','model-v3','data-v1','data-check-v1','protocol-v1','runtime-source-v3.json']")
s=s.replace('lab148-rule-drafts-core-v3.zip','lab148-rule-drafts-core-v4.zip').replace('package-manifest-v3.json','package-manifest-v4.json').replace('portability-check-v3.json','portability-check-v4.json').replace('portable-v3-','portable-v4-')
s=s.replace("'current_data':'data-v1'","'current_data':'data-v2'").replace("'current_model_check':'model-v3'","'current_model_check':'model-v4'").replace("'data-v1/'","'data-v2/'").replace("L/'data-v1'","L/'data-v2'").replace('data-check-v1/results.json','data-check-v2/results.json').replace('protocol-v1/results.json','protocol-v2/results.json').replace('model-v3/results.json','model-v4/results.json')
(D/'package.py').write_text(s,encoding='utf8');print('Prepared current data-v2 core-v4 package')
