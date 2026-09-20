# 1308推测解码：制作与接收进度

2026-09-21，root。上一批1306/1307局部接收与网站记录已push至b54089e；本批接着制作1308。总goal保持进行，仓库完整首版前保持私有，草稿和研究分批备份。

## 资料与亲读范围

先全文读取 `reading/inference-speculation-intake.md`，确认原MTP/DeepSeek/MiMo/Kimi及Lab49的复用边界。只继承已有报告，不重跑Lab49，不把旧联合表反例说成随机接受/拒绝实现。

两篇新原文分别由kl_independent_review与olmo_lab_review全文研究：

- 2211.17192v2：13页全部文字及PNG，图1–5、表1–5、Algorithm1、附录A.1–A.5与参考文献文字。PDF SHA `8967e2daab74178b8a73a6f0b0780c5cbb40f9f6dcbd5c456b24a89c128c52ed`。
- 2302.01318v1：11页全部文字及PNG，2算法、2表、1图三面板、补充证明及参考文献文字。PDF SHA `ffa03c6ae46f3122570bacd7da358cae8659b6421162bbc25088622fd4889c37`。

完整范围、原件与逐页身份见同前缀notes/reading.jsonl/manifests。引用条目不计被引全文，下载和提取不代替通读，无新源码库或模型下载。

root全文读取两篇中文研究笔记；直接阅读fast v2物理2–5/11页文字，查看3/11页PNG；sampling v1物理2–7/10–11页文字，查看3/4页PNG。后者公式提取有乱码，只用已看图片的算法段及代理完整原页核对记录解释相应符号；不将root局部阅读署为两篇全文亲读。初次读取一个猜错的1301路径失败，随后rg定位request-lifecycle.md并读其元数据，失败不计读。

采用严格接受/残差证明与有条件速度分析。lenience扩展不混入同分布保证，T5/Chinchilla的论文条件不换成当前CPU/GPU成绩。来源的局部索引/速度分母疑点留在研究记录，不将教程扩成论文排印审计。

## 原创课程与审稿

候选 `reading/inference-speculation-course-candidate.md` 已写完整11节、1项深入推导、6题详解。统一target p/draft q；四token先例子后公式，一步质量证明、多步条件关系、并行验证位置、缓存有效前缀/待处理token、伪码EOS预算、数值与tokenizer、速度及MTP衔接均展开。

初版32,298B SHA `c501b4cb76174a3baf60b3d39b298d701bfa4041db6fe6aa1c92666b1434cbda`，149公式静态通过。独立章审指出合法mask可使用−∞，不能一概要求所有logits有限；另建议更清楚区分完整混合过程和单独接受分支。root已同时采纳。修订32,544B SHA `5127f410873c5b0d61a9f3507efa707380f2cb6f5f94e336e33a523a05146bdd`，149公式、6答案、5条本地正文链接与先修DAG检查通过。章审已定点闭合两处修改，无其他阻断；root全文读最终独立章审。

候选、两篇研究、Lab78原始结果已先行push至40c266e，没有等待正式网页接收。之后正式接入 `docs/zh-cn/course/13-inference-deployment/speculative-decoding.md`：先修采用采样、prefill/decode、KV三条知识依赖，不强迫把量化方法作为推测算法的数学前提。

正式页为32,631B SHA `094666dfb5c38f60a5e494cdd9d5a425d5ce36719bac0c987a663963ee2ef0d8`。为窄屏对草稿条件式、Z质量恒等式和联合分布乘积式分行，将“前k个都接受”记成既有m下的P(m≥k)，邻句说明；没有新数值或算法。150公式、6答案、5条正文链接静态通过。构建39.62s通过，仅既有chunk提示；目录196文章+7导航。1307只追加related/下一章链接，原数学与算法解释不变。正式接入和两份审稿已push至9fe6a94，后续浏览器证据另批备份。

## Lab78唯一执行

