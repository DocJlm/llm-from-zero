# 1507–1510 独立审阅补充复核 v1

日期：2026-10-06。工作目录：`D:\零基础入门大模型`。

## 结论

**原报告的 P3-01 已解决，可以关闭。** Lab89、Lab90、Lab91 当前 README 第 3 行均已增加返回对应课程的链接和实验入口。六个相对链接均从所属 README 目录正确解析，目标文件均存在；课程顺序分别为 1507、1508、1509，实验入口也对应正确。

本次仅复核这一项链接修复，不重审正文、公式、实验或全站 UI。没有新增 P1/P2/P3 发现；本次链接复核没有未完成项。原报告保留为修复前审阅记录，不修改其历史结论。

## 逐项证据

| 位置 | 课程相对链接与实际目标 | 目标章节身份 | 实验入口 | 结果 |
|---|---|---|---|---|
| `labs/89-retrieval-vectors/README.md:3` | `../../docs/zh-cn/course/15-applications/retrieval-vectors.md` → `docs/zh-cn/course/15-applications/retrieval-vectors.md` | order=1507；title 与第 44 行 H1 均为“怎样把问题和段落变成可比较的向量” | `retrieval.py` → `labs/89-retrieval-vectors/retrieval.py` | 两目标存在、指向准确 |
| `labs/90-fusion-reranking/README.md:3` | `../../docs/zh-cn/course/15-applications/fusion-and-reranking.md` → `docs/zh-cn/course/15-applications/fusion-and-reranking.md` | order=1508；title 与第 35 行 H1 均为“找到候选以后，再检查谁真的相关” | `retrieval.py` → `labs/90-fusion-reranking/retrieval.py` | 两目标存在、指向准确 |
| `labs/91-grounded-answers/README.md:3` | `../../docs/zh-cn/course/15-applications/retrieval-grounded-answers.md` → `docs/zh-cn/course/15-applications/retrieval-grounded-answers.md` | order=1509；title 与第 41 行 H1 均为“把检索和有依据的回答接起来” | `replay.py` → `labs/91-grounded-answers/replay.py` | 两目标存在、指向准确 |

Lab89、Lab90 的章节 front matter `code` 指向各自 `retrieval.py`，与新增入口一致。Lab91 章节 `code` 指向核心 `answers.py`，新增“实验入口”指向 `replay.py`，这是正确的职责区分：当前 README 第 13 行明确说明核心实现为 answers.py、CLI 为 replay.py；`replay.py:14` 导入 Engine，`122` 定义 run，`189–191` 设置 CLI 主入口及必填 `--output`。不能因两个文件名不同就判为错链。

三处返回链接的显示文字是概括性说明，与章节当前 title/H1 不逐字相同；其主题及具体目标均对应正确，不影响原 P3-01“缺少返回链接”的关闭。本次不另提出标题措辞修改要求。

## 实际阅读及检查范围

- 原报告 `research/reading/application-independent-review-1507-1510.md:21–39`：重新读取 P3-01 的问题、证据和建议，没有重读整份报告来扩大本轮范围。
- 三个当前 README：分别读取第 1–16 行，核新增链接和上下文。程序为取第 3 行及文件身份读取了原字节，不把这一操作称为全文通读。
- 三个目标课程：提取完整 front matter 的 title/order/code，并定位第一处 H1；没有重新阅读章节正文或题解。
- 三个入口脚本：只定位 `main/run/__main__`、参数定义及 Lab91 对 answers 的导入，不执行、导入或重新通读脚本。
- 原报告完整字节只用于核长度及 SHA256，确认仍与首次交接相同。

## 实际命令与结果

1. PowerShell 使用 `Get-Content -LiteralPath ... -Encoding UTF8` 读取以上行段；`Test-Path` 确认本补充报告路径尚不存在。
2. 通过 PowerShell 单引号 here-string 执行 `python -X utf8 -B -`，只使用 `pathlib`、`re`、`json`、`hashlib`：
   - 在每份 README 第 3 行用 `re.findall(r'\[([^\]]+)\]\(([^)]+)\)', line)` 取两个链接。
   - 用 `(readme.parent / href).resolve()` 解析相对目标；与预先列出的课程/入口路径逐项比较，并断言 `is_file()`。
   - 检查课程 order=1507/1508/1509，读取 title、H1、code；定位入口文件的 `if __name__ == "__main__":`。
   - 校验原报告 32,454 字节以及此前 SHA256。
   - 实际结果：`LINK_CHECK_PASS 6/6; course orders 1507/1508/1509; no imports or execution`；原报告摘要断言通过。
3. 实际接口定位命令：

```powershell
rg -n '^def main|^def run|^if __name__|from answers import|parser.add_argument' labs/89-retrieval-vectors/retrieval.py labs/90-fusion-reranking/retrieval.py labs/91-grounded-answers/replay.py
```

结果：Lab89 `main:601`、`--out:603`、主入口 `614`；Lab90 `main:518`、`--out:520`、主入口 `528`；Lab91 `Engine` 导入 `14`、`run:122`、主入口 `189`、`--output:191`。这是静态接口定位，不是运行通过证明。

## 当前字节身份

| 对象 | 字节 | SHA256 |
|---|---:|---|
| `labs/89-retrieval-vectors/README.md` | 5770 | `15f6ce9a31087b63b29de1d1c46f3152831414c817280040600fde0d60bfd5bc` |
| `labs/90-fusion-reranking/README.md` | 6596 | `a4904c61e55981ce093a77471624b660694e8408765b654e849f33f572a573fe` |
| `labs/91-grounded-answers/README.md` | 8491 | `021fad7d065a1a4cadf86672d01fbc92be332d47c9651cc1b1fc3cc4da450524` |
| 原报告 `research/reading/application-independent-review-1507-1510.md` | 32454 | `574bcdf65bc245fa6ea19fac9e1eb982fd4628ecffea752c34bede3d3a598206` |

## 独立性、未审范围与写入边界

仍由原独立审阅者完成本次复核，没有参与修复、另派代理或依赖修复者的“已完成”描述直接关闭问题；关闭依据是当前 README 链接、解析目标、章节身份与入口定位。

本次未加载模型或 tokenizer、未运行测试矩阵或实验、未安装下载、未打开书站浏览器，也未 commit/push。没有重新核验所有 `results` 输入/源码快照，其未改动由用户本轮说明，本报告不把它表述为新完成的全量摘要核验。

本次唯一新增文件为 `research/reading/application-independent-review-1507-1510-followup-v1.md`；原报告与其他文件不改。补充报告自身字节数/SHA256 写完后另行计算并交接，不在正文中自引用。
