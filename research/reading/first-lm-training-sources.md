# 701–702 / Lab 30：来源、实际阅读与作者检查

日期：2026-09-20。此次仅写两篇研究草稿、Lab30 和本组维护记录；不改 docs、共享构建/导航、依赖，不部署。案例、语料、训练流程和核查程序独立编写，直接复用本书 Lab28 原创模型定义，没有复制 easy-vibe 选题或第三方教程正文。

## 实际阅读范围

### 新核官方接口

1. PyTorch 2.8 `AdamW` 固定版本 API 页：实际读算法、参数、实现选择说明、load_state_dict、state_dict、step、zero_grad及页面方法说明主体。写作用到的是算法/参数与序列化合同；不把该页链接的 AdamW、AMSGrad 原论文记为已读。URL：<https://docs.pytorch.org/docs/2.8/generated/torch.optim.AdamW.html>。版本目录2.8不是Git commit；本地实际包2.8.0+cpu。
2. PyTorch 2.8 `clip_grad_norm_`：实际读完整 API 主体（签名、范数合并、原地修改、参数、非有限值与返回总范数）。首次工具摘要未包含后半段，随后重新打开补全，才用于说明。URL：<https://docs.pytorch.org/docs/2.8/generated/torch.nn.utils.clip_grad_norm_.html>。
3. 官方 Previous Versions 页：只核 v2.8.0 部分（OSX 及 Linux/Windows CPU wheel命令，含相邻ROCm/CUDA条件），不标1975行整页通读。URL：<https://pytorch.org/get-started/previous-versions/#v280>。本次未实际安装任何包；README的Windows/Linux固定+cpu与macOS差别来自这一段。

### 本书已有实现与知识合同

- `labs/28-transformer-block/decoder.py` 全文实际阅读，另读该 Lab README 全文。复核 CPU/float64、Config、无 Dropout/无KV/无额外padding mask、BTV、已错位标签、原始 logits、learned absolute positions、初始化std0.1、参数公式。锁定 SHA256 `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`，新实验只读导入，不修改源文件，也不向其目录写pycache。
- `labs/16-validation-checkpoints/validation_checkpoints.py` 全文实际复读，特别是RNG最后恢复、序列化基本容器、优化器状态深复制、数据排列/游标、eval前后训练模式保护。Lab30重新组织为同步片段采样器，没有照搬含DataLoader的系统；本例无worker或异步队列。
- 第606章 `decoder-block.md` 读取frontmatter与开头接口，未在本轮重新全文通读；第504章 `next-token-objective.md` 读取约40–150行标签错位、教师强制、BTV和padding段；第506章 `perplexity.md` 读取开头至约210行（有效目标加权、PPL单位、边界和窗口）；第505章 `sampling.md` 读取frontmatter与开头；第411章 `checkpoints-and-resume.md` 读取frontmatter与开头。只是为了知识衔接，不新增教程全文完成数。
- 原 `torch-checkpoints-notes.md` 实际复读已记录的 PyTorch2.8 serialization、torch.load、randomness、Optimizer.load_state_dict 等范围。新正文沿用这些真实核验，不把本次阅读旧笔记伪记为再次阅读全文。
- 原第506章固定 Transformers perplexity 文档来自根代理已核来源；本次读课程相应内容，用的是协作已有依据，没有亲自重新通读该上游网页。新实验全部指标由本次实际运行和独立公式复算。

没有在本轮找到 nanoGPT 本地 train.py 预想路径；没有将搜索失败写成已读，也没有为本章新增 CS336/nanoGPT 阅读完成数。本书其他原理章节已有它们的固定来源；本任务没有必须依赖未读脚本的实现。

## 数据与实验固定顺序

先写设计与24篇语料，再按固定16/4/4划分建立train-only字符词表。V实际283，没有按设计预算V≤256删字；N实际44608，四份float64参数形状张量1427456bytes=1.361328125MiB，只是条件算术，非峰值实测。

