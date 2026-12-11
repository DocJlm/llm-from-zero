# Claude 的补丁分数，哪些题能对上

沿[两版视觉专题](../../docs/zh-cn/models/claude-vision.md)之后的时间线，看升级版 3.5 Sonnet、3.7 Sonnet 和 Claude 4 的软件工程评测。核读发布说明中与工具、候选筛选、分母有关的文字和五份系统卡的困难题段落。Anthropic 前五个地址的本地直接请求返回 403，实际阅读使用公开网页与 PDF 的检索文字。清单标明段落、文件来源和本地摘取文本散列。Claude 4 发布表另据该公告的检索文本核对。原图、完整系统卡和原始评测轨迹没有计作通读。[来源与范围](../manifests/claude-swe-20261211.json)

## 发布表左列与右列做了什么

升级版 3.5 Sonnet 的研究文章给出 49%，同表较早的 3.5 Sonnet 是 33%。正文把模型和运行工具的组合当成评测对象。把路径改成绝对路径是一个具体例子，工作目录变过以后，工具仍可以定位要编辑的文件。[升级版文章的方法和结果](https://www.anthropic.com/research/swe-bench-sonnet)

3.7 的常规评测在一个会话中提供命令、文本替换编辑和计划工具，关闭扩展思考。内部环境有 11 道题连标准补丁也无法通过，常规结果在 500 题中把它们按失败计。高计算量流程并行产生候选，用仓库里可见的回归测试淘汰一部分，再用评分模型选出提交项。附录把高计算量的 70.3% 与相同 489 题上的 63.7% 并列，差 6.6 个百分点。Claude 4 公告的比较表另列 3.7 的 62.3% 和 70.3%，直接相减同时牵涉分母与流程。[3.7 公告的 SWE-bench Verified 附录](https://www.anthropic.com/news/claude-3-7-sonnet) · [Claude 4 的发布表和方法](https://www.anthropic.com/news/claude-4)

Claude 4 去掉上述计划工具，SWE-bench Verified 仍关闭扩展思考。两种计算量都以 500 题为分母。Opus 4 为 72.5% 与 79.4%，Sonnet 4 为 72.7% 与 80.2%。右列引入并行尝试、回归过滤、评分和选择，不能将差值归到单一模型改动。若每题只给一个 0 或 1，等权计 500 题，每增加一个成功只能移动 0.2 个百分点。62.3%、72.5%、72.7% 都不能由一次这样的整数计数得到。检查一位小数按四舍五入的所有分子，489 题的 63.7% 也没有对应整数。公开文字不足以据此倒推出未注明的轮数。

## 把四份公开提交逐题配对

SWE-bench/experiments 固定到 40f164d5，取四份 Tools 提交各自的 metadata.yaml、results/results.json，以及三份可取得的 README。11 个文件逐件核 Git blob 和 SHA-256。沿用[Devstral 的同版题集](devstral-verified-20261108.json)，只从固定 Parquet 读取题号、仓库和难度三列。500 个不重复题号属于 12 个仓库。四份记录的各列表分别检查无重复及题号全在母集内。没有将未生成和缺日志另从分母扣掉。[复算代码](claude-swe-20261211.py) · [配对与四舍五入结果](claude-swe-20261211.json) · [题集提交](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a)

| Tools 存档 | metadata 的 attempts | 500 题上解决数 | 解决比例 | 与 3.7 所列 11 题相交的解决数 | 去掉同一批 11 题后 |
| --- | --- | ---: | ---: | ---: | ---: |
| [3.5 Sonnet 更新版](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20241022_tools_claude-3-5-sonnet-updated) | 2+ | 245 | 49.0% | 5 | 240/489 |
| [3.7 Sonnet](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20250224_tools_claude-3-7-sonnet) | 2+ | 316 | 63.2% | 5 | 311/489 |
| [Opus 4](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20250522_tools_claude-4-opus) | 1 | 366 | 73.2% | 5 | 361/489 |
| [Sonnet 4](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20250522_tools_claude-4-sonnet) | 1 | 362 | 72.4% | 4 | 358/489 |

11 个题号逐项对回官方附录。3.7 存档的解决列表含其中 5 个，例如 psf__requests-2317。滤掉这一组后，311/489 约为 63.60%。在原 500 题上把这 11 项统一当失败则为 62.2%。两个数分开报告。这里的过滤是教材所做的对照，存档与内部评测的环境、生成轮次和汇总方式没有逐项等同的凭据。

2026-12-11，复核程序另用空目录从公开地址重新取得 12 个文件，共 2,140,540 B。题集来自固定的 Hugging Face 修订，提交文件同时核对 Git 对象标识和 SHA-256。使用 PyArrow 22.0.0，联网一次、禁用下载入口再运行一次，两份结果都逐字节匹配本页存档。另把临时缓存中的 Parquet 换成无效内容，程序在计算前报错，原结果文件仍然完整。保留在忽略目录的发布说明摘录由维护者用 `--check-text` 另核，以下两条命令按清单所记排除名单复算。

```bash
python -X utf8 research/reading/claude-swe-20261211.py --fetch --output first.json
python -X utf8 research/reading/claude-swe-20261211.py --output second.json
```

把两份 Claude 4 存档放在同一张表里，339 题都解决，27 题只在 Opus 的解决列表里，23 题只在 Sonnet 的列表里，111 题两边都没有。总体差 4 题，解决集合不同的却有 50 题。用同一办法对 3.7 和 Sonnet 4，前者独有 18 题，后者独有 64 题。不同提交之间模型、工具和候选流程均可能变化。这些都是公开记录重计，没有重新调用模型或执行补丁。

补查公开记录时，另取得上述 11 个题号的[42 份评分报告与四份图片测试输出](swe-omissions-20261211.md)。Matplotlib 一题四次均通过修复项，却未通过一项请求远程图片的回归检查。另两道题的[八份测试日志与八份判定](swe-output-20261211.md)也已核对。这些记录均属于公开提交。

## 系统卡里的 42 题和 45 题

[3.7 卡第 30 页](https://www-cdn.anthropic.com/9ff93dfa8f445c932415d335c88852ef47f1201e.pdf#page=30)的困难子集写 42 个有效任务，20 次尝试平均通过 9.65 道。文中的 10 轮是阈值说明中的轮数。[Claude 4 卡第 106–107 页](https://www-cdn.anthropic.com/07b2a3f9902ee19fe39a36ca638e5ae987bc64dd.pdf#page=106)列 Opus 4 平均 16.6/42，Sonnet 4 平均 15.4/42。[Opus 4.1 卡第 22 页](https://www-cdn.anthropic.com/9fa30625273bafdf5af82c93719d7ca606485a16.pdf#page=22)的汇总段给出 18.4 道并引用先前的 16.6/42。

[Haiku 4.5 卡第 38 页](https://www-cdn.anthropic.com/7aad69bf12627d42234e01ee7c36305dc2f6a970.pdf#page=38)把 16.45/45 和先前 Sonnet 4 的 15.4/42 放在一起，分别约 36.6% 与 36.7%。[Sonnet 4.6 卡第 112–113 页](https://assets.claude.com/bbd8ef16d70b7a1665f14f306ee88b53f686aa75.pdf#page=112)列 21.7/45。公开题集的难度列中，1 至 4 小时有 42 道，超过 4 小时有 3 道。把这两档相加得到 45 道。3.7 公告排除的 11 题全部落在另两档，六题低于 15 分钟，五题为 15 分钟到 1 小时。不能用那 11 题解释困难集从 45 到 42 的差别，也不能仅凭数目相同就认定旧版 42 题恰好是 1 至 4 小时那一档。
