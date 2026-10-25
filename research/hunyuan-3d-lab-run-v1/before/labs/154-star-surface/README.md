# Lab154：正面有星，背面不复制星

这里先做一个尺寸可控的三维学习任务：观察厚牌的正面和斜侧面，预测统一的三维场、底色、金属度、粗糙度和星形标签。背面空白是数据生成规则，不能把它说成模型猜中了任意真实物体看不见的一面。

完整设计见[CONTRACT_V1.md](CONTRACT_V1.md)，实际实现补充见[AMENDMENTS_01.md](AMENDMENTS_01.md)。当前完成数据、两类网络、四种配置的短训练、训练恢复、场查询恢复，以及网格/glTF导出、文件回读分项评分和解析资产包外重渲染；完整训练入口、逐视图推理评分、正式实验页和交互尚未完成。

从项目根目录运行，Python环境需有NumPy、Pillow、PyTorch；不下载上游权重，不调用模型API。

```powershell
python -B labs/154-star-surface/cli.py generate --output labs/154-star-surface/my-data
python -B labs/154-star-surface/cli.py train --data labs/154-star-surface/my-data --config labs/154-star-surface/configs/diagnostic-shared.json --output labs/154-star-surface/my-run
python -B labs/154-star-surface/cli.py train --data labs/154-star-surface/my-data --config labs/154-star-surface/configs/diagnostic-shared.json --resume labs/154-star-surface/my-run/step-000005.pt --output labs/154-star-surface/my-resume
```

输出目录必须是新的，避免覆盖已有证据。四个diagnostic配置分别为共享三维场、去掉一致性、单正面条件、逐视图预测。每个最多12次优化更新。完整CPU/GPU档预算另存于configs，尚未开放完整训练入口。

`public`只有图片、掩码、相机与灯光；`truth`才包含几何参数和监督。预测网络接收张量，不接收对象编号或路径。两类网络分别有182039/182040个参数。12步只能检查计算和状态流动，不能证明模型已经学会几何。

已有诊断记录保留在results。四种配置各连续运行12步，再分别从第5步检查点在新进程继续7步。比较最终参数、优化器、调度器、随机状态、采样器以及第6至12步日志，均逐项一致。包外场推理与输入改名、分块续算结果也一致，并能拒绝被改坏的已完成块。

当前共享模型在一个测试对象的16³查询格上全部预测为内部，没有零等值面。这是保留下来的失败观察，不能据此导出一个虚构的成功网格。验证日志中的`passed`只指工程检查。

推理模型导出及场查询入口：

```powershell
python -B labs/154-star-surface/cli.py export-weights --checkpoint labs/154-star-surface/my-run/step-000012.pt --output labs/154-star-surface/my-model.pt
python -B labs/154-star-surface/cli.py infer-field --input PATH_TO_ONE_PUBLIC_L0_FOLDER --weights labs/154-star-surface/my-model.pt --output labs/154-star-surface/my-field --resolution 64
```

`--max-chunks 1`可在完成一块后停止，再以相同输入、模型和输出目录继续。输出携带输入/模型/源码hash和每块校验值。逐视图模型没有统一三维场，不能使用这个入口冒充网格预测。

本实验为原创实现；BRDF采用glTF 2.0.1附录B.3的教学近似，来源与阅读范围记录于research。它不覆盖阴影、透射、全局照明或真实物体的光学测量。当前结果未进入正式站点；后续补齐完整运行合同和逐视图对照，再把实验与混元三维五篇候选共同集成。


## 从场到真正的文件

新增`asset_cli.py`负责marching tetrahedra、三角UV图集、glTF外置包和评分。`star3d_assets`与已有训练模块分开，不改变已保存检查点绑定的源码。`export-field`从实际场文件读取；没有零面时只保存`failure.json`，不会造一个成功网格。

```powershell
python -B labs/154-star-surface/asset_cli.py control --variant oracle --light 0 --output labs/154-star-surface/my-oracle-L0
python -B labs/154-star-surface/asset_cli.py control --variant oracle --light 1 --output labs/154-star-surface/my-oracle-L1
python -B labs/154-star-surface/asset_cli.py score --asset labs/154-star-surface/my-oracle-L0/asset.gltf --paired-asset labs/154-star-surface/my-oracle-L1/asset.gltf --truth labs/154-star-surface/results/asset-controls-v1/truth.json --output labs/154-star-surface/my-score.json
python -B labs/154-star-surface/view_asset.py --asset labs/154-star-surface/my-oracle-L0/asset.gltf --output labs/154-star-surface/my-view
```

这些`control`文件来自解析几何，专门检验导出器与评分器，不是模型生成。另有`copy_back、thin_slab、gray、baked_lighting`四个故意失败的对照。

读取器从glTF、二进制缓冲和PNG重新取顶点、法线、UV与材质，在10台相机、4盏新灯下评分，并做32768点体积查询与10000表面点材质比较。它支持本实验明确写出的格式子集，不冒充通用glTF加载库。底色先解码sRGB再过滤，MR保持线性；星概率在独立贴图中供教学评分，不混入材质颜色。

12个有效格式样例通过了[Khronos官方glTF Validator](https://github.com/KhronosGroup/glTF-Validator) 2.0.0-dev.3.10的检查，0错误、0警告。校验器把教学星标签贴图提示为可能未使用，因为标准材质没有引用它；信息未隐藏。故意制造的未对齐accessor被官方工具检出。

格式正确仍可能内容错误：复制背面星的文件也能通过格式校验，但背面星误报率约4.26%，未通过标签门。解析正对照回读后体积IoU约.9939，通过所有分项；薄片、灰色常量和烘焙明暗分别被相应检查拒绝。它们验证评分有区分力，不能当作12步模型的分数。

`results/asset-package-v2/asset-package.zip`包含解析正对照资产和最小查看程序。在项目外目录、无truth/生成器/神经模块的条件下，40组相机灯光渲染数组与项目内逐位相同。现有Python/NumPy/Pillow仍是运行依赖；未声称所有第三方渲染器都逐像素相同。
