# 1207 内核/Triton 一手研究交接

2026-09-20。本轮获分配的有限研究已完成，**没有实现或执行实验，没有改正式章节、Lab、Git或公共清单**。Triton上游缓存只在 `.references/training-systems-triton/`，不提交；可私有备份本前缀的研究记录。中途按root安排完成1206独立章审后恢复本项，acquisition.md保留初始盘点时点与最终阶段的区别。

## 交付

- `training-systems-triton-acquisition.md/json`：获取过程与19个上游文件的URL/字节/SHA，20个论文派生文本/图片另列，不拿派生视图增加独立来源数；包含API403和PDF工具回退记录。
- `training-systems-triton-reading.md`：实际完整/局部范围、逐页论文观察、继承Datawhale交接与未覆盖边界。
- `training-systems-triton-notes.md`：现代索引、mask/stride、融合/搬运、归约精度、分块复用、benchmark/autotune调用关系，注明上游注释与实际实现差别。
- `training-systems-triton-design.md`：不执行的CPU最小三组及完整GPU有限设计，教材新手链与六题方向；需要后续单独分配实现，并非已有结果。
- `training-systems-triton-freeze.json`：上述6份记录、19份上游原件、20份派生阅读视图以及5份继承交接的最终文件身份。freeze不包含自身SHA，交接后以工具实际读取值通知root。

## 版本与实际阅读

1. 原论文 [Triton: An Intermediate Language and Compiler for Tiled Neural Network Computations](https://www.eecs.harvard.edu/~htk/publication/2019-mapl-tillet-kung-cox.pdf)，MAPL2019，10页全文；所有页面渲染已看，图1–11、表1、Listing1–8均覆盖。该原件无附录，第9–10页为参考文献，读引文条目不等于读完被引论文。历史C-like前端/LLVM扩展与现代Python/MLIR严格分开。
2. 官方 [3.4.0发布](https://github.com/triton-lang/triton/releases/tag/v3.4.0) commit `c817b9b63d40ead1ed023b7663f5ea14f676f4bc`；三个教程全文、autotuner.py全文、README/许可全文。testing.py/JIT/backend/language只按台账明确行段读取，没有审全编译器。
3. [PyTorch2.8版本文件](https://raw.githubusercontent.com/pytorch/pytorch/ba56102387ef21a3b04b357e5b183d48f0afefc7/.ci/docker/triton_version.txt)为3.4.0，但[CI pin](https://raw.githubusercontent.com/pytorch/pytorch/ba56102387ef21a3b04b357e5b183d48f0afefc7/.ci/docker/ci_commit_pins/triton.txt)为`11ec6354315768a85da41032535e3b7b99c5f706`。研究采用发布提交，不声称与CI pin逐字相同或已验证安装组合。
4. 本次官方latest为 [3.8.0](https://github.com/triton-lang/triton/releases/tag/v3.8.0)，2026-08-28，commit `c01b6774b1865984607d89d89d3a10833de92037`。仅定点核发布入口与前端/后端部分演进说明，未逐PR复核、不升级本书快照。

## 写1207前最值得保留的结论

- program、逻辑tile、CUDA线程/warp不是同一层编号；mask要保护实际load/store，归约还须选择正确的无效lane值。软最大补−inf与K点积补0的理由必须解释。
- 官方softmax允许program跨行循环，首个原创GPU例可明确简化为一行一个program；列stride为1的限制不能遗漏，输入全有限/正列数合同避免无定义的空行与全−inf情况。
- softmax搬运表为元素数，须乘元素字节；当前benchmark只测Triton/torch.softmax，旧Torch JIT评论不能采纳；allclose也不是逐位相同。
- 矩阵M/N环绕只保护读取，输出仍须真正坐标mask；K尾块填0。grouped的90/54是图示复用关系，不是实测事务或确定硬件顺序。FP32 accumulator不决定输入乘法精度，dtype与dot配置须分开。
- JIT warmup默认不启动目标用户kernel，benchmark warmup会执行。3.4 do_bench默认mean，且先1次调用+5次估计，再按毫秒生成重复次数；文档默认median说法与实现不同。调优未命中还会对每配置重复benchmark，最后再调用所选配置一次。缓存key/配置/环境属于成本身份。
- 三份官方教程末尾均直接跑基准，不可为“取函数”直接import；它们的测试/形状guard也不等于本书完整正确性合同。历史论文若干打印清单不宜复制成oracle，具体位置已记notes。

## 实验范围与未完成项

CPU预设计只有V/S/M三固定组、63有效输出，S合计最多30次标准库exp。验证逻辑地址、mask、唯一写入与解析数值，**本轮一次也未执行**。不验证Triton后端、GPU性能、精度路径或竞争。

GPU预设计固定三算子各两shape；6次编译warmup请求可能命中缓存，不等于6次新编译。正常完整路径包含12次正确性目标操作和90次预热/计时目标操作，总计102，其中Triton与PyTorch各51；辅助设备操作另列，PyTorch底层kernel数不能直接当51。不开默认autotune、随机搜索或完整横轴基准。明确FP32 softmax、可精确表示FP16矩阵参照、布局/有限值/输出哨兵/误差、原始时间、失败后保留已发生量和拒覆盖。

后续需要root决定：CPU三组是否合为Lab69、GPU部分是否保留仅设计、1207实际章节长度与矩阵扩展深度。本交接不要求先完成新GPU测量才写清机制，也不默认新GPU费用。没有backward/整模型训练对照，不能把前向kernel示例当成完整训练替换或质量提升证据。

本轮额外检查只有标准库读取/哈希/AST目录、已有PDF渲染与图片查看；0依赖安装，0Torch/Triton导入，0模型、训练、benchmark、GPU指令测试或故障注入。未执行绘图/上游CLI，无网站/移动端验收声明。
