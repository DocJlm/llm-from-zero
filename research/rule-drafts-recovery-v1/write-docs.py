from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts'
def replace(path,old,new):
 s=path.read_text(encoding='utf8');assert s.count(old)==1,(path,old);path.write_text(s.replace(old,new),encoding='utf8',newline='\n')
replace(L/'README.md','运行阶段的真实读隔离还要在后续训练/生成实现中验证。','训练、生成的真实子进程读隔离见第7节；评分才读取独立答案文件。')
replace(L/'README.md','完整生成还需把候选、已提交长度、RNG与这些缓存一起保存，当前不声称已完成这部分。','完整生成将候选、已提交长度、每请求RNG与这些缓存一起保存，并在恢复时重放核对实际KV和待核候选。')
replace(L/'README.md','核心包不含训练权重、依赖或上游快照。完整三seed学习、单至八GPU、训练/推测恢复、独立评分与整书页面仍按计划接续。','完整便携包不含训练权重、依赖或上游快照；按下面命令重建自己的检查点。完整三seed学习、单至八GPU仍为设计，正式整书页面另行集成。')
with (L/'README.md').open('a',encoding='utf8',newline='\n') as f:f.write('''

## 5. 先恢复一次短训练

下面明确只训练6步，每步2道题、每题三模式共6样本。第3和6步验证前2题共6样本。这是计算与恢复诊断；完整学习计划见[training-design.md](training-design.md)，不要把6步损失下降解释成已经学会规则。

```bash
python train.py --data my-data --out my-full --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2
python train.py --data my-data --out my-paused --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2 --stop-after 2
python train.py --data my-data --out my-resumed --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2 --resume my-paused/checkpoint.pt
```

训练检查点保存主模型与MTP、Adam两组参数和逐参数步数、所有RNG、采样游标、恒定学习率计划和验证历史。先检查身份、形状、有限值、非负二阶矩和实际步数，再恢复。连续6步与2+4的完整payload摘要相同，两个分段的日志拼接也完全相同。容器文件可能因存储排列等因素有不同SHA，不能据此否认张量与元数据相同。

当前CLI执行CPU单进程参考路径；`WORLD_SIZE`不是1会拒绝。PyTorch与NumPy版本参与恢复身份，不能把换版本后的近似数值相同叫作本次逐位恢复。张量以`weights_only=True`读取；摘要用于发现损坏，不提供对恶意制作者的认证。

## 6. 主模型怎样核对草稿

每轮先由目标模型抽取一个锚词元，再用同一个MTP块递推提出1或2个后续候选。目标模型一次核验锚与候选：greedy遇到首个不匹配时保留已接受前缀并更正；随机采样以`min(1,p/q)`接受，拒绝时从归一化的`max(p-q,0)`抽取替代。全部接受且仍有预算时再抽一个目标词元。EOS与剩余预算会提前结束这一轮。

目标KV裁回已接受前缀，替代或额外词元随后追加。为了明确表示所有权，本参考实现丢弃递推候选分支，再用已提交词元和真实主表示刷新MTP缓存；它有额外开销。词表只屏蔽PAD，所有其他字节与结构ID均可生成，没有语法约束或标准答案修补。非法输出的原始ID仍保存，显示时的UTF-8替代字符不会被评分器当作原始输出。

```bash
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-base --limit 6 --max-new 256 --depth 0
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-single --limit 6 --max-new 256 --depth 1
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-double --limit 6 --max-new 256 --depth 2
python evaluate.py --data my-data --samples my-double/samples.json --out my-score --limit 6
```

六题恰好覆盖同一测试世界的六类问题，每题三模式。三种路径固定同一目标检查点和256词元上限，原始结果在`generate-greedy-*-v1`，独立评分在`score-greedy-*-v1`。这些是单世界的短训练诊断，不估计泛化或统计显著性。`timings.json`包含参考CPU组件时间，含缓存验证开销；三个完整生成对照有并行执行，不能把它们的耗时比解释成独占硬件加速比或首词元延迟。

随机恢复用较短的8词元预算，以便逐字段核对。每请求随机流由seed和请求ID派生，调换请求顺序保持各自完整状态。第一份候选尚未核验、已有一个请求完成而下一份候选待核、以及提交后的ready阶段都分别恢复。待核检查点包含候选分布、候选KV、提案前与提案后RNG；恢复重放后仍使用保存的原始状态，避免把验证重算的舍入误差带入后续轨迹。

```bash
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-random --limit 1 --max-new 8 --depth 2 --temperature 0.9
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-pending --limit 1 --max-new 8 --depth 2 --temperature 0.9 --pause-on-pending-after 8
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-continued --limit 1 --max-new 8 --depth 2 --temperature 0.9 --resume my-pending/generation.pt
```

先等上一条命令实际退出再启动依赖它的下一条。`--pause-on-pending-after 8`按已提交词元总数设门槛，不保证任意模型恰在一个请求完成时暂停；本次固定检查点确实停在该边界。`--stop-after-operations 2`则可重现本次已提交边界。样本文件保留完成状态，尚未完成的请求不会被评分器漏掉。

## 7. 哪些证据支持哪些结论

`boundaries-v1/results.json`记录26个训练和27个生成坏状态拒绝，含重新计算摘要后的KV或隐藏状态篡改；`probability-v1/results.json`以精确分数枚举32个条件树及86项真实接受/残差函数检查。精确枚举证明指定算法小域内的分布等价，不等于神经模型学会题目，也不是有限随机数生成器的性能测量。

`isolation-v2`在实际训练和生成子进程安装Python文件读取审计：先主动探测全部受保护文件，再运行CLI，执行期受保护访问为0。训练禁读答案、世界与公开题面；生成禁读答案、世界与训练/验证样本。该证据限定于被运行的路径，不是操作系统沙箱。v1的两个子进程也实际完成，但检查脚本重复写独占汇总文件而失败；原件与失败日志保留，v2使用各自结果文件。

`scoring-controls-v1`用独立解释器构造正确输出，仅验证评分器；这些人工控制不混入模型结果。评分重新解析原始ID，忽略样本里缓存的解析结论，分别统计格式、答案、证书与联合正确。错证书可保留正确答案，缺失和未完成请求都留在原分母。已有目录拒覆盖，重新运行请选择新名字。

检查入口还有`check-boundaries.py`、`check-generation.py`、`check-isolation.py`、`check-scoring.py`和`check-probability.py`，用`--help`查看输入路径。运行证据随包提供，二进制检查点本地保存并排除提交。完整三seed、辅助损失消融、证书上下文消融与多GPU属于完整设计，尚未运行。
''')
replace(L/'training-design.md','> 完整实施设计。Lab148原创数据、协议、四主层/单MTP与核心CPU检查已完成，主312832加MTP82800共395632参数；尚无训练、完整生成恢复或性能结果。完整流程按下列计划接续，不把核心通过当实验全验收。','> 完整实施设计。原创395632参数模型已接CPU训练、完整检查点、单/双候选生成、恢复与独立评分。已执行6步短诊断及恢复检查；三seed1000步、消融与多GPU仍是未执行设计。已执行范围以README和运行证据为准，短诊断不代表学习效果。')
replace(L/'training-design.md','通过真实子进程读审计先主动触发一次拒绝，再运行实际路径','通过真实子进程读审计先对每个受保护文件主动触发拒绝，再运行实际路径')
replace(L/'SOURCES.md','完整训练与推测恢复尚未实现，不以核心包替代完整实验交付。','训练、完整推测生成/恢复与独立评分已在recovery-v1接入；旧core包保留，当前完整便携交付另有版本，不能混用结果身份。')
with (L/'SOURCES.md').open('a',encoding='utf8',newline='\n') as f:f.write('''

新增checkpoint/training/generation/sampling/scoring及检查脚本为本书原创，沿用Lab147的恢复、读审计和失败分母思路，随机接受推导沿用Lab78。没有导入上游服务或原生训练框架。Lab148明确采用目标锚、单辅助层递推、目标核验后教师缓存刷新、只屏蔽PAD和每请求RNG；不是对vLLM吞吐或Hy3完整MTP实现的复现。原文阅读范围仍以前期台账为准，本批未增加论文或Datawhale通读信用。

本书原创内容沿用仓库CC BY-NC-SA 4.0许可；上游链接的Apache-2.0来源保持原版权归属。本包不含依赖、上游快照或权重。CPU诊断输出是真实运行，scoring-controls中的正确输出明确是人工评分控制，不是训练成果。
''')
p=L/'source-contracts.json';x=json.loads(p.read_bytes());x['implementation']='original-rule-drafts148-recovery-v1';x['status']='CPU training/speculative generation/recovery/scoring implemented; full learning and GPU remain designs';x['differences']+=['Target anchor then one/two recursively reused MTP proposals; verified-prefix teacher cache refresh overhead','Only PAD masked, no grammar or gold-answer constrained sampling','Per-request CPU RNG; pending proposal states replayed before exact saved-state continuation'];p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
replace(D/'model-candidate.md','原创Lab148核心已实现，训练与完整推测恢复/评分待续。','原创Lab148已接短训练、完整推测恢复和独立评分，完整学习与GPU仍是设计。')
replace(D/'model-candidate.md','仍没有训练质量或加速结论；完整训练与推测恢复另行接续。','6步与2+4恢复状态相同，单/双候选完整流程已接；短训练未学会协议，没有学习质量或加速结论。')
replace(D/'paper-candidate.md','训练与完整恢复仍未完成。','6步短训练、目标/单/双候选生成、待核候选恢复和独立评分已接，完整三seed学习仍待按设计执行。')
(D/'experiment-design.md').write_bytes((L/'training-design.md').read_bytes())
(D/'adoption-next.md').write_text('''# Lab148 CPU流程完成后，接Hy3正式页

1. 汇合本批训练6与2+4、目标/单双候选完整256预算、随机待核与已提交恢复、读隔离、独立评分、完整包外证据；验收限计算流程与有限CPU诊断，不能把0正确输出写成学会规则。
2. 接Hy3模型、原文带读、Lab148三正式页及交互/下载。采用本批候选和完整便携包，保留原文未知、版本差异与实验实际范围。
3. 正式集成后检查导航、全文搜索、互链、公式、练习、复制、移动端、明暗/大字号、进度和书签，完成本地构建与页面验收。
4. HY2原文缺口、Hy4、混元多模态及其他家族、Datawhale逐篇阅读和整书验收继续，不把一个Lab或家族局部作为整书完成。

持续提交到原私有仓库；完整首版验收后才公开与上线Pages。既有旧音频B试听与1503–1514审阅不扩大到新内容。无默认云GPU、依赖安装、模型API或新代理。Goal active。
''',encoding='utf8',newline='\n')
print({'updated_lab_docs':4,'updated_candidates':4,'runtime_modules_changed':0})
