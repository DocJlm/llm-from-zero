# Notebook 教学文件与章节验收

2026-09-19，局部交付范围：第二编notebooks-and-scripts与lab06。

采用Jupyter Notebooks技能，nbformat构建格式、nbclient执行、HTML导出及实际JupyterLab界面检查；使用原创教学数据，未接业务数据源。未要求额外插件或用户确认。

## 实际执行

- 项目.venv新增固定JupyterLab4.6.3、nbformat5.11.1、nbclient0.11.0、nbconvert7.17.1、ipykernel7.3.0；保留现有NumPy/Torch。执行Python3.12.10，读者最低环境按清单要求说明，不声称所有系统已跑过。
- 21格Notebook含10代码格，从新内核顺序运行。初次内核由外部KernelManager提供，发现需显式finally关闭，已修正，重跑后不再由父进程退出被动清理。
- 0.8旧结果/改输入9/重新计算0.9、列表第一次append长度1、默认summary28/40、目标门槛0时达标4均由真实执行产生。
- 配套标准库脚本与Notebook summary逐字段相同。另起新内核只运行除法，NameError符合预期，反例没有留作主Notebook错误输出。
- Notebook内无外部网络调用；Jupyter进程使用本地回环通信。ipykernel有TCP未加密警告，记录为本地工具运行条件，不把它写成训练或算术失败。

## 展示与交互

- 导出HTML关闭MathJax/require外部URL，1264px/390px实看标题、状态演示、JSON输出及最后核对。页面无横溢；代码块可横滚，关键结果自然换行。静态服务器仅favicon404，Notebook资源和内容正常。
- 实际JupyterLab本地认证访问（保持默认鉴权，未关闭token），打开目标Notebook；工具栏“Restart the kernel and run all cells”触发确认，执行后第10格通过且无错误输出。
- 真正点击并Shift+Enter重跑比例格，执行编号11且输出0.9；真正重跑append格，编号12且长度2。随后再次重启并全跑、保存。磁盘上文件重新nbformat.validate，通过，执行编号恢复1—10、无错误输出。
- Kernel菜单在Notebook完成加载/内核就绪后确实为“Restart Kernel and Run All Cells…”；教程没有按初始disabled菜单的短名称编写。通过菜单关闭内核，再关闭浏览器和服务。
- 网站30篇正文+7导航生产构建通过。Notebook章390px无溢出、5道展开答案；下一节实际点击进入向量/矩阵/张量301，再进入NumPy302及矩阵乘法303，链路正确。
- 20组全站JS检查通过，包括本轮新增中文搜索与Mermaid围栏；不把这些测试当全部内容已审校。

截图：notebook-state-desktop、notebook-state-values、notebook-state-mobile-results、notebook-chapter-mobile。后三个状态示例/报告预览已目视核对，未生成伪造界面或替换输出。

来源正文范围见reading/notebook-primary.jsonl。最终视觉状态见notebook-state-validation.json；重新运行生成器会将视觉状态重置pending，需按新输出再检查。

全书、完整资料通读及发布验收仍未完成。没有公开仓库或部署。
