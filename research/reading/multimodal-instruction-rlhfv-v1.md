# 1606采用阅读：RLHF-V的修订反馈、评分与数据合同

2026-10-15。作者阅读及限定CPU机制核查，不是独立审阅、训练复现或正式章节验收。采用目的是把同条件偏好、局部纠错、token权重与参考模型缓存讲清，不引入上游语料作为本书训练数据。

## 版本与阅读范围

[CVPR2024正式正文](https://openaccess.thecvf.com/content/CVPR2024/papers/Yu_RLHF-V_Towards_Trustworthy_MLLMs_via_Behavior_Alignment_from_Fine-grained_Correctional_CVPR_2024_paper.pdf)10页，印刷13807–13816；[独立补充文件](https://openaccess.thecvf.com/content/CVPR2024/supplemental/Yu_RLHF-V_Towards_Trustworthy_CVPR_2024_supplemental.pdf)10物理页。两文件全部文字及页图已读，包括公式1–5、图1–10、表1–7、正文参考条目、补充A–D及图中问答。参考条目不等于引用作品通读，作者着色不等于我们独立确认每个细节。

正文861,043 B/SHA-256 `f509f143dea1a2c230e4019e70b94c82fc4fc5e837f9911165b5dc75edbf3302`；补充1,072,495 B/SHA `6dceb72a0762c875bae21f00e7992f262075eb4ce5d98b033ec140ea9c3854bb`。网页工具读CVF返回403，普通公共HTTP请求`21980a`取得200HTML，按真实链接取得两PDF，渲染session46140由`90896d`确认exit0；不使用摘要替代正文。

[RLHF-V仓库](https://github.com/RLHF-V/RLHF-V/tree/3863e39d5f541db7e3725acd8131ab99221455dc)固定`3863e39d`；[Muffin实现](https://github.com/thunlp/muffin/tree/85d72b4b04035b6b1cf4168814739ae9e5e6e1dc)固定`85d72b4b`；[数据卡](https://huggingface.co/datasets/openbmb/RLHF-V-Dataset/blob/1d8e9804b59e9da64ad7b1e17d505869ab9b2ad3/README.md)固定`1d8e9804`。这些是本次选定快照，不是已证明的论文训练执行commit。RLHF-V README236行、数据卡96行的文字/代码/字段说明完整读，外链图片未另获取；Muffin只采用下表限定范围。原件与源码在`.references/`不提交，获取清单的`not_read`保留历史，当前状态另记ledger。

## 按阅读范围记录的判断

### 正文1–3页：偏好来自什么条件

图1从同图同问题的原回答到修订回答构成一对，不是把不同条件下的两个答案拿来排序。论文讨论整体排序时偏好维度冲突，并用局部修订减少无关语言变化。本书采用这个数据组织理由，不把其“最优回答”“消除偏差”等表述当作可靠性保证。人工修订仍需证据和质量审核；公式1的因素分解是解释框架，并没有给出能逐样本识别三个成分的可执行估计器。

文中约1.4k指输入样本，平均修订段数与回答词数是不同单位；不能用词数推token数，也不能把后续5,733条发布集等同论文实验集。问题来自既有指令数据和GPT-4生成的图像描述提示，待修订回答来自Muffin；这不等于每条答案都是GPT-4看图生成。

### 正文4–6页：算法与指标都要保留分母

公式5把未修改token权重设为1、修订token设为gamma，并除以两者权重和。它是改变后的响应评分，不能直接继续称为普通整句log概率，亦不能把原始DPO的等价推导原样移植为这个修改式的证明。归一化也不保证消除所有长度/语言偏好。裁剪可能移走答案证据，说明增强后需要重新核标签；不是所有裁剪都应禁止。

表1的MHumanEval对象列33.6到21.9，按旧值作分母约下降34.8%，绝对差11.7个百分点；All列74.7到55.5约下降25.7%。Object HalBench回答列50.5到12.2约下降75.8%。这些是原表算术，不能混成“所有幻觉下降34.8%”。五个benchmark也不意味着五套完全独立资料，MHumanEval抽取了另两个集合的题。

表2在通过caption字面词匹配选出的四类场景上比较对象幻觉，不是受控因果干预。图2展示特定数据/基座/评测下的样本规模趋势，不能推成“200条适用于所有模型”。不同模型骨干及历史商业模型结果只作为论文当时条件，不宣称当前排名。

### 正文7–10页：消融与定性图的边界

表3整体指标支持作者的主要观察，但各类别并非全都同方向：vanilla DPO的Number列、带裁剪方案的Object列不能被“全部变差”概括。图3保留本方法仍然存在的错误；减少幻觉与完全可信不同。相关工作、结论、致谢和两页参考条目均读，未顺带标为所引用工作通读。

### 补充1–3页：评测还有额外处理

图4按每个模型的幻觉数量排序后累计，条件分母是有幻觉回答；它不显示全部请求的成功概率。对更强模型蒸馏的表4只支持该设定的结果，不能推出任何更强教师都会损害学生。附录声明全参数可训练、10% warm-up；与下面当前启动示例的其他设置分别记录。

Object HalBench的补充定义将回答级分母限定为引入COCO对象的回答，并用ChatGPT抽取对象，不能仅称“全自动精确匹配”。MMHal-Bench在本论文中保留GPT-4信息性评分，幻觉由人评；与原benchmark使用方式也要区分。表5/6训练和评测提示字面无重叠，不证明图像、语义或预训练资料无泄漏。表7对象抽取提示中的“假设答案正确”服务抽取，不是事实验证；其中空JSON列表的括号写法也不作为本书格式合同。

### 补充4–10页：图中完整回答与评判

补充评测说明读至末段；图5–10完整问答通过页图读，文本提取主要只有图注。手势、象、街道、厨房和客厅实例展示短答扩写、场景联想及对象/位置错误。部分着色依赖作者对模糊细节的判断，没有另外调取原图重新标注；本书不用这些图直接当不可争议的训练真值。图7/8是同一案例续图，不当两份独立输入统计。

## 所读实现范围与采用决定

| Muffin文件 | 实际已读行 | 采用观察 |
| --- | --- | --- |
| `muffin/train/train_muffin.py` | 62–104、174–302 | 参数默认、两路数据与collator；diff在去首token后的已padding IDs上做，随后用label mask排除非目标；未执行该collator |
| `utils/diff_lib.py` | 1–7、72–84、113–178 | SequenceMatcher匹配块小于3可被丢弃；修改映射只接收两侧都非空的区间，不是人工片段标注原样回放 |
| `muffin/train/trainers.py` | 1–20、83–251 | shift后的mask、sum/mean开关、两路参考与policy一致加权；可选SFT混合权重及NaN检查，不等于整个Trainer已测试 |
| `muffin/data/datasets.py` | 1–85 | 同图同问题构造chosen/rejected；`text`需JSON解码；缓存依据文件名存在与否读取，未核内容身份；远程数据加载未固定revision |
| `muffin/train/train_utils.py` | 77–245、247–276 | 同一预处理图供两路，图像占位展开、mask/截断与模板dispatch；未读旧模板前部helper，不声称所有模板路径已核 |
| `muffin/eval/muffin_inference_logp.py` | 1–284全文 | 自回归shift、chosen后rejected拼接、参考逐token值缓存及有序分片聚合；真实推理/CUDA/分布式未执行 |
| `script/train/run_RLHFV.sh` | 1–65全文 | 参数传递，单节点8进程、每进程batch1、累积1的示例设置 |
| `script/train/ddpo_muffin_PATH.sh` | 1–89全文 | 设置全参数训练/FSDP/2048上限、3% warm-up与外部评分开关；未执行shell |
| `readme.md` | 222–228 | 仅许可小节，badge与研究用途说明需一起看，不能据徽标扩大授权 |
| `muffin/data/data_processors.py` | 未读 | 获取后发现当前HF偏好路径不需要其旧TSV处理实现，未扩查 |

原仓库README命令传入gamma1.1、beta0.1、`use_average=False`、`token_weighted=True`；按已读两级脚本和Trainer，这是加权求和示例。论文给gamma5/beta0.5，公式5是加权均值；源码dataclass默认gamma3又是另一层默认。记录三者区别，不称当前README命令复现了论文设置。未知的历史实际运行配置保留未知。

参考缓存保存逐token值有利于重算不同聚合，但现有读入路径只凭`ref_name`与长度，不能防止模型、模板、图片或token变更后误用旧缓存。本书缓存键必须绑定完整身份。这个结论来自限定静态路径；未在真实缓存/模型上重现。

数据卡说明`origin_split`包含生成模型和题型等元信息，不能直接当train/dev/test。卡片当前总数5,733是作者声明，未下载parquet逐行核数。README顶端BSD徽标、后部Apache徽标及研究用途限制不一致，所查两个树也无根LICENSE文件；本轮只研究方法，不复制上游训练代码/数据进入Lab102。许可说明不是法律意见或重新授权结论。

## 限定CPU探针与真实结果

先保存作者输入及手算预期`instruction-rlhfv-probe-v1/reference.json`（`18c001`，SHA `ca1376142d5de82edd33bdb569bb30821607c6a558d20d1586d831621efa1232`），再创建探针。只从三份已读源码AST提取11个纯函数；没有导入上游module、读取语料/图片、调用分词器、collator、模型、Trainer或网络。环境Python3.13.7/Torch2.9.1+cpu，float64；版本导入句柄34773由`99e945`确认结束。

`c11dca`实际10项通过，`b60300`完整读结果：长匹配夹住单替换时标出该位置；纯插入/删除返回两侧空修改索引；长度2的共同片段在阈值3下会并入修改区，阈值1对照只标真正替换。没有额外修订权重不等于完全没有学习信号，未修改目标仍权重1。

权重1/5、logp -2/-4得到权重分母6、总和-22、均值-11/3；shift与mask排除了提示/padding。作者指定logits的两个有效目标概率0.75/0.25得到总logp `log(3/16)`；这不是模型预测。参考相对margin0.5得到loss约0.474077。beta0得到log2且策略梯度0；零目标的加权均值函数返回NaN。另读Trainer会检查NaN后退出，但没有执行该训练循环，不说完整链路已正确拒绝。

报告7,168 B/SHA `8909b0674af727e0a8827ce7fe5c69d42e9b5b91e3e1e10464b2de8fa9f04943`。这里的通过表示预期边界/缺口确实复现，不是上游训练验证通过。没有预训练模型结果、GPU/API费用或新增Datawhale唯一全文。

## 本章采用与未完成项

[偏好子合同](multimodal-instruction-preference-contract-v1.md)已写同条件两路、显式片段、真实token映射要求、三种评分、pair分母、缓存身份和失败类别；[六份原创候选](multimodal-instruction-preference-candidates-v1.json)写完整题句/两答案/证据规格/局部字符区间，并保留一份维度冲突待复核例。

来源范围已足以支撑本章的视觉偏好教学，不继续扩查上游服务、GUI或完整训练仓库。下一步补齐39条SFT主记录和原创图片规格，使六候选的证据成为可查看原件，再冻结Lab102完整输入/预期并实现。当前1606正文、Lab102目录、真实token映射和完整训练协议仍未交付。

阅读证据：正文1–3 `b61aaf`、4–6 `a0c17e`、7–10 `03ccc5`；补充1–3 `d81424`、4–6 `4da78d`、7–10 `be4758`，均文字和同批页图。卡片/README `517968`；源码`369c7b`/`be32ab`/`73318b`；`83a393`核行数及RLHF-V README Git blob。搜索命中只作定位，未读文件仍标未读。
