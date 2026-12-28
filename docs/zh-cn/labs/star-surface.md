---
{
  "id": "lab-star-surface",
  "title": "正面有星，背面不复制星",
  "description": "原创厚牌星形实验：数据、场网络、glTF回读、共同像素评分、恢复与CPU至多GPU设计。",
  "kind": "lab",
  "part": "三维形状与材质",
  "order": 168,
  "sourceChecked": "2026-10-25",
  "prerequisites": [
    {
      "id": "course-latent-image-generation",
      "title": "潜空间图像生成",
      "link": "/zh-cn/course/16-multimodal/latent-image-generation"
    },
    {
      "id": "course-flow-matching",
      "title": "Flow Matching",
      "link": "/zh-cn/course/16-multimodal/flow-matching"
    }
  ],
  "related": [
    "model-hunyuan-3d",
    "paper-hunyuan3d1",
    "paper-hunyuan3d2",
    "paper-hunyuan3d21",
    "paper-hunyuan3d25",
    "model-hunyuan-image",
    "model-hunyuan-video",
    "course-video-time-evidence",
    "resource-memory-ledger",
    "lab-doorway-world",
    "paper-worldmirror"
  ],
  "sources": [
    {
      "title": "Hunyuan3D 1.0报告v5",
      "url": "https://arxiv.org/abs/2411.02293v5",
      "version": "11页；多视图生成与重建"
    },
    {
      "title": "Hunyuan3D 2.0报告v5",
      "url": "https://arxiv.org/abs/2501.12202v5",
      "version": "28页；2026年5月修订，形状与Paint"
    },
    {
      "title": "Hunyuan3D 2.1报告v1",
      "url": "https://arxiv.org/abs/2506.15442v1",
      "version": "14页；形状配置、PBR与训练"
    },
    {
      "title": "Hunyuan3D 2.5报告v1",
      "url": "https://arxiv.org/abs/2506.16504v1",
      "version": "14页；LATTICE已公开范围与材质细节"
    },
    {
      "title": "glTF 2.0.1规范",
      "url": "https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html",
      "version": "固定8e798b02；所采用坐标、材质、buffer与BRDF段落"
    },
    {
      "title": "1.0固定源码",
      "url": "https://github.com/Tencent-Hunyuan/Hunyuan3D-1/tree/454284503670312d4e06f6251c9be2f9f6d0fae7",
      "version": "Lite/Std、相机调制、三平面与导出采用链"
    },
    {
      "title": "2.0固定源码",
      "url": "https://github.com/Tencent-Hunyuan/Hunyuan3D-2/tree/f8db63096c8282cb27354314d896feba5ba6ff8a",
      "version": "形状与Paint、视角及UV采用链"
    },
    {
      "title": "2.1固定源码",
      "url": "https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/tree/82920d643c0dc2f7bfd7255f45f62d386edfe60c",
      "version": "采用82920d64记录；形状与PBR分别核查"
    },
    {
      "title": "RomanTex v1",
      "url": "https://arxiv.org/abs/2503.19011v1",
      "version": "部分采用范围：文本3至8及11页"
    },
    {
      "title": "MaterialMVP v2",
      "url": "https://arxiv.org/abs/2503.10289v2",
      "version": "部分采用范围：文本3至8页；修订晚于2.5"
    },
    {
      "title": "FlashVDM v2",
      "url": "https://arxiv.org/abs/2503.16302v2",
      "version": "部分采用范围：文本3至12页"
    }
  ],
  "code": "labs/154-star-surface/README.md",
  "hardware": "CPU短诊断与恢复已核；完整学习、三seed及GPU为执行设计",
  "goals": [
    "区分空间场与真实资产",
    "把几何、材质和换灯分开检查",
    "保留失败分母与完整恢复状态"
  ]
}
---

# 正面有星，背面不复制星

给模型两张照片，让它交出一块有厚度、带侧把的牌子。正面有星，背面空白。把物体转过去、把灯移走，再打开导出的文件：它是否仍是同一个物体？

