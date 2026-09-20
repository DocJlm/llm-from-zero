# 第 90 批交接：工具证据与测试范围

20 条：18 全文、2 空包标记；新增固定下载 4。`systems-batch90-tool-evidence-and-test-scope.jsonl` 包括 DeepCast 六检查脚本/两个依赖文件，DataAnalysis 的全部十个 Python 文件、精确依赖与示例配置。data_analysis.py 49,919 脱敏字符连续分四段读完。日期跨至 2026-09-20，记录按本批完成日期保存。

验证范围在 `systems-app-test-static-scope.json`：16 个已读 Python 文件 AST 解析通过，未运行测试。DeepCast 唯一 unittest 文件有 4 个 mock 方法；其他 verify/test 脚本会调用服务或只是打印，没有模型质量断言。工作流“loops=1”覆盖未作用于前批所读核心，不能据此承诺测试成本。

DataAnalysis 的外部 hello-agents 精确固定 0.2.8，不能泛称未固定版本，但该版本源码未下载验证。json解析失败分支隐式None，json.loads(None)是TypeError，捕JSONDecodeError不覆盖；纯stdlib反例见 `systems-dataanalysis-static-boundaries.json`。

长工具的教学价值：LLM选择普通统计工具并写报告。订阅函数显著性字典为空，但支付函数确有ANOVA、评分有Pearson，不误写成全部无检验。季节CV只取有观察季节，单季类目可能CV=0被称稳定；描述性关联不支持因果措辞。CSV 416,614 字节未读/未统计，图表未生成/看像素，已给固定提交缺口，不推断真实商业结论。

累计 1918 条记录 / 592 独立完整正文；2909 下载 SHA 全通过；剩余 1181（P2=725，P3=456）。.env.example 属补充固定资料，不原计入队列，因此本批队列减少 19。继续剩余教程配套材料；全语料与图片/PDF覆盖仍未完成。