执行前范围已保存 `inference-speculation-lab-plan.md`。quantization_affine_source编写三个Lab文件，仅AST/JSON静态解析；root全文读源码、fixture、README和作者交接后，执行唯一一次：

```text
.venv/Scripts/python.exe -B -X utf8 labs/78-speculative-probability/speculative_probability.py --output labs/78-speculative-probability/outputs/rational-report.json
```

首次即成功，报告UTC为 `2026-09-20T20:04:52.975180+00:00`。一个固定前缀、四token、4接受+16拒绝路径（6条非零）、同fixture一个错误重抽p聚合向量；随机数0、模型前向0、训练0、多步解码0、计时0。精确输出(1/2,1/3,1/6,0)，接受7/12、拒绝5/12，所有内置精确检查通过。

- 源码12,036B SHA `94eb527b38577ee1e82c9e97712fe00d7578e0fdc785656d600987abb78cae66`。
- fixture866B SHA `ba6f6c3e75d46ca94601f1cefd4152d756e71d7527ce7701d3115092fb933151`。
- 原始report17,730B SHA `a90992f044db341ffc1f2ff0c6346d86f7f8cd9597a04d05359dcf4472eb613f`。

root用json.loads只读原报告身份、范围、全部20行联合概率及聚合向量；没有重新import/运行算法。README随后仅更新一次“已存原始结果”的状态，源码/fixture/输出不变。Z=0分支和拒绝覆盖只静态检查，未另启动失败测试或第二fixture；不能宣称这些分支实际覆盖。独立Lab已全文读源码、fixture、现行README、原报告和计划，纸面核全部路径及身份，无阻断；root全文读取其独立review后接收。审查者研究了sampling来源但未编写Lab，未运行算法。现有所有旧Lab及Lab78均冻结，不为网站验证重跑。

## 两宽网页接收

独立代理在全新4286预览检查390×844与1440×1000，150公式/18显示公式均有尺寸且不超出相应容器；7个原生summary逐项实际点击展开，6题详解可读。三张表中两张窄屏宽于容器，实际键盘横滑缓存表0→64px并查看最右列，整页不横溢出。伪码真实浏览器点击后有copied/“已复制”反馈，未读剪贴板；1307实际pager和全文搜索结果都点击进入1308。浏览器会话已关闭。

保留两次失败尝试：DOM调用复制未获用户手势，最终错误记录明确为Clipboard Write permission denied；改真实浏览器点击后成功。一次pager selector不匹配也保留退出1，然后按实际DOM找到链接。不能将本次接收写成“从未出现错误”，也没有因自动化手势失败修改全局复制组件。

全部11张截图代理实际查看，49条CLI事件及逐公式尺寸在 `inference-speculation-browser.json`。root全文读最终 `inference-speculation-browser-review.md`，并实际查看narrow-proof、narrow-pseudocode、desktop-table、narrow-table-right四图；没有声称root独立重做全部操作。窄屏代码宽行留在可横向阅读的代码容器内，表格在自身容器滚动，数学证明已分行。

root据此接收1308局部正文、唯一Lab78、章审和网站。源身份仍094666df…，无需正文修订或再次构建/算法执行。本地验收不是公开站点，也不代替全书验收。

## 下一步

`reading/inference-deployment-intake.md` 已由olmo_lab_review完成，root全文读取。其29,469B SHA `1487f8950c395c5328610c01aaed7d17d72c3f711be70a0d5bda804d4522bcd2`。只盘已有来源和实验，未新增网络/权重/模型/服务。下一批按A+B先固定llama.cpp官方采用版本及GGUF/构建/CLI范围，沿已有Qwen3-0.6B固定身份补模型产物谱系；vLLM服务和在线benchmark作为随后C+D。CPU、Apple和GPU分别给完整设计，不把旧字符模型直接当可导入GGUF，也不把历史浮动教程命令当现行兼容证明。

继续1309–1311及第14–17编、专题/精读/教程通读与全书验收。总goal保持进行，当前没有公开网站，也不是完整首版验收。
