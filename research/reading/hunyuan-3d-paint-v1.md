# 混元三维：三平面查询与2.0 Paint采用链

2026-10-25，父`ceba7e15`，上一Goal轮为实际进展，当前继续active。完整目标和17方向范围不变。本批完成1.0三平面查询采用点、2.0 Paint主调用链的必要源码核查及三篇候选更新，未完成2.1 PBR、完整原创实验或正式集成。

[manifest](../manifests/hunyuan-3d-paint-v1.json)固定13个源，13个Git blob/SHA全部核准。11份直接全文、1份部分（1.0 renderer第1–227行）、1份下载未读（未采用的io_glb）。[逐文件记录](hunyuan-3d-paint-v1.jsonl)包含具体观察。旧OSGDecoder全文记录复用不新增阅读信用，旧许可记录也不重复计数；0新Datawhale/论文/图表信用。上游快照只在忽略目录，不进入提交。

1.0 renderer固定454284503670312d4e06f6251c9be2f9f6d0fae7。投影顺序为XY/XZ/ZY，坐标缩放2/box_warp后以float32双线性取样、zeros、align_corners=False；边界数值会受到补零影响。采用的OSGDecoder拼接三平面特征，输出SDF/RGB及三次有限差分。体渲染其他分支未执行，未读的228–331行不算通读。

2.0固定f8db63096c8282cb27354314d896feba5ba6ff8a。报告的UV贪心选8–12视角，与发布入口固定六视角不同；神经超分加载/调用均注释，只resize2048。基础模型把噪声、法线和位置的三份4通道潜图连接，参考分支t=0；三路注意力从同一归一化特征计算后相加。CFG撤掉参考影响但保留几何；局部kwargs中新建参考字典不自动回传，不能把字典的存在写成整次生成只编码一次参考。

默认from_pretrained选择Turbo，其pipeline标志与UNet/块标志不联动。实际时间表取30点DDIM表中的29、26、…、2，共10点，对1000训练步是989至98。已读空间mask代码并不等于该掩码在当前UNet分支启用；没有把未启用支路的变量疑点改写成默认必然报错。发布推理类的copy也不证明论文冻结训练策略已完整公开实现。

烘焙过滤可见性/深度边缘和75度以外朝向，再按视角权重及余弦四次方写UV。fast合并略过覆盖已有比例大于99%的后续视图，存在顺序依赖；补洞先按有向三角邻接、距离倒数平方传播，再调用图像修补。保存是RGB SimpleMaterial，没有2.1 MR/PBR打包。完整观察见[reading-notes](../hunyuan-3d-paint-v1/reading-notes.json)。

## 实际检查

[paint-checks-v1.json](../hunyuan-3d-paint-v1/paint-checks-v1.json)保存36项通过及源/AST绑定。真实59参数OSGDecoder有2次顶层前向、6次内部forward_sdf、8次内部MLP调用、1次autograd、0优化更新；梯度到达平面特征与查询坐标。这是随机小组件检查，不是预训练几何或纹理生成质量证据。

另有2次Basic注意力块调用记录器、3次UNet包装器调用记录器（内部参考记录2次、生成记录3次）。五种明确列出的einops形状变换由Torch reshape适配；Attention/UNet/VAE没有被伪装为真实模型。Turbo索引表达式只把CUDA字面量换为CPU计算，没有执行LCM。

真实非神经函数含1次显式三平面grid_sample、2次UV写入、3次纹理合并、1次顶点填补、2次裁图入口（含预期透明拒绝）及颜色统计边界检查。全常色校正得到NaN，是已检出的上游零方差边界行为，未当作合法图像或已修复实现。没有rasterizer、cv2、trimesh、xatlas、完整Paint执行；没有下载权重/安装依赖/GPU/API/代理/费用。所有启动进程已终态。

## 写作与下一步

家族和2.0带读修订至v3，1.0带读v2；三篇各8节6题，共24节18题，5显示公式严格KaTeX和5本地链接通过。旧三候选字节保持，正式349+7不变；docs/labs未改，无本批站点构建或浏览器验收。

按[下一批合同](../hunyuan-3d-paint-v1/adoption-next.md)进入2.1 PBR共享参考/3D RoPE/通道与导出，补必要2.5来源和两篇独立带读，随后完整原创实验。World2正文未读，翻译/专用、其余家族、17方向、Datawhale逐篇和整书公开验收继续。旧审阅试听不扩用；仅私有备份，未公开/complete。
