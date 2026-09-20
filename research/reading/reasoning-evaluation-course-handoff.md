# 1112《怎样相信一次推理训练的改进》作者交接

2026-09-20。状态：完整候选已稳定，根代理已全文初审；等待另代理独立审读及正式页/浏览器验收。未修改 docs、labs、Git，没有部署。候选第8节已经采用真实Lab65结果，无待填段落。

## 完成内容

`reasoning-evaluation-course-1112.md`：43,275字节，521行；八节、六道完整折叠答案，13个展示公式块+65个行内公式。拟正式ID `course-evaluating-reasoning-training`，URL `/zh-cn/course/11-reinforcement/evaluating-reasoning-training`；part与本编统一为“第十一编 · 强化学习与推理模型”。正文内链含1010、1104、1106、1107、1108、1110、1111，其中1108/1111由root同期接入。

章节从学习助手的奖励上涨入手，拆开格式/终答分量、移动题目分布、组内优势、失败分母、长度和三种KL归约；然后解释检查点与候选答案两层选择、配对与三类随机性、预算明确的消融、来源污染和旧能力。1010已讲的通用评测只承接，不重推其置信界或混旧数据梯度。

第8节按真实报告写：29/48组有不同奖励、116/192回答优势非零、24次实际参数变化；首步KL为0且新Adam，梯度非零而loss近零；四次验证均6/16且NLL递增，选择SFT起点；旧复制起点已只有2/6；最终只有去重的一份起点权重测试，算式6/16、新数字复制0/2。半轮恢复吻合与没有验证改善并列，不把恢复当第二训练seed、检查数当模型准确率，或将起点已有复制错误说成RL新遗忘。

## 本轮来源与执行

实际阅读明细见 `reasoning-evaluation-course-reading-scope.md`。完整读本编方案及现行1107、1110、1010；继承各自已有一手研究，不冒称本轮重读完整论文。新定点原页仅R1 v2第36页TXT+PNG及第40页TXT。Lab65完整读交接/README，报告只做采用字段的结构化阅读与保存关系核对，不全文人工审计1.7MB数组，不重审/执行作者模块或反序列化检查点。

唯一一次算术调用是 `research/reasoning-evaluation-course-check.py --output research/reading/reasoning-evaluation-course-check-v1.json`（使用项目Python 3.12.10，命令完整记录在scope）。退出0，六组预先固定的手写假设算术通过；另只读核四项采用Lab65产物的字节/SHA、四验证点、首末更新归约、保存计数、选择身份与两条实际错答。不是新实验，不重跑Lab65的12组检查。输出独占创建，重跑必须另给新路径；本任务不要求再次运行。

静态只核八节/六答案/公式定界符及已存在或root已分配的正文内链，未调用KaTeX、VitePress或浏览器；正式排版仍由root验收。本章无新模型、训练、采样、FD/autograd、GPU/API或统计显著性结果。

制作中的两项元数据错误已经在首次检查及当前冻结前纠正：part补齐“模型”；2408.03314v1题名改为准确的 *Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters*，删除题名占位说明。该纠正没有修改原来源或任何Lab数值。

## 稳定文件身份

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `research/reading/reasoning-evaluation-course-1112.md` | 43275 | `411e66394c5d321adcc4e33f0ee4513d12756d6fdecd1516e32f5f5d45edb1db` |
| `research/reading/reasoning-evaluation-course-outline.md` | 4754 | `3b98dc471dbc5d508d78581f022b73543443a30386d5498c02cc307669a37abe` |
| `research/reading/reasoning-evaluation-course-reading-scope.md` | 6400 | `f4ea6078e2f4085071b8103b9bec6d6fd3254c03c3731ee0e33c774cf9ed7b97` |
| `research/reasoning-evaluation-course-check.py` | 13786 | `dcb8ef2a5404ef945b62e7303b594a7d1cb3d9c5151b431ce21df7524ce0fe37` |
| `research/reading/reasoning-evaluation-course-check-v1.json` | 14727 | `4e72cb20e1a280513ccc60f74f499ea99bf54c86bfd477b8b6e748236d035229` |

所采用Lab65稳定交接SHA为 `af0b9295852039a8d6a6631217fcda87db016dec195caa2b5f9c10f4bd1881fa`；主报告 `9aaa8202369eb0685b5b69665bd60ea1be2da77dcdcd647bc5b19cc25866674f`；最终报告 `87cc7e396018578964265bb7270d6258c62272a7c263c67e493dc9ebd53822a8`。采用产物及14项阅读来源的完整身份在检查JSON，不扩查整个41产物数值包（root已承担该核查）。

root已开始从当前候选接入正式页并分配另一代理独立审稿。此后若需内容修改，先保留本候选字节和本次检查身份，再做有说明的修订；不回写Lab65数值，不把排版候选与同URL正式页计成两篇课程。
