from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1]
links={
'docs/zh-cn/models/mistral-small-models.md':'''\n\n## 延伸：通用模型的几份资源账

[Mistral通用路线](/zh-cn/models/mistral-general-models)接着区分Small2409到Small4、Medium3/3.1到3.5、Large早期到Large4披露。Small4的名字不保证总参数小，稀疏专家与低秩缓存分别改变计算分支和历史状态。[原文带读](/zh-cn/papers/mistral-general)追踪路由、图像标记和EAGLE；[修订单实验](/zh-cn/labs/revision-ledger)将门店计数扩展为版本、撤销和引用的判断。\n''',
'docs/zh-cn/course/13-inference-deployment/kv-cache.md':'''\n\n## 延伸：沿缓存写入位置核对低秩状态

[Mistral通用资源交互](/zh-cn/models/mistral-general-models#mistral-resource)分开计算目标与辅助draft的逻辑KV。Small4所读路径保存每层320元素，展开K/V却有8192元素；持久缓存与计算临时量不能混为一笔。[采用实现带读](/zh-cn/papers/mistral-general)解释保存位置与RoPE布局，[修订单实验](/zh-cn/labs/revision-ledger)则设计相同小批整段/增量logits校验，再比较128与48元素的原创小模型缓存。\n''',
'docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md':'''\n\n## 延伸：组内最高单项不一定决定入选组

[Mistral通用原文带读](/zh-cn/papers/mistral-general)用(0.40,0.01)与(0.30,0.29)说明按组内top2之和选组为何得到第二组，并单独加回共享分支。[修订单实验](/zh-cn/labs/revision-ledger)给出8路专家、top2、1共享的单卡设计，把全库443392参数和单token所涉148480参数分开；尚未训练，不预先把某个分支叫作“撤销专家”。\n'''}
for rel,addition in links.items():
 old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;(R/rel).write_bytes(old+addition.encode())
source=R/'research/revision-ledger-cpu-v1/package-v1/revision-ledger-v1.zip';dest=R/'docs/public/labs/revision-ledger/revision-ledger-v1.zip';dest.parent.mkdir(parents=True)
with dest.open('xb') as f:f.write(source.read_bytes())
sha=hashlib.sha256(dest.read_bytes()).hexdigest();assert sha=='d4cf2e4c8230cc9e3700a8f151becbe96e63ea8daf31ab13592e2ebf2864ff93'
with (D/'integration.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'append_only':list(links),'archive_bytes':dest.stat().st_size,'archive_sha256':sha,'theme_index_changed':False,'new_reading_credit':0,'production_browser_acceptance':False},f,ensure_ascii=False,indent=2);f.write('\n')
print('Integrated three append-only connections and unchanged CPU archive')
