# 混元2.1：PBR、3D RoPE、材质导出与独立带读

2026-10-25，父`ad16bf61`，上一轮是实际进展，当前Goal active。本批核查2.1的采用链并新增独立带读，仍无完整原创实验、2.5独立带读或新正式页。

[manifest](../manifests/hunyuan-3d-pbr-v1.json)共25锁：20份82920d643c0dc2f7bfd7255f45f62d386edfe60c Git文件、4份0b94677654c57bb9a6b6845cd7b704ccf551d327 HF配置、1份Khronos规范HTML。19全文、4部分、1未读、规范仅选定段落阅读。逐文件实际范围见[jsonl](hunyuan-3d-pbr-v1.jsonl)和[笔记](../hunyuan-3d-pbr-v1/reading-notes.json)。原形状源码、四报告、许可阅读复用不重复计数；0新Datawhale或论文全文信用。

## 采用结论

PBR有albedo/MR两路，各自77×1024条件词元。参考查询只从albedo取，实际RefProcessor共同QK、分支V/out，不能把报告“共享输出”概述解释为复制同一最终张量。多头V先连通道后分头与逐材质分头并不等价，原始打包方式及小例结果保留，未据此判断预训练画质。

3D RoPE实际在跨视图MA前旋转Q、K，V不旋转；通道按3/8、3/8、1/4分给三轴。位置图分块量化成体素索引。嵌套cache在denoise开始新建、随后各步共享，区别于2.0的局部kwargs。半精度位置图原地置零会影响后续金字塔层，原创实现应读取不可变原图并保留独立有效掩码。

三路CFG的两段差值使用相同系数，默认rescale0时中间ref支代数抵消；主wrapper未传方位角，视角增益默认全1。训练材质是扩散v_prediction，目标不等于形状Flow的x1-x0。双参考灯光损失、冻结规则已核；同train/val示例、错误配置模块路径、独立随机图层增强、dropout错键保留为边界，未宣称上游完整训练已跑通。

选角先六基础、再以新增可见三角面积比大于1%补充，共30候选；demo上限6不追加。两路实际RealESRGAN放大，render2048、texture4096但保存降半；主resize仅遍历字典长度2的问题也记录。MR内部R金属/G粗糙，主导出拆成JPG灰度图写OBJ/MTL再调用Blender。独立辅助函数才直接打包G粗糙/B金属；该辅助通过不证明主GLB材质正确。

glTF的通道与颜色空间依据[Khronos规范选定材料段](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#metallic-roughness-material)：底色RGB使用sRGB，MR使用线性数值、G粗糙/B金属。未通读整份规范或执行Blender导出。

## 实际运行与产物

[pbr-checks-v1.json](../hunyuan-3d-pbr-v1/pbr-checks-v1.json)保存30项通过及源/AST摘要：2次RefProcessor、3次PoseProcessor和1次ImageProj数值前向，2次autograd，0优化更新。processor使用原创小Torch投影载体；线性层和SDPA真实执行，未伪称Diffusers Attention/UNet整网。

两头V布局对照最大差30.7719，一头约7.63e-6；这些是指定小张量两种计算方式的差值，不是误差率或质量分。粗层位置索引从全新图得到[8,8,8]，在原地改动的细层之后得到[0,0,0]。另有两次选角记录器、MR getter、PNG通道打包、OBJ文本、冻结和v目标/CFG检查。五种明确reshape适配分别说明，没有调用rasterizer或完整材质生成。

4个原创夹具（两灰度PNG、合并PNG、OBJ文本）有摘要，数值回读通过，不是神经媒体。无新权重、依赖安装、GPU、推理API、代理、费用。全部启动进程已终态，未重复运行神经检查。

家族候选更新v4，新增[2.1独立带读](../hunyuan-3d-pbr-v1/candidates/paper-hunyuan3d21.md)；1.0v2/2.0v3保持字节复制。四篇共32节24题、7公式、9本地链接通过。正式349+7、docs/labs不变，无本批站点构建或浏览器验收。

按[下一批合同](../hunyuan-3d-pbr-v1/adoption-next.md)核2.5必要一手范围、完成独立带读与原创完整实验，再世界表示及所有原定范围。旧审阅试听不扩用；持续私有备份，未公开/complete。
