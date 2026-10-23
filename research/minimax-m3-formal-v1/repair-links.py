from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=D/'integrate.py';old=p.read_bytes();(D/'integration-history.json').write_text(json.dumps({'initial_integrate':'partialwrite thenAssertionError course/06-transformer/causal-attention.md','reason':'Existing course uses unnumbered headings,not the assumed ##8 marker','original_integrate_sha256':hashlib.sha256(old).hexdigest(),'catalog_after_partial_write':'308articles7navigation,exit0','retained_outputs':'threepages,37assets,theme andfirstfour backlinkedpages','repair':'Onlythree remainingbacklinks inserted at observedexerciseheadings;no fullscript rerun'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
entries=[('course/06-transformer/causal-attention.md','\n## 练习','进一步看[MSA带读](/zh-cn/papers/minimax-msa)与[Lab140](/zh-cn/labs/sparse-blocks)：选历史块之前也要遮住未来，当前块仍须遵守token级因果性。'),
 ('course/12-training-systems/flash-attention.md','\n## 12. 练习与详解','[MSA带读](/zh-cn/papers/minimax-msa#lse-combine)把LSE合并用于稀疏选块；[Lab140](/zh-cn/labs/sparse-blocks)检查局部输出直接平均为什么会错。'),
 ('labs/workflow-selection.md','\n## 8.','接着做[Lab140](/zh-cn/labs/sparse-blocks)，把“保留哪些历史消息”推进到“访问哪些KV块”，同时检查索引器梯度与恢复阶段。')]
for rel,marker,note in entries:
    p=R/'docs/zh-cn'/rel;s=p.read_text(encoding='utf8');assert s.count(marker)==1 and note not in s;p.write_text(s.replace(marker,'\n'+note+'\n'+marker,1),encoding='utf8',newline='\n')
print('repairedthree backlinks;preservedpartialintegration history')
