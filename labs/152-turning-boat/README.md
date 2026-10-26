# 让纸船按顺序转弯

给模型一张起始图和一句话：先向右移动，到顶部短线正下方后转向上方。文字没有告诉它船是什么颜色、从哪里出发、什么时候转弯。模型必须利用起始图，并让两段动作按顺序发生。

本实验比较文字组、每步替换首帧的replace组、额外通道输入首图的concat组。三组共用74256参数的原创小模型；text有意缺少图像信息，不能把组间差异全部归因于网络结构。[完整设计](training-design.md)给出数据、训练、恢复、评分与CPU至8GPU方案，[来源](SOURCES.md)说明与混元视频机制的联系。

## 当前已经跑通的范围

采用data-v1/model-v1和当前runtime源码。三组都完成真实6步训练，连续6与2+4恢复的完整状态逐项一致，每组比较179个张量叶子。三组各用correct/mirror条件生成8条请求，共48条主要模型输出，再从实际PNG和原始浮点文件评分。

**48条的协议和复制首帧均通过；外观、背景、转弯顺序、路径和严格成功数均为0。** 这说明当前短程程序流程可核对，不能说明已经学会转弯。完整2000步×三种子与GPU矩阵仍是设计。plan-v1.json保留最初设计状态；实际采用版本和检查范围见runtime-adopted-v1.json。

生成恢复覆盖三组×两条件的30个暂停点：0、1、7步，首请求提交后，以及下一请求刚开始。每个暂停先恢复到两个完整请求，另有6次从自动请求边界检查点恢复到全部8条。恢复要核全部数值状态、随机源、游标和文件绑定；`.pt`的封装根目录名可能因路径含非ASCII字符而改变，因此各文件分别验证自身摘要，再比较加载后的张量。所有实际文件摘要保留，不把归一化比较摘要冒充文件摘要。

| 项目 | 已保存的实际结果 |
| --- | --- |
| 原创数据 | 256世界、32外观家族、2048任务；train/val/test为1536/256/256 |
| 像素核验 | 26624帧引用逐像素核对；16320个不同视频/条件PNG，跨划分重复0 |
| 私有背景 | 56模板有意跨划分共享；不作为模型输入 |
| 模型 | 39检查；27入口、22完成、5坏输入拒绝、7次autograd、0更新 |
| 输入协议 | 23检查，2048公共记录；只有4种固定文字、每条9token |
| 评分校准 | 46检查；2048规则视频全部通过，2048静止复制全部在严格成功上失败 |
| 完整设计核对 | 25检查；独立逐层参数公式与预算核对 |

新增运行验收还有23项读取边界检查、20项训练检查及40个坏训练状态、42个坏生成状态及7个实际文件变更、26个文件评分反例。生成器实际读取日志没有测试答案路径。恢复重放是同一批请求的检查，不增加质量样本数。

模型检查中的大部分调用使用缩小的测试形状，另有一次完整13×32×32形状；它们都使用新初始化权重。包外导入验证如有额外调用，另计于研究验收记录，不冒充新的训练样本。

上表的“模型39检查/0更新”是此前核心检查的历史范围。新增训练全部使用完整13×32×32模型；本地连续与恢复对照合计36次优化更新、144次反向，最长连续训练仍只有6步。各CLI报告的physical_counters记录本次进程执行量，logical_counters记录已恢复的累计状态，不能混加。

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

## 运行训练、生成和恢复

先在新目录重建完整的诊断流程：

```powershell
python -B -X utf8 verify-workflow.py --data data-v1 --out workflow-new
```

它会运行三组连续与中断训练、48条主要生成、独立评分、恢复边界与坏文件检查。默认发布/备份包不带`.pt`文件；这条命令会重新产生自己的模型、优化器和原始浮点张量。包中旧PNG和JSON是历史运行证据，不能在缺少其原始张量时假装已重新完成文件评分。

单独观察concat组的2+4恢复：

```powershell
python -B -X utf8 train.py --data data-v1 --arm concat --mode diagnostic --stop-after 2 --out paused-new
python -B -X utf8 train.py --data data-v1 --arm concat --mode diagnostic --resume paused-new/checkpoint.pt --out resumed-new
python -B -X utf8 generate.py --data data-v1 --checkpoint resumed-new/checkpoint.pt --selection diagnostic --condition correct --stop-after 7 --out partial-video-new
python -B -X utf8 generate.py --data data-v1 --checkpoint resumed-new/checkpoint.pt --selection diagnostic --condition correct --resume partial-video-new/state.pt --out video-new
python -B -X utf8 evaluate.py --data data-v1 --predictions video-new --arm concat --selection diagnostic --condition correct --out score-new
```

stop-after是累计更新数或累计去噪步数，恢复时不能倒退。生成在每条请求提交后自动保存checkpoints/step-*.pt；显式停止还能保存请求内部状态。`--pause-boundary before_next`可停在提交后、下一请求初始化前。自动检查点位于checkpoints子目录时，CLI会定位它上一级的输出文件；若自行搬移检查点，可用`--resume-root`明确提供已提交文件所在目录。

恢复必须使用相同arm、种子、模式、线程数、数据和源码身份。读取日志约束本实验采用的Python路径，不是操作系统级沙箱。原始数值和PNG的转换、文件缺失、错误摘要与被更换的源图/条件图都会核对。

![六组真实短程输出与单独标记的规则参照](runtime-results/gallery-v1/contact.png)

这张图只展示同一条请求的0、1、4、8、12帧。首帧由程序复制；后续噪声是当前真实模型输出。最后一行是单独标出的规则参照。文字组两条件的输出逐字节一致；replace和concat的浮点输出会随条件改变，但六组的严格成功数仍都是0/8。

需要按完整设计做学习实验时，把训练模式改为full，并使用默认全量生成/评分选择。例如：

```powershell
python -B -X utf8 train.py --data data-v1 --arm concat --mode full --seed 152 --out full-learning-new
python -B -X utf8 generate.py --data data-v1 --checkpoint full-learning-new/checkpoint.pt --condition correct --out full-video-new
python -B -X utf8 evaluate.py --data data-v1 --predictions full-video-new --arm concat --condition correct --seed 152 --out full-score-new
```

这只是九个完整作业中的一个条件入口。完整比较还需三组、三种子及配对mirror输出；当前没有这些完整学习成绩。4608条视频仅未封装的FP32原始张量就有4608×159744=736100352字节，另有59904个PNG和请求边界检查点；这属于数据量计算，不是磁盘总量或运行速度实测。


## Seed视频原创伴随包

[seed-video-v1](seed-video-v1/README.md)提供11组可运行有限核查与独立保存记录复核。DESIGN.md完整冻结双角色路径修改、时间/身份对照、服务评价与CPU至八GPU预算和恢复；B/C/D新增入口未实现或执行。原实验、数据和质量记录保持，算术通过不替代模型学习。
