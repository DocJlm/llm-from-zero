# Lab121：从原始语料组织一项小语言模型研究

**当前阶段：数据准备、CPU训练/恢复、公开语料获取/转换与独立重建已完成。固定公开子集没有精确副本，按协议停止本次去重效果比较。** 单卡/多卡入口与完整设计已写入，通信执行仍需相应后端验证；首次Gloo初始化失败原件已保留。完整合同见`research/reading/small-lm-project-design-v1.md`、`profiles-v1.json`、`training-contract-v1.json`和`distributed-contract-v1.json`。1707八节正文、六题完整答案、两处保存证据互动和读者包已接入网站，并完成对应的构建与浏览器检查；整书首版尚未公开。

研究问题是在共同模型、目标呈现预算和确认材料下，比较保留训练精确副本与去重后的表现。现有原创材料与短程CPU运行用于检查工程行为，尚未得出哪种条件更好的科学结论。

## 已有材料与入口

- `data/author-v1/`：24篇原创短文、12来源组及6个故意训练副本，原始共30条；test只是工程角色，作者已观察过。
- `prepare_v1.py`：标准库原件校验、有限规范化、来源组检查、精确去重/跨split重复暂存、两条件流和共同评测材料。
- `verify_prepared_v1.py`：不导入生产程序，从原始字节独立重建规范正文、代表、分组和token流。
- `test_prepare_v1.py`：具体行为和异常检查，包含Unicode、完整目标覆盖、两种副本边界、非法输入和不覆盖原输出。
- `profiles-v1.json`：评分前冻结的结构、优化、目标预算和恢复设计；其中pending字段保留当时状态。当前实现范围与更精确的学习率/基线定义见`training-contract-v1.json`、CPU说明及真实结果，不能把旧pending字段当作当前进度。
- `source-lock-v1.json`：公开扩展的固定TinyStories入口与文件身份；不随包包含上游完整文本。
- `model_v1.py`、`train_v1.py`：原创decoder与受限CPU训练，保存完整状态，恢复须匹配数据/配置/代码/环境身份。
- `test_training_v1.py`、`audit_cpu_v1.py`：因果性/参数/计数前置检查，以及真实连续与恢复对照、拒绝条件、保存权重的独立算式核对。
- `public_data_v1.py`：完整源下载/校验、固定故事前缀、来源偏移与hash分桶；见[公开语料说明](PUBLIC-DATA-README-v1.md)。
- `train_distributed_v1.py`：单卡与DDP入口，区分最多4次的原创材料工程检查和有冻结材料的研究；见[分布式设计](DISTRIBUTED-README-v1.md)。入口存在不表示CUDA/NCCL已通过执行验收。
- [CPU阶段说明](CPU-README-v1.md)：连续12与5＋7恢复的命令、真实结果和局限。
- `generate_v1.py`与`generation-plan-v1.json`：读取既有最终检查点，保存全部固定提示的字节、上下文和采样轨迹；见[生成说明](GENERATION-README-v1.md)。
- [项目报告](PROJECT-REPORT-v1.md)：把实际CPU结果、公开材料停止、通信失败、八份生成和资源边界放在同一份报告中。

## 现在可以运行的命令

Python3.12或更新版本，只用标准库。从项目根运行，输出目录必须不存在：

~~~powershell
python -X utf8 labs/121-small-lm-project/prepare_v1.py --index labs/121-small-lm-project/data/author-v1/records.jsonl --output labs/121-small-lm-project/results/my-data
~~~

再用独立程序读回，审校结果保存在准备目录外的新文件，避免它成为未列入数据清单的额外成员：

~~~powershell
python -X utf8 labs/121-small-lm-project/verify_prepared_v1.py --index labs/121-small-lm-project/data/author-v1/records.jsonl --prepared labs/121-small-lm-project/results/my-data --output labs/121-small-lm-project/results/my-data-audit.json
~~~

生产程序不读取任何预期答案文件。检查器与独立验证器各自保存真实输出；上面的数据阶段只用标准库。CPU训练另需PyTorch，不需要预训练权重。

## 数据决定怎样发生

1. 检查唯一ID、来源组、角色、原路径与SHA。来源组跨split拒绝；非法UTF-8或空正文不静默吞掉。
2. NFC、CRLF/CR转LF、仅删首尾LF。保留其他空白；原SHA和规范正文SHA不同字段。
3. 同规范正文精确分组。跨split重复整组暂存；其余代表取最小ID，与输入行顺序无关。
4. train-retain保留全部剩余训练副本；train-dedup每正文保留一份。validation/test各自精确去重，两臂共用。
5. 每文档编码为BOS、UTF-8字节、EOS，再形成小端uint16流。输出文档偏移和身份，不能把整个二进制流当成一个未知来源字符串。

词表固定259项：0—255为字节，256/257/258分别为BOS/EOS/PAD，不学习词表且无UNK。对规范化文字可逆，不意味着能恢复规范化前的原字节。字面`<|endoftext|>`不变成内部特殊ID。

训练设计采用固定大小流窗口，允许跨文档历史且预测边界标记；评估则按文档及固定context切块，每个字节与EOS恰好计一次。字节NLL与EOS损失分开，PAD不作目标。两种角色的上下文约定须在正式正文中解释，不能说成无限文档上下文。

## 如何读准备结果

每个角色有JSONL正文、u16流和偏移记录，另有tokenizer、report和manifest，共15文件。report保留每条原来源、组、split、原/规范身份与处理决定；manifest核本次输出字节。

人工构造的副本使训练两条件不同。数据计数只能证明准备流程的行为，不能证明去重提升模型质量。不同split不共享检测到的精确正文，也不意味着解决全部近重复、相同生成提示或语义污染。

缺少某个split时程序拒绝生成可训练包，而不是写一个测试0分。要试自己的材料，建立新原始目录和元数据，不覆盖作者材料。

## 效果研究停止与尚待执行的硬件检查

公开子集经独立核对为训练15,902、验证4,098、确认2,000篇，retain/dedup训练流逐字节相同。`research/small-lm-project-public-intake-v1/study-material.json`记录停止决定；真实研究CLI和实际字节流门都拒绝该退化比较。预定三seed/两臂未运行，不把零次效果训练写成六次实验，也不从中推断去重无效。

CPU连续12与5＋7恢复已经实际通过，证据在`results/cpu-stage-v1/`。多卡首轮在进程组建立前失败，完整分布式恢复尚未验收；六项单进程算术/计数/身份/条件检查不能替代通信检查。GPU/NCCL、容量及性能需要有相应后端的环境执行预定短程检查；不默认租卡或运行完整研究训练。

固定提示生成与综合报告已完成，八份输出全部保存且独立重放，均未通过严格UTF-8，未增加训练或挑选流畅样例。正式课程位于源码仓库的`docs/zh-cn/course/17-independent-research/small-language-model-project.md`，实验页位于`docs/zh-cn/labs/small-lm-project.md`。本读者包提供运行资料，未包含离线整站。2026-10-20的`PROJECT-REPORT-v1.md`保留当时状态；其中“继续制作正文”等后续安排已由上述正式交付接续，原实验结果和未执行的硬件研究边界不变。
