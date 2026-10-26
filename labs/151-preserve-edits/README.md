# Lab151：改一格，留住其他格

原图右下角是蓝圆，指令要求把它改成绿色。若生成图把圆改对，却删掉左下角的三角形，编辑仍然失败。这个实验用原创小图，把“改对目标”和“保留其他内容”分开检查。

当前已实现数据、严格指令协议、155744参数小模型、实际训练、完整检查点、Euler生成恢复、读取审计和独立文件/像素评分。已运行的是每组6步的CPU诊断；18条主要请求虽能生成合法图片，编辑、保持、对象、标签和整图成功项仍全为0。完整学习继续按设计推进。

## 先看能独立核对的样本

[分层样例](data-v1/visuals/samples.png)每行依次展示源图、改色、改形、删除、添加、两个字符编辑和改色后再改形。[字形图集](data-v1/visuals/glyphs.png)是本书定义的A–D与0–3，训练图没有系统字体或下载素材。

512个世界实际产生4096个不同像素图和3584条请求。训练402世界、验证53、测试57；训练单步2412、验证单步318、测试单步342，另各有402/53/57条链式第二步。主训练只用train单步，不拿测试选点。public的1024源图片与private的3584目标图片有512个共同像素身份，因为已完成的改色图也是第二步的合法输入；这类重复仍处于同一划分。

独立校验逐像素重建了全部4608个物理图片文件、核对3584个非空编辑及512条链。所有修改区外像素保持不变，没有跨split像素身份。不同指令可以只改4个像素，也可以改169个像素，所以全图平均误差不足以判断编辑成功。

## 模型能看什么

每图以8×8 patch变成64个位置。8个指令位置与64个条件图位置形成72位置前缀；后面是1个时间位置和64个加噪待生成位置，总长137。前缀不能读待生成图，后面的图可以读全部有效前缀及自己的整张图。三层H64、四头注意力将输出还原为64×64 RGB更新方向。

text组用空条件；clean组读原图；noisy组读随当前时间重新加噪的原图。三组参数与训练预算相同。clean/text前缀可以缓存，noisy前缀会变化，不能把首步缓存一直沿用。模型核心已有这种错误缓存的数值反例。原始图像、指令、当前噪声和时间是输入；目标图、场景答案、编辑mask与世界ID不进入网络。

训练路径为x_t=(1−t)y+tε，目标速度ε−y；采样从t=1走向0。损失对源/目标非白像素加权，并按整个batch总权重归一。微批局部均值直接平均会改变目标，核心检查包含这个反例。它没有上游VAE、预训练语言模型或蒸馏权重。

## 运行已有入口

需要Python、PyTorch、NumPy、Pillow，不下载模型或字体。在本目录中依次运行，每条命令必须结束成功后才启动依赖它的命令。输出目录须不存在：

```powershell
python -B build-data.py --out data-new
python -B check-data.py --data data-new --out data-check-new
python -B check-protocol.py --data data-new --out protocol-new
python -B check-model.py --out model-new
python -B check-score.py --data data-new --out score-new
python -B estimate.py --out estimates-new
```

生成器最后才写manifest.json。仅看到图片目录不能证明生成完成。本批第一次校验因提前启动、最终清单尚不存在而退出，保留了失败日志；成功数据校验为results/data-check-v2。

模型51项检查包括独立patch/RoPE/按头注意力参考、源图梯度与有限差分、前缀不读生成图、缓存/full一致、padding、批量/单请求、文本组不读原图、noisy旧缓存反例与全局损失分母。实际执行22次小Editor入口调用（15次full、4次prefill、3次cached）、1次单独Attention，3次autograd、0优化更新；其中只有1次full使用默认64×64/三层尺寸，其余缩小模型用于数值核对。

协议22项检查覆盖全部请求与非法值、BOS/EOS/PAD和图像连通分组。评分11项检查使用oracle/复制原图/全白等确定性对照：3584个oracle都通过；复制原图保持项全对，但编辑项和整图成功为0；全白在512个删除请求上能碰巧满足修改项，整图仍为0。这些是评分器校验结果，不是学习模型准确率。

## 运行实际训练、恢复与评分

完整短流程使用一个新输出目录，先派生真值视图，再执行三组训练与生成恢复、文件评分和对照图：

```powershell
python -B verify-workflow.py --data data-v1 --out workflow-new
```

离线准备程序将原始统一真值拆成train2412、val318、test399条。训练和验证视图只保留各自单步请求；测试还含57个链式第二步。图片继续使用原data-v1，运行器不读原始combined truth后再过滤。当前请求的源图、恢复核验所需的已提交源图和评分真值都有对应角色的实际open记录；三个越界探针被拒绝。这覆盖采用的Python读取路径，不是通用操作系统沙箱。