这个练习从可核查的规则开始，区分三件事：网络预测的场、真正写出的网格材质、重新加载文件后的评分。四种配置的短流程已经运行；共享场还没有零等值面，逐视图对照的共同像素通过率也是0/4。它们用于核查工程流程，完整训练的效果仍需另做实验。

## 1. 两张图能告诉模型什么

对象是一块厚牌，可以带一个连接在侧面的圆环把手。X轴向右、Y轴向上、Z轴朝正面，计算范围为[-1,1]³。主体半宽在0.34至0.44之间，半高0.36至0.48，半厚0.08至0.16；所以完整厚度是半厚的两倍。导出时1个物体单位对应0.1米，不再逐物体偷偷重新缩放。

正面的五角星大小和位置会变化，背面始终空白。后者是数据域的规则，不是从照片中恢复一个任意隐藏答案。如果背面图案独立随机、两幅图又都看不见，模型就没有足够信息唯一猜出它；换真实照片也不能沿用“背面必为空白”的保证。

条件图来自方位0°、45°、仰角15°的两台正交相机。正交投影让远近不改变物体的投影比例，便于先理解三维对应。每幅输入包含RGB和前景掩码，掩码告诉程序哪些像素属于物体；相机及光照参数另存。数据先在256²渲染并降到64²输入，评分的64²中心射线另有固定定义。

同一对象有L0、L1两种条件灯。一次预测只给某一盏灯下的两张图；另一套用于检查换输入照明后是否仍预测相近材质。模型不能从推理目录读到几何参数、目标贴图或真实交点，物体ID也不进入网络张量。

| 数据档 | 训练物体 | 验证物体 | 测试物体 | 分布外物体 |
|---|---:|---:|---:|---:|
| 短诊断 | 8 | 4 | 4 | 4 |
| CPU完整设计 | 256 | 64 | 64 | 64 |
| GPU扩展设计 | 2048 | 256 | 256 | 256 |

先划分物体，再生成视图；同一物体的不同方向不能分到训练和测试两边。分布外集合一半增加厚度，一半放大星形，单次只改一个因素。它用来观察外推，不能参与挑选最佳检查点。

## 2. 先回答空间问题，再变成三角形

想知道牌子内部在哪里，可以把一个坐标交给函数：内部返回负数，外部返回正数，表面附近经过零。最简单的球体例子是“到球心的距离减半径”。本实验主体采用长方体，环把采用圆环，再取两者较小值表示并集。

对半尺寸为(a,b,c)的长方体，先算每一轴超出半尺寸多少：

$$
q=|p|-(a,b,c).
$$

其距离表达式为：

$$
s_{\rm box}(p)=\|\max(q,0)\|_2+
\min(\max(q_x,q_y,q_z),0).
$$

前一项处理外部，后一项保留内部负值。并集的最小值有正确内外和零面，但在重叠内部不承诺是并集的精确欧氏距离。训练再把它截断到[-0.05,0.05]并除以0.05，映射到[-1,1]；模型输出0.2不能直接解释为离表面0.2米。

查询一张三维网格，相邻点跨过零时，可以在单元中提取三角形。本实现把每个小立方体拆成六个四面体，共用边交点，然后按场梯度统一面朝向。64³表示每轴64个查询点，只有63个间隔；端点转换不能把点数和间隔数混用。

导出还要为三角形分配UV。UV像一张摊开的表面地图，说明网格表面从贴图哪里取颜色。本实现每三角形分配一个小图块，保存底色、金属度/粗糙度和教学星标签；为UV拆开的顶点在拓扑检查时按位置重新对应，不能误报成洞。

## 3. 两类小网络输出不同对象

每张条件图先经过四层卷积，通道依次为16、32、64、96；卷积逐步把局部像素变成特征。平均后的图像特征与12个相机数、4个灯光数合并，变成128维条件。两张图的特征平均后形成共同条件。

