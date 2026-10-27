from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
links={
 'docs/zh-cn/course/06-transformer/causal-attention.md':'\n\n## 延伸：只让一段历史进入注意力\n\n[Mistral7B带读](/zh-cn/papers/mistral-7b)把本章的因果mask改成局部窗口，再逐层推导可达范围。用[窗口与槽位交互](/zh-cn/papers/mistral-7b#mistral-window)观察直接读取与间接传递的区别，接着在[抽屉标签实验](/zh-cn/labs/label-window)构造窗口之外的反事实。\n',
 'docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md':'\n\n## 延伸：对照早期Mixtral的输出门\n\n[Mixtral带读](/zh-cn/papers/mixtral)把八选二权重、共享模块、驻留参数与激活参数逐项算开。[Top2交互](/zh-cn/papers/mixtral#mistral-router)可以直接比较漏掉归一的输出，再用[抽屉标签实验](/zh-cn/labs/label-window)设计dense容量与稀疏专家对照。\n',
 'docs/zh-cn/course/13-inference-deployment/kv-cache.md':'\n\n## 延伸：循环槽位不能代替绝对位置\n\n[Mistral7B带读](/zh-cn/papers/mistral-7b)用容量3的cache追踪绝对位置6/4/5，并解释分块prefill为什么要先使用旧KV再写当前块尾部。[抽屉标签实验](/zh-cn/labs/label-window)提供自足CPU算例，对照完整、逐token与分块计算。\n'}
for rel,addition in links.items():
 old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
 (R/rel).write_bytes(old+addition.encode())
source=R/'research/label-window-cpu-v1/package-v1/label-window-v1.zip'
dest=R/'docs/public/labs/label-window/label-window-v1.zip';dest.parent.mkdir(parents=True)
with dest.open('xb') as f:f.write(source.read_bytes())
assert hashlib.sha256(dest.read_bytes()).hexdigest()=='646fa822b817542a14266069b3506786fcd9ec727421751556fdb0a45057d9df'
with (D/'integration.json').open('x',encoding='utf8') as f:json.dump({'append_only':list(links),'archive_bytes':dest.stat().st_size,'archive_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'theme_index_changed':False,'new_reading_credit':0},f,indent=2);f.write('\n')
print('Integrated 3 append-only links and unchanged CPU archive')
