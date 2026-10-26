from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'research/seed-prover-companion-v1/candidates'
mapping={'seed-formal-math.md':'models/seed-formal-math.md','seed-prover.md':'papers/seed-prover.md','seed-prover-15.md':'papers/seed-prover-15.md'}
download='''下载[有限证明与搜索预算伴随包](/labs/proof-search/proof-search-v1.zip)，解压后在包目录运行：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
```

包内保留实际输入、独立真值参照和默认运行记录；也可用`python -B verify_saved.py reference-run`直接复核随包结果。README说明坏例、预算配置和中断续作，完整设计覆盖小模型、Lean与多GPU扩展。

'''
for name,relative in mapping.items():
    text=(C/name).read_text('utf-8').replace('<details>','<details class="check-question">')
    if name=='seed-prover.md':
        text=text.replace('推理时多花计算，答案就一定更好吗','同一个模型，多想一会儿能换来什么')
        text=text.replace('## 6. Heavy：','<ProofBudgetLab id="proof-budget" />\n\n## 6. Heavy：')
        text=text.replace('## 11. 六个自检问题',download+'## 11. 六个自检问题')
    elif name=='seed-prover-15.md':
        text=text.replace('## 6. 草图先检查拼装','<ProofDependencyLab id="proof-dependencies" />\n\n## 6. 草图先检查拼装')
        text=text.replace('## 13. 六个自检问题',download+'## 13. 六个自检问题')
    else:
        text=text.replace('## 9. 从CPU到多GPU','可先操作[证明依赖检查](/zh-cn/papers/seed-prover-15#proof-dependencies)，再查看[跨子目标的预算账本](/zh-cn/papers/seed-prover#proof-budget)。一项核证据，另一项核已经发生的成本。\n\n## 9. 从CPU到多GPU')
    dest=R/'docs/zh-cn'/relative
    with dest.open('x',encoding='utf-8',newline='\n') as f:f.write(text)
path=R/'docs/.vitepress/theme/index.js';raw=path.read_bytes();needle=b"    app.component('ColaBlockLab', defineAsyncComponent(() => import('./components/ColaBlockLab.vue')))"
assert raw.count(needle)==1
nl=b'\r\n' if b'\r\n' in raw else b'\n'
extra=nl+b"    app.component('ProofDependencyLab', defineAsyncComponent(() => import('./components/ProofDependencyLab.vue')))"+nl+b"    app.component('ProofBudgetLab', defineAsyncComponent(() => import('./components/ProofBudgetLab.vue')))"
path.write_bytes(raw.replace(needle,needle+extra))
links={
 'docs/zh-cn/course/11-reinforcement/answer-verifiers.md':'若要进一步检查每一步推导如何支持原目标，可接着读[Seed形式数学路线](/zh-cn/models/seed-formal-math)，并操作[证明依赖与缓存检查](/zh-cn/papers/seed-prover-15#proof-dependencies)。Lab63的新独立伴随包保留数值检查器，在另一组有限规则中区分证明、反模型和unknown。',
 'docs/zh-cn/course/11-reinforcement/test-time-compute.md':'把候选选择进一步接到形式证明，可读[Seed-Prover的引理搜索](/zh-cn/papers/seed-prover)，并逐步操作[跨子目标的根预算账本](/zh-cn/papers/seed-prover#proof-budget)。新的有限实验把候选、验证、字符和规则检查分别计数，不把中间引理完成等同于原题完成。'}
for rel,addition in links.items():
    before=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==before
    (R/rel).write_bytes(before+('\n\n'+addition+'\n').encode('utf-8'))
source=R/'research/seed-prover-companion-v1/package-v2/proof-search-v1.zip'
dest=R/'docs/public/labs/proof-search/proof-search-v1.zip';dest.parent.mkdir(parents=True,exist_ok=True)
with dest.open('xb') as f:f.write(source.read_bytes())
assert hashlib.sha256(dest.read_bytes()).hexdigest()=='0d6642338a6c253463b7aaebd3832108253826cecb6bd04e539b6aab19e0a642'
with (D/'integration.json').open('x',encoding='utf-8') as f:json.dump({'new_pages':list(mapping.values()),'modified_existing':list(links),
 'components':['ProofDependencyLab','ProofBudgetLab'],'download_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'new_reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
print('Integrated three pages, two components, two course backlinks and canonical download.')
