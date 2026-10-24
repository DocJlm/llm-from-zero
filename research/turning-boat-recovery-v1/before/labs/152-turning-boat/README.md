# 让纸船按顺序转弯

给模型一张起始图和一句话：先向右移动，到顶部短线正下方后转向上方。文字没有告诉它船是什么颜色、从哪里出发、什么时候转弯。模型必须利用起始图，并让两段动作按顺序发生。

本实验比较文字组、每步替换首帧的replace组、额外通道输入首图的concat组。三组共用74256参数的原创小模型；text有意缺少图像信息，不能把组间差异全部归因于网络结构。[完整设计](training-design.md)给出数据、训练、恢复、评分与CPU至8GPU方案，[来源](SOURCES.md)说明与混元视频机制的联系。

## 当前可运行到哪里

当前为data-v1/model-v1设计与核心阶段。已经生成并检查数据，验证网络的信息路径、梯度和评分规则。**优化器更新为0；没有学习模型生成的视频或质量成绩。** 训练、选点、生成恢复和最终文件评分入口由下一runtime批次接入。plan-v1.json中的9个完整作业与短程诊断均为not_started，成绩为null。

| 项目 | 已保存的实际结果 |
| --- | --- |
| 原创数据 | 256世界、32外观家族、2048任务；train/val/test为1536/256/256 |
| 像素核验 | 26624帧引用逐像素核对；16320个不同视频/条件PNG，跨划分重复0 |
| 私有背景 | 56模板有意跨划分共享；不作为模型输入 |
| 模型 | 39检查；27入口、22完成、5坏输入拒绝、7次autograd、0更新 |
| 输入协议 | 23检查，2048公共记录；只有4种固定文字、每条9token |
| 评分校准 | 46检查；2048规则视频全部通过，2048静止复制全部在严格成功上失败 |
| 完整设计核对 | 25检查；独立逐层参数公式与预算核对 |

模型检查中的大部分调用使用缩小的测试形状，另有一次完整13×32×32形状；它们都使用新初始化权重。包外导入验证如有额外调用，另计于研究验收记录，不冒充新的训练样本。

## 数据和答案分开存放

public中的每条请求只有ID、原文、source/mirror路径及摘要。private保留轨迹与目标帧，数据制作者和审计器可读取；训练只用train答案，选点只用val答案，最终测试评分才用test答案。生成器只应读取公共请求和对应条件图。

镜像条件只改变送进模型的图，不改原始任务和导出的第0帧。这是故意不一致的负对照，同时改变多个视觉因素，不能解释成某一个局部特征的单因素实验。diagnostic-requests-v1.json已预先冻结验证/测试各8个ID，覆盖4船色与2转弯时刻；运行时不得为选样本读取测试答案。

![八条规则数据的逐帧展开，四船色各含第4和第8帧转弯](data-v1/visuals/contact.png)

图中每一行是原创规则数据，列为帧0至12，**不是神经生成结果**。每帧显示100毫秒，采样时刻0至1200毫秒，整个GIF显示时长1300毫秒。visuals目录中的8个GIF已逐帧解码并核对104帧像素；静态展开图已目视，不把这些检查写成完整动画播放观察。

## 运行核心检查

需要Python、PyTorch、NumPy、Pillow。当前验收环境使用PyTorch 2.9.1+cpu、NumPy 2.3.5、Pillow 12.3.0；未下载权重、调用推理API或安装上游整套环境。进入本目录后运行，所有输出目录必须事先不存在：

```powershell
python -B -X utf8 check-data.py --data data-v1 --out verify-data-new
python -B -X utf8 check-protocol.py --data data-v1 --out verify-protocol-new
python -B -X utf8 check-model.py --out verify-model-new
python -B -X utf8 check-score.py --data data-v1 --out verify-score-new
python -B -X utf8 check-plan.py --data data-v1 --out verify-plan-new
python -B -X utf8 estimate.py --out estimate-new
```

需要从规则重新生成全部数据时：

```powershell
python -B -X utf8 build-data.py --out rebuilt-data-new
python -B -X utf8 check-data.py --data rebuilt-data-new --out rebuilt-check-new
```

build-data最后才写manifest.json；进程未结束、manifest未出现时不能启动依赖它的检查。它拒绝已有目录，保留原有结果。数据包含较多小PNG文件，构建耗时受磁盘影响；等同一进程结束，不因一次等待超时重新启动。

## 怎样读评分

评分分别报告外观、背景、两阶段运动顺序、逐帧路径和协议有效性。静止复制可以保留外观与背景，但不能完成运动；倒序、直接跳到终点、破坏背景、删除主体分别是不同失败对照。results/score-v1中的图均明确标为评分控制，不计入模型质量。

RGB MAE只统计未来12帧。location_mae_valid_only是有效未来帧的平均二维L1距离，即平均(|Δx|+|Δy|)，没有除以2；无法定位时保持null，同时报告有效帧数。严格成功必须所有项成立，坏输出保留在请求分母内。首帧由导出协议复制，不能算模型成功重建。

完整计划为3组×3种子各2000更新、有效batch8；验证step0及每250步，用完整val256选点，再对test256做correct/mirror配对评分，共4608段。短程6步与2+4恢复仅检查流程，不替代完整学习。estimate.py给参数和张量的理论字节数，未给出实测峰值显存、速度或费用。
