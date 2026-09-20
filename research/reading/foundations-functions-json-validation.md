# 函数、字典、文本与 JSON 两章检查

日期：2026-09-19。

## 改动范围

- 新增 `docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md`，id `course-python-functions-dictionaries`。
- 新增 `docs/zh-cn/course/02-computer-python/text-files-and-json.md`，id `course-python-text-files-json`。
- 为现有 `variables-branches-loops.md` 增加通往函数与字典的实际链接及 related id。
- 本记录、独立核查脚本 `foundations-functions-json-check.py` 与运行结果 `foundations-functions-json-results.json`。
- 没有修改共享配置、目录生成文件、Pythia 正文，没有运行网站构建或部署。

## 教学连续性

四条原始题数 8、10、6、0 保留为同一学习者的四条记录，每条十题。字典增加 `id`、`learner`、`question_count`、`correct` 字段；随后允许不同题量，用逐记录比例判定是否达标，整体比例则始终用答对总数除以题目总数。

第一篇给出完整 `practice_tools.py` 与调用脚本。函数的参数/返回值/局部变量、列表字典的共享修改、默认可变参数、None、类型与范围校验均通过具体例子解释。汇总先校验，遇到坏记录停止；明确说明与上一章跳过无效记录的设计不同。

第二篇给出完整输入 JSON、`practice_io.py` 和运行脚本，复用同一校验函数。涵盖 UTF-8 字节、Path 路径、文件打开模式、with 关闭、JSON/JSONL 结构、非可序列化对象、错误定位、保存前验证、非零错误退出。数据源与派生副本文件名分开。

保留边界：字段校验只约束四个必填字段；额外字段需有自己的合同。JSON 标准库读取重复对象键时保留后值，NaN/Infinity 读取默认较宽容；这些行为在正文明确说明，未宣称实现了严格 JSON 验证器。保存使用 allow_nan=False。保存前错误不会清空旧文件，但未声称写入具备事务或崩溃恢复。JSONL 逐行读取后仍收集全体记录，未宣称恒定内存。

## 实际核查

运行命令：`python research/reading/foundations-functions-json-check.py`，实际 Python 3.12.10，结果通过。

核查从正文提取实际代码，没有另写一份相似实现来代替正文：18 个函数篇 Python 代码块、8 个文件篇 Python 代码块全部执行，包括模块定义与单独调用。额外调用验证完整功能：

- 原始统计为 4 条、24/40、2 次达标、比例 0.6；空记录为 None，做过但全部错为 0.0。
- 不等题量 8/10 与 1/5 得到 0.6；改变达标目标不改变答对总数。统计函数不修改传入记录。
- 缺少必填字段，空姓名/编号，整数与布尔/浮点/数字字符串混用，零总题数，负数、超界、重复 id、错误外层结构、非法目标全部拒绝。
- JSON/JSONL 对中文、引号、非 BMP 字符与嵌入换行往返一致；JSONL 一条记录保持一条物理行，输出不带 BOM。
- 空记录保存后可读回；空 JSON 文件则在解析时失败；无效 UTF-8 和缺文件能产生相应错误。
- 校验失败、额外字段不可 JSON 化、额外 NaN 无法序列化时，既有输出内容保留。
- JSONL 第二行的空白、坏 JSON、错类型和缺字段都报告第二行；重复 id 报告当前行和首次出现行。
- 完整应用从另一工作目录启动仍找到数据；空输入的报告把比例保存为 null；非法输入以非零状态退出。

临时目录在 `research/reading/foundations-checks/` 下创建，删除前已断言解析后的路径处于该指定父目录内，运行后自动清理。输出报告为本目录下 `foundations-functions-json-results.json`。

另外使用现有 gray-matter 与 Shiki 读取三页：必填元数据、单 H1、围栏配对、普通链接/先修链接目标、代码语言（含 jsonl）均通过。网站视觉、导航与构建由 root 统一验收。

## 来源检查

Python 官方函数/默认参数、数据结构、输入输出、json、pathlib 文档及 JSON Lines 格式站点均于本日查阅相关条目。此处属于现行 API 核查，不追加为 Datawhale 上游正文通读记录。
