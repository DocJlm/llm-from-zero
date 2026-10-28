from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
links={
'docs/zh-cn/models/mistral-early.md':'''\n\n## 后续版本：相似名字不保证相同输入与窗口

以下补充核对至2026-10-28。早期7B/Mixtral的机制不能无条件套到后续checkpoint：

| 固定版本 | 需要重新核对的区别 |
| --- | --- |
| 7B Instruct v0.2 | 32K、theta一百万、无滑窗；不沿用v0.1窗口图 |
| 7B v0.3与Instruct v0.3 | 词表32768；v3 tokenizer与相应Instruct工具协议，base不等于聊天模型 |
| Mixtral8x22B v0.1 | 56层、残差6144、48Q/8KV头、每专家FFN16384、完整64K；不是8x7B只换一个名称 |

8x22B固定base词表32000，Instruct为32768，因此两个输入/输出表也不能直接互换。按全部共享参数都计入的激活约定，其规模约141B驻留、39B激活；8×22并不是总参数公式。发布博客的数学基座表还用了maj@8/maj@4，与正文Instruct数值应分开，不能拼成同一评测设置。

这些差异分别来自[7B v0.2固定卡片](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.2/tree/63a8b081895390a26e140280378bc85ec8bce07a)、[7B Instruct v0.3配置](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/tree/c170c708c41dac9275d15a8fff4eca08d52bab71)和[8x22B发布](https://mistral.ai/news/mixtral-8x22b/)。历史API退役不等于公开权重消失；卡片中的安装命令也不能直接当成当前运行保证。

接着读[现代小模型路线](/zh-cn/models/mistral-small-models)，看NeMo如何改变投影与分词、Ministral2410如何混合窗口、Ministral3如何从已有教师剪出学生。对应[论文带读](/zh-cn/papers/ministral3)和[两区门店实验](/zh-cn/labs/shop-count)继续区分结构、恢复训练与实际结果。\n''',
'docs/zh-cn/course/10-finetuning/learning-from-a-teacher.md':'''\n\n## 延伸：教师保持不变，学生的起点逐级缩小

[Ministral3带读](/zh-cn/papers/ministral3)把本章的概率匹配放进剪枝恢复流程：14B、8B、3B的初始化逐级传递，预训练教师仍是原Small3.1。[教师身份交互](/zh-cn/models/mistral-small-models#ministral-cascade)将初始化与软目标画成两条路径；[两区门店实验](/zh-cn/labs/shop-count)进一步设计随机/剪枝初始化与硬/软监督四分支，单独记录前级投入。已有Lab56的前缀与一次更新结果不替代这些新增训练设计。\n''',
'docs/zh-cn/course/13-inference-deployment/kv-cache.md':'''\n\n## 延伸：小权重与长上下文是两份账

[现代Mistral小模型专题](/zh-cn/models/mistral-small-models)对照Ministral2410的9全局/27局部层，以及Ministral3全注意力的26/34/40层。后者在batch1、BF16、256K时仅KV就分别是26/34/40GiB，尚未计权重与临时量。[两区门店实验](/zh-cn/labs/shop-count)把同样的元素账缩到可手算的小模型，并解释图片行结束标记与输入长度怎样占用回答预算。\n'''}
for rel,addition in links.items():
 old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old;(R/rel).write_bytes(old+addition.encode())
source=R/'research/shop-count-cpu-v1/package-v1/shop-count-v1.zip';dest=R/'docs/public/labs/shop-count/shop-count-v1.zip';dest.parent.mkdir(parents=True)
with dest.open('xb') as f:f.write(source.read_bytes())
sha=hashlib.sha256(dest.read_bytes()).hexdigest();assert sha=='a522f09d94d45a477a24978428c234666ce45b5a4d8df53dccf1177410c533d6'
with (D/'integration.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'append_only':list(links),'archive_bytes':dest.stat().st_size,'archive_sha256':sha,'theme_index_changed':False,'new_reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
print('Integrated three append-only connections and unchanged CPU archive')
