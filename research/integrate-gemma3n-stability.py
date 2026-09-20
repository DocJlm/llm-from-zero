"""Copy reviewed manuscripts; keep author-frozen artifacts unchanged."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
READING=ROOT/'research/reading'
for name,key in [('gemma3n-topic-freeze.json','files'),('pretraining-stability-delivery-sha.json','files')]:
    manifest=json.loads((READING/name).read_text(encoding='utf-8'))
    for item in manifest[key]:
        p=ROOT/item['path']
        assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256'],item['path']

mapping={
 'gemma3n-topic-drafts/model.md':'models/gemma-3n.md',
 'gemma3n-topic-drafts/paper.md':'papers/gemma-3n.md',
 'gemma3n-topic-drafts/lab.md':'labs/gemma-3n.md',
 'pretraining-stability-drafts/training-stability.md':'course/08-data-pretraining/training-stability.md',
 'pretraining-stability-drafts/continued-pretraining.md':'course/08-data-pretraining/continued-pretraining.md',
}
for source,target in mapping.items():
    content=(READING/source).read_text(encoding='utf-8')
    content=content.replace('；本单元不是一份不存在于已核资料中的“Gemma 3n独立技术报告”','')
    content=content.replace('若给所有六个query的都只有位置4、5','若所有六个query都只能读取位置4、5的K/V')
    if target.endswith('training-stability.md'):
        anchor='## 损失尖峰和数值失效要分开处理'
        content=content.replace(anchor,'![两种学习率的实际相对参数更新，纵轴为对数刻度](/images/training/stability-updates.svg)\n\n图中逐点画出 float64 两组的相对参数更新，纵轴使用对数刻度，以便同时看清两个量级。它记录参数移动，不是能力得分；两组第1步的损失与梯度相同，后续轨迹已经分开。\n\n'+anchor)
    if target.endswith('continued-pretraining.md'):
        anchor='想看模型究竟学到了什么，还要看生成。'
        content=content.replace(anchor,'![固定新旧开发文档上，只看新域与一半重放的真实NLL曲线](/images/training/continued-pretraining-loss.svg)\n\n每10步评价一次完整开发划分，连线只连接记录点。横轴从共同起点重新计数；两支总目标量相同，但重放分支的新域曝光减半。上图包含旧域的1个UNK目标，下图新域没有UNK目标。\n\n'+anchor)
    destination=ROOT/'docs/zh-cn'/target
    assert not destination.exists(),target
    with destination.open('x',encoding='utf-8',newline='\n') as f:f.write(content)
print('Integrated five reviewed pages; frozen authors retained.')
