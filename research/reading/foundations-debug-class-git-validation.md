# 基础正文 206—208：实现与核验记录

日期：2026-09-19。负责人：read_foundations。

本批只编写第二编三个正文，并在第 205 章补上真实存在的后续链接；未修改共享导航、目录生成、网站配置、主仓库分支/暂存区/提交或部署设置。

## 正文与衔接

- `docs/zh-cn/course/02-computer-python/exceptions-and-debugging.md`，id `course-python-exceptions-debugging`，order 206。沿用记录加载模块，区分语法、运行与逻辑错误；完整讲调用栈、最小复现、异常作用域、原因链、收尾、断言与可交互复核的 pdb 步进。
- `docs/zh-cn/course/02-computer-python/classes-and-objects.md`，id `course-python-classes-objects`，order 207。提供完整 `PracticeBook`，解释实例、self、实例/类属性、引用共享、深复制、接口约定及 JSON 保存边界；补齐空记录、不同拥有者、重复编号、失败不改变状态、查找副本的练习。
- `docs/zh-cn/course/02-computer-python/git-and-reading-projects.md`，id `course-python-git-reading-projects`，order 208。在另一个新目录复制前文两个模块、建立可运行小项目；演示三个 main 提交和一个百分比分支提交，比较暂存区/工作区/HEAD，说明恢复暂存与覆盖工作文件的区别，沿入口/调用/数据/检查读项目。
- 第 205 章增加 related id 与正文下一篇链接。206→207→208 前置和后续链接均落到实际文件。

## 实际执行

复现命令：`python research/reading/foundations-debug-class-git-check.py`。

结果存于 `foundations-debug-class-git-results.json`。Python 3.12.10、Git 2.55.0.windows.2，全部通过。文档 API 与安装建议核对现行官方文档，但不把本次 Python 3.12 的结果冒称为已运行全部支持版本。

1. 206 的 10 个 Python 围栏全部按上下文核验。3 个明确设计为失败的片段分别确认 SyntaxError、除法 TypeError 和字段 TypeError；输入转换分别运行有效整数、零、非数字三条路径。实际子进程回溯含 `make_report`、`accuracy` 调用层；异常原因保留为 FileNotFoundError 或 JSONDecodeError；finally 次序与文字一致。正式校验在 `-O` 下仍拒绝坏数据。
2. 实际启动 `python -m pdb step_summary.py`，按正文顺序送入 `b total_rate`、`c`、`n`、两个 `p` 与最后 `c/q`，核对断点命中、两次 0、最终 0.6，无未定义变量错误；未把交互演示编造为运行日志。
3. 207 的 10 个 Python 围栏全部核验，其中 `find` 是明确标示的类体片段，先插入原类再执行对应练习。检查类属性共享与实例隔离、外部输入/返回快照的嵌套列表不影响内部记录、重复编号/错姓名/非法成绩拒绝且快照不变、空报告、非法姓名/目标、查找返回副本、对象不能直接默认 JSON 化、数据 JSON 往返后重建实例。
4. 208 的 5 个 Python 围栏按完整脚本、行替换、入口片段分别核验。创建真实临时 `.venv`（测试中使用 `--without-pip`，因为全部是标准库），用其 Python 跑报告和检查，验证导入 report 不自动打印；百分比显示为 60.0%，空输入不会计算 None*100，坏输入非零退出。
5. 全部 38 次 Git 调用在解析后的临时仓库中执行，逐次使用显式 `git -C <临时仓库>`。全局配置指向该临时目录中的空文件，禁用系统配置，署名、换行配置仅设置于临时仓库。确认恰好七个跟踪文件，虚拟环境与私有目录未入库；确认 `MM`、不同 diff 比较对象、HEAD 不包含未暂存的第二段、restore --staged 保留工作文件；两个分支切换真实恢复各自源码，最终工作区干净。

临时目录位于 `research/reading/foundations-checks` 下。清理前已通过 `Path.resolve()` 与 `is_relative_to()` 确认处于指定父目录内，使用 Python `TemporaryDirectory` 清理，无跨 shell 删除或主仓库 Git 操作。没有访问远程 Git、付费 API 或 GPU。

## 静态页面检查与修正

使用项目已有 `gray-matter` 和 `shiki` 检查元数据必需字段、单个 H1、围栏闭合、代码语言可用性、正文相对链接和先修链接。结果存于 `foundations-debug-class-git-page-results.json`，涵盖第 205—208 章。

首轮发现 Shiki 不认识 `gitignore` 语言标记，已改为纯文本围栏；复查通过。类章早期书写的括号 N 已改为具体“已有 100 条”的例子，避免把未正确显示的数学分隔符交给渲染器。无未落盘章节链接。

## 范围边界

- 本次实际运行在 Windows；macOS/Linux 原生安装、shell 启动流程没有在对应系统实测。跨平台 Git 命令语义已在新临时仓库执行，安装路径核官方文档。
- 本次未验证全部 Python/Git 历史版本；正文标出所用 Git 命令组合需要 2.28 或更新版。
- Git 的恢复工作区命令仅解释其覆盖行为，正文主线没有让读者执行；本次也没有在主仓库执行任何恢复或写入历史操作。
- 网站统一构建、实际浏览器排版、搜索和移动端体验交给 root 执行，不能将静态页面检查记为浏览器验收。
- 类示例不是数据库，不保证多线程/并发写入、无限规模性能或任意 Python 对象复制；正文明确了数据和接口边界。

## 一手资料核查

实际打开 Python errors、pdb、classes、copy、__main__、assert 官方页面；Git 官方安装说明及 init、config、status、add、commit、diff、restore、switch、log、show、gitignore、clone 页面。本文采用其中相关命令/API 语义，未声称通读整个 Python 或 Git 文档站。教学案例与中文解释为本项目原创。