共享场网络把三维查询坐标与条件放在一起，经四层128宽的MLP输出场、底色、金属度、粗糙度和星标签。坐标还展开为6组频率的正弦/余弦，帮助小网络区分较细的位置变化。相机只用于解释输入，不作为输出场的查询条件；同一个三维点不会因为换了目标相机就被当成另一个点。

| 配置 | 改了什么 | 输出与参数 |
|---|---|---|
| shared | 两条件视图，加跨灯材质一致性 | 统一三维场，182039参数 |
| A：no_consistency | 去掉一致性项，其余相同 | 统一三维场，182039参数 |
| B：single_view | 只保留正面输入 | 统一三维场，182039参数 |
| C：independent_views | 查询改为目标相机与像素位置 | 每视图深度/材质等，182040参数 |

C没有闭合网格。它预测前景概率、深度、底色、MR和星概率，深度限制在2至4物体单位。换灯时用预测深度的邻点差分估计法线，不向模型提供真实法线。差分不可靠的像素会受到光照评分惩罚。

C可与共享资产比较共同像素指标，却不能领取体积、拓扑或三维联合分数。监督表示也变了，因此它不是只改变一个组件的严格消融。完整表格必须把两种通过率分列，null表示不提供，不表示误差为零。

## 4. 训练要同时约束形状和内容

每个对象每步采Q个三维点：一半均匀取自空间，四分之一从表面附近扰动取得，四分之一在表面。只取表面会让场目标几乎全为零；空间点帮助区分内外，近表面点帮助定位边界。星与非星表面点在训练中均衡取样，但评分按真实表面面积/像素分布计算。

场采用Huber误差，占据用BCE，底色和MR用均方误差，星标签用BCE。Huber在小误差时平滑，在较大误差时减少极端点的影响；BCE用于内部/外部、是星/不是星这类二元目标。两盏灯的监督损失平均后，加上两次预测材质与星概率的一致性：

$$
L=\frac{L_{L0}+L_{L1}}{2}+0.1L_{\rm cons}.
$$

其中场/占据/底色/MR/星权重分别为1、0.2、0.5、0.5、1。A把最后的一致性权重设为0；一致性两侧都有梯度。C改用前景和真实前景深度损失，不假造不存在的SDF损失。

每项先除以该项的有效点数，不能把不同数量的局部均值直接平均。拆成多个microbatch或分到多张卡后，仍须用完整全局批次的有效点总数作分母。多卡时局部和乘world_size，再由DDP平均梯度，才保留同一全局目标；累积过程中也只在整步结束裁剪、更新一次。

验证每次会真正生成输出、导出资产并回读评分。共享场先按验证联合通过率选点，平局比较有观测材质误差，再取较早步；C按共同像素率同样选点。测试和分布外集合不能用来挑步。空场计模型失败；评分程序运行异常则中止本次选点，不能悄悄跳过困难对象。

## 5. 五种资产会在哪一项失败

一个全灰模型对两种照明都输出灰色，很容易满足“一致”，却没有填对材质。复制正面星的模型可能形状完全正确，却把本应空白的背面画错。以下五份解析资产专门用来检查评分能否辨别这些问题。

<SurfaceEvidenceLab />

评分从glTF、二进制缓冲和PNG重新读取顶点、法线、UV与材质，不使用导出前内存里的预测数组。底色先解码sRGB再过滤，MR按线性数值使用；glTF中G放粗糙度、B放金属度，不能把内部MR图片直接改名。

| 分项 | 本实验要求 |
|---|---|
| 形状 | 32768空间查询的体积IoU≥0.9；未见轮廓IoU≥0.9；深度MAE≤0.03；无边界/非流形/绕序冲突/退化面，体积方向为正 |
| 标签 | 正面星IoU≥0.7；背面星误报≤0.02；平均及每个视角的匹配覆盖≥0.9 |
| 材质 | 10000表面点的匹配覆盖≥0.9；底色、金属度、粗糙度各MAE≤0.1 |
| 新灯 | 10台相机×4盏新灯的平均归一化HDR误差≤0.15 |
| 换条件灯 | 两份资产的匹配覆盖≥0.9，材质MAE≤0.05 |

