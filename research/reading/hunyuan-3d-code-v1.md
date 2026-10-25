# 混元三维：形状源码、CPU小组件与三篇候选

2026-10-25，父提交`1c893ba3`，Goal active。本批承接四报告阅读，处理采用链中的形状部分。纹理/PBR、2.1/2.5独立带读、完整原创实验和正式站点集成仍未完成。

实际阅读清单在[逐文件记录](hunyuan-3d-code-v1.jsonl)，固定版本与摘要在[manifest](../manifests/hunyuan-3d-code-v1.json)。56个新快照中36直接全文、2以已读基线和全部差异完成全文，10直接部分、2部分映射，4未读、2仅身份元数据。另对旧缓存3份许可作2直接全文、1差异映射全文。没有新增Datawhale信用，也没有新增论文全文或图表阅读信用。

固定仓库为Hunyuan3D1 `454284503670312d4e06f6251c9be2f9f6d0fae7`、2 `f8db63096c8282cb27354314d896feba5ba6ff8a`、2.1 `82920d643c0dc2f7bfd7255f45f62d386edfe60c`；50个Git文件全部核blob身份，其余为2份HF身份响应和4份固定版本YAML。上游文件只保存在忽略的`.references`，本批不分发完整上游实现。

## 怎样改变教学内容

1. 1.0的未知相机是原图末位全零输入，经过带偏置MLP/AdaNorm仍可有非零调制。Lite/Std视图顺序不同；自适应指导在Lite固定图格路径，Std缺省为常数2。参考分支当前步加噪，不能照搬2.0 Paint报告的固定t=0。
2. 2.0发布形状模型确实为16双流+32单流，源码`txt`是图像条件。潜序列`pe=None`，不因`axes_dim`参数就声称RoPE启用。发布解码器输出线性标量`occ`，默认binary，不能把0.2直接读为0.2米。
3. 2.1发布配置使用4096潜词元、DINOv2 Large；报告的3072/Giant须单独标注口径。21层的最后6层是8路由top2并带共享专家；选中门控概率默认不重归一化。
4. Flow从噪声0到数据1，Euler用正步长。默认时间表包含终点1，调度器再追加1，所以最后调用步长0。`noise_pred`命名不能取代实际velocity训练目标。
5. watertight、渲染和推理加载器的归一化不同，采样标签又对IGL距离取负。MC网格端点转换除R+1而查询有R个间隔，原创实验需要独立检查坐标端点、符号、面绕序和物理单位。
6. DiT训练示例只读取surface数据，VAE在no_grad内采后验；不能称VAE/SDF联合训练。train/val同mini_trainset路径、default_rng及条件丢弃开关也不能直接作为泛化评测或确定性恢复的实现。

具体观察与未读范围在[第一份笔记](../hunyuan-3d-code-v1/reading-notes-01.json)和[续读笔记](../hunyuan-3d-code-v1/reading-notes-02.json)。libigl官方教程仅阅读signed-distance及相邻解释范围，未给整站或库执行信用。

## 实际运行证据

[geometry-checks-v1.json](../hunyuan-3d-code-v1/geometry-checks-v1.json)保存54项通过、源文件/AST摘要、实际数值和适配声明。真实学习型小组件共5次顶层前向（AdaNorm2、MoEGate3），3次autograd，0优化器更新。另有2次无学习参数Fourier、1次自定义辅助梯度注入、2次Gaussian后验采样。

非模型检查包括6次相机函数、2次坐标归一化、1次线性路径调用、4次完成的Euler step与1次预期整数拒绝、2次Lite指导赋值执行。参考注意力记录器3次入口包含1次缺失缓存拒绝；MC记录器2次，仅提供已知索引顶点，未执行skimage/diso/IGL。MeshArray只提供NumPy顶点的bounds/translation/scale，未执行trimesh采样。所有记录器与真实小组件计数分开。

没有完整DINO/DiT/MoE专家网络、上游网格生成、渲染或质量证据。0权重下载、依赖安装、推理API、GPU、代理与费用。原工具进程已跟到exit0；没有因等待重新启动测试。获取附加文件的首轮路径错误和两个读取越界已如实保留，改正后再读；截断的tree输出不算阅读。

## 写作与后续

家族专题和2.0带读修订到v2，新增[1.0独立带读](../hunyuan-3d-code-v1/candidates/paper-hunyuan3d1.md)。三篇各8节6题，共24节18题；5个显示公式严格KaTeX检查、5个本地链接检查通过。仍是研究候选，正式内容349+7没有增加，docs/labs未改，无本批网站构建或浏览器验收。

按[下一批合同](../hunyuan-3d-code-v1/adoption-next.md)补1.0三平面查询，然后2.0 Paint与2.1 PBR/RoPE/UV必要链，2.5未知保持未知，完成余下带读与原创完整实验。随后世界表示、翻译/专用、其他家族、17方向、Datawhale及全书公开验收继续。旧独立审阅和试听授权不扩用；私有备份，未公开或complete。