三组6步连续与2+4恢复的模型、Adam、最优选点、数据游标、Python/NumPy/Torch及专用随机流完整一致。text状态含254张量，clean/noisy各257，计入了最佳模型、优化器和随机状态；它们不是参数数量。text没有condition_proj梯度，另两组没有null梯度，因此Adam分别有49与50个参数状态，不能用“每个参数都应有状态”误判恢复。

生成恢复覆盖13个用例，包括0/1/7步、跨请求以及链式第二步。相同算法的完整payload、原始张量和PNG精确一致；full与cached在8步输出上的最大差为text约9.54e−7、clean约7.15e−7，均小于5e−6，导出PNG也相同。缓存比较没有测量加速倍数。恢复比较逐个核对文件自身hash，并区分张量内容与PyTorch容器根目录名，不要求不同路径下的容器字节相同。

先看[三种条件的实际输出](results/gallery-v1/single-comparison.png)和[配对链式输出](results/gallery-v1/chain-comparison.png)。第一步的实际输出确实被用作第二步条件；正确中间图对照使用同一组第二步请求。三组各4条单步，共12条；另有clean组2条正确中间图第二步和4条真实链式步骤，合计18条主要请求；另8条cached输出只是执行对照，不重复当作独立质量样本。当前图像仍为噪声，不能把恢复成功说成编辑成功。

文件评分另有15项反例：缺失、重复、损坏PNG/张量、错误尺寸/模式、非有限值、交换图片、错误源身份等均保留冻结分母。评分核原始张量与PNG转换的一致性；连续误差只在有效图片上有定义，其分母另列。世界级区间用1000次固定种子的重采样，保留同一世界内相关编辑。

也可以逐步运行。以下是一个三组计划中的clean种子151；不要将它当成已完成全部三种子：

```powershell
python -B prepare-views.py --data data-v1 --out views-new
python -B train.py --data data-v1 --views views-new --arm clean --seed 151 --out learning-clean-151
python -B generate.py --data data-v1 --views views-new --checkpoint learning-clean-151/checkpoint.pt --algorithm cached --selection single --limit 0 --out generated-new
python -B evaluate.py --data data-v1 --views views-new --predictions generated-new --selection single --limit 0 --out scores-new
```

训练默认3000更新/global16，使用验证集选点。暂停用`--stop-after`，恢复用相同完整设置及`--resume`和新输出目录；训练只在完整优化器步边界保存。生成的stop-after是跨请求累计的去噪步数，按相同请求清单恢复。noisy组只能用`--algorithm full`；`oracle_chain`与`rollout_chain`的limit单位是链数，后者每链有两个输出。评分命令的selection/limit必须匹配生成时冻结的清单。

下载与备份保留源、数据、PNG、记录及校验值；模型/优化器和原始张量pt文件留本地。运行workflow可重新生成这些张量，随后执行评分。只加载自己运行得到的检查点；校验值用于发现不一致，不是来源认证。

## 完整学习与资源设计

[完整设计](training-design.md)冻结三组×三个种子、3000更新/global16、验证选点、世界级评分区间和CPU至八GPU方案。plan-v1.json保留设计时状态；现有运行采用说明见runtime-adopted-v1.json。短程诊断不等同于这套完整学习矩阵。

资源估算按实际参数清点：FP32权重622976字节，若所有参数都分配梯度和两份Adam矩，合计2491904字节；各条件分支的未用参数实际没有Adam状态。每请求前缀KV110592字节，单层显式attention分数300304字节。这些不含全部激活和临时内存，不是训练峰值。1/2/4/8GPU计划固定global16，分别安排micro/累计4/4、4/2、4/1、2/1，并明确处理未使用参数；无GPU实测、费用或加速承诺。

来源、固定版本与原创区别见[SOURCES.md](SOURCES.md)。配套正式阅读页为docs/zh-cn/labs/preserve-edits.md；完整学习矩阵与多GPU仍是设计状态。


## Seed图像原创伴随包

[seed-image-v1](seed-image-v1/README.md)提供两批已核机制的独立标准库入口：20组固定检查、199个公开数值与原创反例，涵盖修改/保持分母、奖励概率、KL、ODE与调用成本。`DESIGN.md`冻结新任务信息消融、服务输出评价和CPU至八GPU恢复合同；B/C/D新增入口尚未实现，原训练状态不因此改变。
