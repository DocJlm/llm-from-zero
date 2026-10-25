# 路线生成器：真正采样一次，再检查它走错在哪里

这部分在原有限图数据上加入一个小Transformer。输入仍只有地图和约束，输出是地点序列。模型不会调用最短路搜索，也不会由评分器替它选择下一步。它只有261003个actor参数；独立critic有260353个参数，估计生成前缀之后还可能拿到多少奖励。

当前完成CPU诊断、三组断点恢复和独立目录推理；新增完整计划/报告、虚拟调度、真实版本队列及分组采样，见[运行与队列说明](QUEUE_GUIDE.md)。完整CPU三seed与GPU/DDP仍为设计，不把12步诊断写成充分训练。

## 输入、动作与两个不同的“结束”

编码器用事先声明的82个符号：结构标签、A–J与预算1–64。两层编码器、两层解码器、宽度64、4个头、前馈256，dropout为0。输入上限256，实际完整数据最长122个符号；动作上限64，当前数据最大预算18。ID和隐藏答案、最短长度、同构族hash不进入编码器。

解码器从BOS开始。每一步在本题出现的节点加STOP中选择；它不知道哪些边合法、哪件货已取，不能用这些条件把错误动作提前遮掉。输出是**一份完整路线建议**，在STOP或题目预算结束后评分。

这与有限环境立即拒绝非法行走的接口有区别：`finite_routes.transition`可以在第一条非法边停止执行，神经生成器仍可能继续写一条已经错误的建议。两种奖励条件使用相同的生成规则，因此对比只改变奖励。非法建议最终都无法通过完整规则；早停环境与完整生成的采样成本不能直接相等。这一澄清见AMENDMENTS_02。

## SFT怎样知道该提高哪个动作的概率

训练目标来自训练划分的合法参考路线。解码器第一个输入是BOS，目标是第一个地点；以后输入已给出的前缀，预测后一个动作。上三角布尔mask阻止当前位置看未来目标，padding不进入损失，STOP进入损失。

同一批次的所有有效目标token合起来作为分母。例如一条5动作、一条8动作，分母是13；把小批损失分别除以5和8再取平均，会变成另一种响应加权方式。实际检查已将完整批梯度和分小批累计梯度比较，并另改未来token、补padding检查输出依赖。

## PPO保留的是哪一版概率

两组PPO都从同一份SFT验证选点权重出发。critic复制该actor的编码/解码骨干，用独立零值头替换动作头；它不是从外部奖励模型初始化。先固定actor采样，做2次诊断value warmup，只更新critic。

每批4条真实采样路线记录输入身份、动作、每一步旧logprob、旧value、策略版本与参数hash。奖励仅放在最后一步：完整奖励检查全部规则，漏检奖励只检查格式、预算和终点。critic用γ=1的Monte Carlo目标；policy用λ=.95的GAE，优势不白化。两个网络独立更新，没有共享参数，也没有参考模型KL项。

同一批路线使用两次更新。第一遍的行为概率来自更新前actor；第二遍仍用相同旧概率和轨迹，不能偷偷重算“旧”概率。PPO最小化负的裁剪目标，默认下/上界为.8/1.2；value为半平方误差，权重.5；熵项权重.01；正例NLL默认0、作为独立消融。无正例时NLL为0且记录正例token数。

PPO的“12步”是12次actor更新和12次critic策略阶段更新，来自6批新采样；另外有2次critic warmup。第5步刚完成第三批的第一遍，第6步应继续该批第二遍，因此5+7恢复必须保存待用轨迹及其遍数。仅恢复权重还不够。

这里的学习率、分母、value头和短序列设置是教学设计。VAPO原文配置与这套实验有区别，不称完整Seed/VAPO复现。21份完整CPU计划配置逐项预注册，含每seed的SFT及baseline/漏检奖励/长度GAE/响应均值/更高裁剪/正例NLL六种PPO；不把同时改变多项的方法当单因素消融。

## 实际运行与恢复

从本目录运行，使用已安装PyTorch与NumPy的Python环境；本批实际环境版本在训练contract中。输出目录首次必须不存在：

```powershell
python -B neural_train_cli.py --config configs/diagnostic-sft.json --out runs/my-sft --until 5
python -B neural_train_cli.py --config configs/diagnostic-sft.json --out runs/my-sft --until 12 --resume
python -B neural_train_cli.py --config configs/diagnostic-ppo-exact.json --out runs/my-ppo --until 5 --initial runs/my-sft/model.pt
python -B neural_train_cli.py --config configs/diagnostic-ppo-exact.json --out runs/my-ppo --until 12 --resume --initial runs/my-sft/model.pt
python -B neural_infer.py --model runs/my-ppo/model.pt --inputs data-v1/diagnostic/test/inputs.jsonl --out results/my-ppo
python -B score_cli.py --inputs data-v1/diagnostic/test/inputs.jsonl --responses results/my-ppo/responses.jsonl --out results/my-ppo-score.json
```

总预算始终在配置中是12，`--until 5`只是提前停点。检查点保存actor/critic、两个AdamW、下一学习率步、Python和Torch RNG、独立采样/洗牌RNG、游标、历史、全部已提交rollout、待用rollout、验证结果及最优权重；配置、源码、训练/验证数据和初始化文件都有hash约束。最佳点只看验证完整成功率，再以验证NLL破平局。

最新有效运行在`runs/core-v3`。SFT的353个、两组PPO各633个张量叶，以及全部非张量状态，连续12与新进程5+7逐项完全一致。完成后在另一目录复开三组检查点，0新推理/更新；12类修改过的检查点拒绝恢复。CPU FP32同运行时的结果不自动扩展为跨设备或跨版本逐位保证。

Windows写入先保存完整临时文件，再原子替换。对系统错误5/32/33最多尝试12次，期间等待总量有上界；不会截断已提交检查点，也不更改系统权限。两次早期失败和已写完整的临时状态保留在core-v1/v2及研究记录，不能当成成功运行删掉。当前代码只支持CPU，GPU/DDP需要按原设计补设备/RNG/归约实现。

## 这次结果能说明什么

| 条件 | 验证成功 | 测试8＋长度OOD4＋规模OOD4 |
| --- | --- | --- |
| SFT 12步 | 0/8 | 0/16 |
| 完整奖励PPO 12步 | 0/8 | 0/16 |
| 漏检奖励PPO 12步 | 0/8 | 0/16 |

三组都不能作为路线规划能力已形成的证据。两组PPO每次完整运行实际采样32条（包含8条warmup），各生成181个动作；完整奖励组32条均奖励0，漏检奖励组有2条得1，但这2条独立检查均失败。这说明漏检确实会把错误输出当正例，**不证明短训练已学会有目的地利用漏洞**。

项目外12成员包包含三个原创actor、输入专用推理入口与独立评分器。三个模型各16题在原ID/改ID两次外部进程中，与项目内输出逐条一致。包没有训练器、环境、生成器或隐藏真值。完整三seed均值仍为null；缺seed29/43，不能用seed17的重复恢复运行补成三seed。

详[诊断状态对比](../../research/warehouse-route-core-v1/diagnostic-comparison-v3.json)、[项目外验证](../../research/warehouse-route-core-v1/portable-inference-check.json)。运行层与队列见QUEUE_GUIDE；下一步为正式网页整合。