先执行20步工程试跑，确认有限损失、速度和文件合同。试跑后发现 `report(include_test=False)` 原先会先计算测试unigram分数再从结果删除：虽然未用于选择或展示，仍不符合短运行不评测test的清楚合同。因此只改报告控制流，`baselines(..., include_test=False)` 从计算前跳过test。没有修改数据、模型、seed、学习率或步数。试跑输出保留原SHA，不再用当前严格SHA规则恢复它；正式数据和所有正式输出来自修正后的代码。

正式200步及77+123对照只运行一组预定配置。单线程CPU计时2.2085416秒包含两条训练路径与最终报告，不含Python启动；速度不外推设备。然后独立复核保存文件，不追求生成质量。主模型在60步验证最低，200步训练继续下降而验证回升；六条固定生成完整保存，无挑选美化。

训练782有效目标，validation194且UNK20，test198且UNK34。UNK是有效标签，不是ignore；第60步验证NLL5.026523420956737，最后train0.1899365078365401/validation5.651027960705132，选定模型test5.356824342174939。PPL口径含EOS且有损UNK映射；不称通用中文能力或聊天效果。

## 实际检查

1. **26组行为测试**全部通过，覆盖split/vocab/OOV、目标完整性/文档边界、right-padding causality、ignore gradient、实际更新、token均值、基线、末小批、跨轮samplerRNG、状态错误、完整与重复恢复、遗漏optimizer/cursor反例、eval/generate对训练零扰动、EOS/UNK/crop、数据/配置/输出错误。
2. **6个独立正文Python块**在项目根目录以独立临时文件/子进程实际执行，全部通过；没有手填输出。读报告代码检查的是报告内部关系，正文明确这一限制。
3. **独立指标验证**重新读原始文档构造词表和目标、重算unigram，直接从保存tensor独立写LayerNorm、QKV attention、FFN、erf GELU和log-sum-exp NLL，没有调用Lab模型forward/evaluate/baselines来得出指标。对best validation/test和last train/validation与正式结果一致，误差容限2e-11。
4. **实际磁盘恢复**打开正式step-77.pt，训练123步后与last.pt完整state相同，包括Adam矩、采样器、RNG、history/evaluations/best；再从同一个decoded对象恢复，验证没有tensor别名污染。遗漏优化器的第78步最大参数误差0.005134866306135272，重置游标误差0.0019337123201712686；这两个是软件反例，不是候选模型选择。
5. **不同cwd命令**从系统临时目录、绝对脚本/检查点路径、相对新输出目录实际运行77→78；其完整状态与正常调用一致。第二次同命令拒绝已有输出，未覆盖正式目录。
6. **作者审读与答案**两章全文审读、12题逐项核算，模型参数/字节、目标、PPL、平滑、已知/未知加权与恢复边界均已检查；脚本只数12个details容器，不能把这个计数当作答案正确性证明。自动比较六条生成引用与正式report逐字一致。根代理已独立读完两章和12题；网站与绘图由root接手。

维护记录：`first-lm-training-validation.json` 保存正文块、26测试完整输出与内链；`first-lm-training-independent-validation.json` 保存复算/不同cwd结果；两个验证器默认不写文件，可显式新输出，拒绝覆盖。

验证器初稿曾把Python块里的`#`注释当一级标题而失败，仅修正剔除代码围栏后的标题检查，再运行通过。未改变已冻结主程序/正式输出。

## 未做与范围边界

- 未做GPU/MPS/多卡、混合精度、异步数据加载或长上下文训练。Lab28严格CPU/float64合同不能靠`.to("cuda")`自动解除。
- 未做通用聊天、问答正确性、真实读者分布、外部benchmark或多个随机种子统计。24条同主题原创文本不是IID一般中文语料。
- 当前网络没有Dropout，缺global RNG不必然立即改变前向；仍完整保存global state，并实际检验private shuffle RNG跨epoch有影响。不同硬件或版本没有bitwise承诺。
- 此例200步固定完成，验证挑60只是已测快照中最优，不是执行了patience早停，也不能称全步数范围理论最优。
- 所有试跑、正式运行和校验均保留原始结果；没有覆盖、回填或伪造曲线。