这里的换灯使用glTF附录B.3的教学近似，不计算阴影、透射和间接反射，也不代表真实物体的光学测量。

IoU是交集除以并集，MAE是绝对误差平均。只在深度接近的像素比较材质，并同时检查覆盖率，防止只留下少数容易像素。新灯评分保留线性HDR，在显示色调映射之前计算；漂亮的显示图不能掩盖原始亮度误差。

解析正对照体积IoU约0.9939、未见轮廓约0.9941，全部条件通过。复制背星的误报约4.26%，薄片体积IoU约0.0292；灰色与烘焙明暗也分别触发材质/光照门。12个有效格式样例经过官方glTF Validator检查均0错0警告，错误背星仍可格式合法。格式检查与内容评分不能合并成一个“能打开”的结论。

真实短训练另列：三种共享场配置的验证均没有零面，不能硬造成功网格；C完成评分但共同像素率0/4，测试也是0/4。第3步仅因平局取较早而被选中。没有表面、缺文件或运行失败均保留在分母中，不能删坏例。

单种子0/4的Wilson95%区间约为[0,0.4899]，只是一项带IID近似的小样本描述，不足以给出泛化结论。三个种子重复使用相同物体，也不能简单合并成独立12样本。当前只有17号种子，29/43尚未运行，跨种子均值和标准差留空。

## 6. 下载后先跑六步

[下载练习代码、诊断数据与证据包](/labs/154-star-surface/star-surface-workflow-v1.zip)，解压后进入 `154-star-surface` 目录。先找 `run_cli.py`，再看它旁边有没有 `configs` 和 `data-diagnostic-v1`。三者都在眼前，就从这里打开终端，按本页命令操作。用随包的诊断数据可以直接从训练开始。

包内 `RUN_GUIDE.md` 的命令从完整仓库根目录出发，所以脚本、数据和输出都写了 `labs/154-star-surface/`。例如仓库里的 `labs/154-star-surface/run_cli.py` 就是你现在看到的 `run_cli.py`。在解压目录里照抄长路径会多找两层。若要跟着指南另建数据，请同时对齐脚本和所有参数的相对路径。

包里有两份原创微型推理权重。训练检查点由下面的训练命令新建，安装依赖也需要自己准备。完整成员与省略清单见 `PACKAGE_MANIFEST.json`。另可查看[运行指南](/labs/154-star-surface/RUN_GUIDE.md.txt)、[原始合同](/labs/154-star-surface/CONTRACT_V1.md.txt)、[当前运行补充](/labs/154-star-surface/AMENDMENTS_03.md.txt)和[资源SHA256](/labs/154-star-surface/SHA256SUMS.txt)。

