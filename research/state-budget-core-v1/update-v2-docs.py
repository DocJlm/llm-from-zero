from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget'
for name in ['README.md','training-design.md','SOURCES.md']:
 p=L/name;text=p.read_text(encoding='utf8').replace('labs/147-state-budget/data-v1','labs/147-state-budget/data-v2')
 if name=='README.md':
  marker='当前完成的是核心实现。';addition='当前采用data-v2与bytes147-v2。补查发现原版缺初始余额范围检查，且错误拒绝合法合计±100；现分别在事件前检查[-50,50]初始值、允许[-100,100]规范答案。五份样本JSONL与原版同字节，变化在验证合同和manifest身份；旧记录与旧核心包保留。\n\n';assert marker in text;text=text.replace(marker,addition+marker,1)
 elif name=='training-design.md':text=text.replace('当前0优化更新，没有解题质量结果；','当前采用data-v2/bytes147-v2，补齐初始值范围和±100合计边界；0优化更新，没有解题质量结果；')
 else:text+='\n数据/协议v2补齐初始余额范围及合法合计±100，保留五份样本JSONL原字节；v1原源和包保留，避免把早期检查通过当作边界完整证明。\n'
 p.write_text(text,encoding='utf8',newline='\n')
p=L/'source-contracts.json';v=json.loads(p.read_bytes());v['selected_sources_reading_field_is_acquisition_time_only']=True;v['actual_reading_scope']='Mamba2 class and minimal SSD fully mapped/read; layernorm reference and interface ranges only; see original project reading/hunyuan-turbos-code-files-v1.jsonl';p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p=D/'check-docs.mjs';s=p.read_text(encoding='utf8').replace('docs-check.json','docs-check-v2.json');p.write_text(s,encoding='utf8',newline='\n')
print('v2 documentation and source-scope metadata updated')
