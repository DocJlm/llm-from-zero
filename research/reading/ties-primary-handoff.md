# TIES 原始资料研究交接

完成日期2026-09-20。限研究；未创建1009正文、Lab、模型训练或数据/权重下载。全部输出仍为root待集成研究材料，不等于网站验收。

## 实际阅读

1. 核 arXiv 2306.01708 最新可获取v2（2023-10-27），与NeurIPS2023正式PDF逐页去空白文字相同，主读后者23页全文/附录/致谢/引用，覆盖13幅图14张表。实看页面图p2、4、6–10、17–23；其他纯文字页不伪记视觉检查。
2. 正式Supplemental.zip中的历史6页附录逐页文字及6张图均读，单独记录印刷页16–21，不当正式PDF的另一次阅读，也不混用表号。
3. 固定官方代码44e7891fc84f3de7e4caa52664cd864ca3715e91的12个文件全读，包括680行merge_utils、365行主入口、223行旧baseline合并文件、187行数据混合、四配置和16cell Notebook。其余仓库没读，未将下载归为完成。
4. 41条真实记录在ties-primary-reading.jsonl：23正式页面+6历史页面+12文件。source SHA与具体观察逐项保存；正式论文两种PDF不是两篇独立通读。

## 采用时最重要的条件

- 论文k表示保留百分比。官方topk函数则用第D−floor(D*K)小阈值且>=，常多留1项，绝对值并列留更多。教学若改成精确保留若干项须明说规则不同。
- elect是按带符号幅度总和；disjoint mean只除非零同号项数。三任务三坐标例的分母[2,1,2]，输出[3,3,−3]。
- 精确零和先以所有坐标符号多数回填；若全局仍零，代码的正/否则负分支选负值。论文简写没唯一规定这一边界。单坐标[2,−2]在固定代码中得−2；全零得0。
- lambda只放大任务增量再加base；TIES均值与Task Arithmetic求和的lambda不可直接对比。开发配方k20/lambda1由PEFT网格选择，不是完全免开发。
- 需要同底座/架构与正确坐标对应；同shape不足以保证。增量稀疏也不自动降低密集模型推理计算量。
- 效果可以退化：WNLI两种实验并非TIES最佳；论文承认总体仍可能弱于联合多任务训练。没有作者实验规模以外的质量/成本推广。
- Notebook的裸HF state_dict和带前缀remove_keys静态不匹配；主包装模型路径不直接受此结论约束。IA3公开config与论文训练条件不同，未公开覆盖参数保留未知。
- 具体数字冲突仅在采用时提示。T5-base无验证TA主表73.2/详细表73.9；OOD大模型TA主表32.3/详细表33.3，详细表列均值复算支持后者的印刷均值。不可擅改作者其他表。

## 已执行小检查

命令：

    .venv/Scripts/python.exe -B -X utf8 research/ties-primary-arithmetic.py

正式报告research/reading/ties-primary-arithmetic.json，SHA256为84a80e5965fb820ee9b736cd7dceec3a4e7be56ba71f6f73fae34a9eb733dd9b。

脚本SHA256为fcc568711e2f569f7c982eb7790efae8024bb3cc59ddd794ae1a612a1528e902。仅标准库Fraction原创oracle与现有Torch2.8.0+cpu探针，没有随机采样/训练。四个官方函数是从实际已读源码AST选取纯定义，未导入上游模块或main。

28个具名机制断言全部通过；包括7组质量方向/零和/分母原始反例、5组保留边界、lambda、置换和函数等价不等于坐标对齐。K1/100零秩异常、一维reduce异常被实际观察并保存，作为预期上游失败而非“已修复”。并未追求大规模检查数字。

protocol脚本真实在临时目录执行全报告，JSON与正式结果相同；默认未写临时目录文件；指定已存在报告被拒绝且原字节不变。protocol与records脚本均用独占创建，其正式输出已在，不要重跑覆盖；机制脚本默认stdout可直接复验。

## 文件与身份

- 阅读：research/reading/ties-primary-paper-notes.md、ties-primary-code-notes.md、ties-primary-reading.jsonl。
- 原创探针：research/ties-primary-arithmetic.py、research/reading/ties-primary-arithmetic.json；协议：research/ties-primary-protocol.py及reading/ties-primary-protocol.json。
- 获取/渲染/记录脚本：research/ties-primary-{acquire,code-acquire,render-supplement,records}.py；版本文件为research/manifests/ties-primary-{paper-acquisition,code-acquisition,supplement-render}.json。
- 原文和代码只存.references/ties-primary，不提交。formal PDF SHA c7ee1cfce4625f8a3008a7d1c62f08ac4d8d0816f3e699aab7899eb9b78469aa；merge_utils SHA8254578774972384be6acca82fd51f65cca165f14d150f208e6456a21ada6014。
- 获取时bundled urllib遇TLS验证失败，改用Windows curl Schannel正常验证；未禁用证书。partial clone树元数据正常、lazy blob checkout失败后用固定raw+Git blob校验。没有反复下载模型或执行ZIP代码。
- 获取manifest仍保留acquired_not_read的当时状态；阅读完成状态由后续reading ledger提供，不能因manifest历史状态误判未读，也不能让下载记录代替台账。

本批冻结清单由research/ties-primary-freeze.py生成，research/reading/ties-primary-freeze.json记录全部研究产物和每个缓存文件SHA；其中已下载但未实际查看的纯文字页PNG会标为rendered/not_viewed，并不冒充原图全读。

未决范围：没有读取所有上游训练器/评分器、没有真实权重/任务性能复现、没有重新核数据集许可证、没有阅读91篇被引论文。root转述DARE/MergeLM来源为协作线索，本包没有复读其源码或据此改动证据。当前任务范围已完成，无需扩展工具项目审计。