如果要把里面的资产包单独拿出来看，请同时保留外层 `154-star-surface` 目录里的 `PACKAGE_README.md`、`BOOK-LICENSE.txt` 和 `THIRD_PARTY_NOTICES.md`。旧包少了最后一份文件时，可以[核对版本并补存说明](/zh-cn/resources/#lab-package-notices)。

准备Python、NumPy、Pillow与PyTorch。本次精确复验的软件组合是Python3.13.7、PyTorch2.9.1+cpu、NumPy2.3.5、Pillow12.3.0。先确认实际环境，再从随包的20对象诊断数据开始：

```powershell
python -c "import sys,torch,numpy,PIL; print(sys.version); print(torch.__version__,numpy.__version__,PIL.__version__)"
python -B run_cli.py train --data data-diagnostic-v1 --config configs/run-v2-diagnostic-shared.json --output my-shared
python -B run_cli.py train --data data-diagnostic-v1 --config configs/run-v2-diagnostic-shared.json --resume my-shared/checkpoint-000003.pt --output my-resumed
python -B check_run_recovery.py --first my-shared --second my-resumed --output my-recovery.json
```

输出目录必须新建，避免覆盖已有证据。已有三组连续6步与3→6恢复比较，各111个张量叶及全部状态/后续采样/loss/lr一致；比较的是内容，不要求序列化容器字节相同。检查点保存模型、AdamW、调度器、每rank随机与采样状态、最佳模型及数据/源码签名，不能只存模型参数就称完整恢复。

```powershell
python -B run_cli.py evaluate --data data-diagnostic-v1 --weights my-shared/best-model.pt --split test --resolution 16 --max-objects 1 --output my-test
python -B run_cli.py evaluate --data data-diagnostic-v1 --weights my-shared/best-model.pt --split test --resolution 16 --output my-test
```

第一条只处理一个物体，分母仍是全部4个；第二条校验已完成文件并继续。输入、权重、源码、分辨率、块大小、设备和split不能在中途换掉。只有完整且校验一致的评分可复用；未完成尝试保留，另开编号，不把残缺文件当成功。

### 为什么两次都是 0/4，还要再看一眼？ {#same-score}

做完第一条评分命令，先打开 `my-test/summary.json`。记下 `complete` 和四个 `records` 里的 `status`，再执行第二条命令，看同一个文件里发生了什么变化。

下面是共享场、种子 17、分辨率 16 的一次短诊断。每个物体都要在两种照明下分别预测，再合起来评分。

| 这次做了什么 | 已处理物体 | 这次启动的预测进程 | 四个物体的状态 | 联合成功 |
| --- | ---: | ---: | --- | ---: |
| 先做一个 | 1 | 2 | 1 个没有表面，3 个待做 | 0/4 |
| 继续做剩下的 | 4 | 6 | 4 个都没有表面 | 0/4 |

第一行的三个 `missing` 还没轮到。第二行的 `complete` 为真，四条都写着 `no_surface`。在采样网格上没有找到所需的过零位置，提不出可评分的表面。材质误差只有在能测量的物体上才求平均，所以这次的 `material_error_observed_mean` 是 `null`。把它写成 0 会让人误以为颜色完全正确。

<details class="check-question">
<summary>为什么恢复比较看第 6 步，评分却可能用第 3 步？</summary>

打开 `my-shared/selection.json`。这次验证集选中第 3 步，所以评分读的 `best-model.pt` 对应第 3 步。看 `parameter_sha256`，它应与评分汇总里的同名字段一致。恢复比较检查的是连续跑到第 6 步和中途接着跑到第 6 步的完整状态。一个用来选出参加测试的模型，一个用来验证训练能否接续。

</details>

想再查一次队列有没有重复计算，可以看 `my-test/queue.json` 的 `next_index`。这次从 1 走到了 4，已完成的第一份记录没有重写。若把后一次评分分辨率改成 32，却仍指向同一个 `my-test`，程序会报 `Queue identity changed`。要比较分辨率，请换一个新目录并从头评完四个物体。

## 7. CPU至多GPU怎样保持同一实验

短流程不回答学习效果，完整设计另有固定预算：

| 设置 | CPU完整 | 单GPU / 2或4 GPU |
|---|---:|---:|
| 优化更新 | 5000 | 20000 |
| 全局物体batch | 4 | 16 |
| 每物体查询Q | 512 | 2048 |
| warmup步数 | 100 | 400 |
| 验证间隔 | 250 | 250 |
| seed | 17、29、43 | 17、29、43 |

两档均用AdamW，初始目标lr=3e−4，weight decay=0.01，梯度裁剪1；预热后余弦倍率走到0.1。更新日志写实际应用lr，末次保存的调度器倍率不冒充已经用于更新的数值。shared/A/B/C各三个种子，每档12次；[计划表](/labs/154-star-surface/planned-runs.json)全部标为待运行，没有用诊断结果代填。

```powershell
python -B cli.py generate --profile cpu --output my-cpu-data
python -B run_cli.py config --profile cpu --variant shared --seed 17 --world-size 1 --micro-batch 1 --output my-cpu-config.json
python -B run_cli.py train --data my-cpu-data --config my-cpu-config.json --output my-cpu-run
```

GPU换成对应profile的数据及配置，world-size取1、2、4，入口自行spawn，不外套torchrun再复制一组进程。CUDA多卡要求NCCL；CPU为Gloo。全局batch和lr不因卡数自动放大，每卡按全局槽位取样；先检查目标环境通信与恢复，再开展完整预算。BF16是单列扩展，损失归约保留FP32，无FP16分支。

本次双CPU进程在通信初始化时报错，尚未进入训练；GPU未运行。源码中的分母推导与配置检查没有被写成真实通信通过。完整训练、三种子质量结论、设备吞吐仍待实际执行，无默认云GPU费用。

参数量不是完整内存需求。FP32权重为4P字节，权重、梯度与Adam两矩通常至少16P；还要计激活、两灯批次、输入缓存、网格与BVH、图集和渲染数组。64³单标量FP32为1MiB，材质的多个通道另计。

性能设计先预热5次、计时25次前后向，清梯度但不更新；GPU计时前后同步。分别记录编码、查询、导出、回读与评分，测峰值后再外推范围。现有命令耗时混合进程启动和验证，不能拿它直接当训练吞吐或购卡保证。

## 8. 用六个问题检查证据

<details class="check-question"><summary>为什么不能要求模型猜一个完全隐藏的随机背面图案？</summary>

输入没有提供区分这些答案的信息，问题不可唯一识别。本实验明确背面空白是规则；真实物体要补观察或承认不确定性。
</details>

<details class="check-question"><summary>查询点数64为什么只形成63个间隔？</summary>

相邻两点之间才有一个间隔。端点换算用63，不能把64个点误当64段距离。
</details>

<details class="check-question"><summary>两盏灯都输出灰色，为什么还不能通过材质评估？</summary>

它可能满足一致性，却不符合目标材质。还要看底色/MR误差、匹配覆盖和新灯响应，不能只看两次输出相同。
</details>

<details class="check-question"><summary>C没有网格，体积误差应填0吗？</summary>

应填不提供/null，并保留共同像素指标。0会谎称体积完全正确，也不能让C领取三维联合成功。
</details>

<details class="check-question"><summary>没有零面的对象为什么仍占测试分母？</summary>

它原本就是预定要处理的对象。删除失败会把成功率人为抬高；缺失、损坏和空输出都需要保留记录。
</details>

<details class="check-question"><summary>连续运行与恢复后的参数相同，证明模型已经学会了吗？</summary>

它证明这套环境中的计算状态能被恢复；模型可能一致地输出错误。学习效果需要独立质量指标和完整训练后的测试。
</details>

继续阅读：[混元三维专题](/zh-cn/models/hunyuan-3d)、[1.0带读](/zh-cn/papers/hunyuan3d1)、[2.0带读](/zh-cn/papers/hunyuan3d2)、[2.1带读](/zh-cn/papers/hunyuan3d21)、[2.5带读](/zh-cn/papers/hunyuan3d25)与[正面有星实验](/zh-cn/labs/star-surface)。主线可接[潜空间图像生成](/zh-cn/course/16-multimodal/latent-image-generation)和[Flow Matching](/zh-cn/course/16-multimodal/flow-matching)。


## 继续阅读Seed空间机制

[Seed3D1.0](/zh-cn/papers/seed3d-1)把统一场、多视图、PBR与UV串成资产流程，[Seed3D2.0](/zh-cn/papers/seed3d-2)继续到粗到细、部件与关节。[空间CPU伴随包](/labs/seed-spatial/seed-spatial-v1.zip)提供漏薄面、光照歧义和数值复算；DESIGN.md给完整增量设计，新增学习分支尚未执行，原实验诊断保持原结论。
