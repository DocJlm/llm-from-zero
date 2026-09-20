# 系统与应用资料通读：批次 11

本批 50 条实际阅读记录，其中 15 篇独立技术正文、15 份同章 Notebook 变体，其余为概览、配套代码、数据与依赖；43 条 full_text_read、7 条 non_tutorial。累计 561 条记录、186 篇独立完整技术正文。2664 个下载文件 SHA256 核验通过，2451 项续读队列。阅读不是复现，未运行上游代码、API、安装或训练。

## 实际范围

llm-cookbook 固定提交见对应 manifest：C2 全部 docs 正文、中英输出、9 份完整 Notebook、utils_en/zh.py、add_update_toc.py、两份 JSON 产品/分类数据；C3 全部 docs 正文、6 份完整 Notebook、content 概览、requirements 和两份完整 CSV（7 条评论、25 条中文商品）。Notebook 相同教学单元映射已读正文，差异全部补读，HTML/Markdown 文本输出和完整 debug 日志均覆盖；Notebook2 错误栈另行阅读。

证据与笔记：systems-batch11-cookbook01 至 07.jsonl；systems-cookbook-c2-mirror-evidence.json、systems-cookbook-c2-helper-evidence.json、systems-cookbook-c3-mirror-evidence.json。

## 对课程的具体影响

- 评分函数不能用输出项目数作唯一分母：C2 评测代码会忽略漏类，还可能由重复项拉高分数；中英分类/商品名称也漂移，0.6/0.833 不能当语言能力比较。
- C2 Notebook6 cell32 未初始化 output_string，后面的 += 具有静态未绑定局部变量风险；配套 helpers 已初始化，不同文件分别记录。utils_en.create_categories 三处漏逗号导致字符串拼接，配套 categories.json 则正确。
- C2 products.json 实际为英文 6 类，网页中文示例 7 类；不能按不匹配的数据与分类设计复现实验。C2端到端函数早退字符串与调用处二元解包存在静态契约问题，Y 子串也不是严格通过判定。
- 输入/输出格式合格不等于语义正确。C3 网页 gift 误判的例子在 Notebook 已输出正确礼物判断，但 Notebook 的 ResponseSchema 类型与实际 bool/number/string 仍不同。
- C3 Memory Notebook cell39 的姓名确实留在完整提示里，模型仍回答不知道；这不同于窗口删除早期消息。摘要例子丢失具体日程时间和物品，可转为压缩损失实验。
- C3 Notebook 路由阶段明确换为 gpt-4o；DNA 默认路由与网页错误路由是不同保存记录。最终答案正确与路由选择正确应分开测。
- C3 评测 Notebook 英文仅前100条文档入库；最终所谓双语对照均使用已重设的中文 qa/examples。生成题“这种产品的主要成分是什么”缺少指代，即使碰巧答对也不是合格独立测试题。
- C3 文档仅要求电视使用干布，生成回答增加禁止化学清洁剂仍获 CORRECT；回答与参考语义一致、来源支撑充分是两套指标。25条商品数据已经全文核对，相关证据成立，未进行设备护理或医疗建议验证。
- C3 Notebook Agent 拼音工具有 print 和真实保存观察，区别于网页英文排序例子空观察后错误排序。Notebook标题仍称排序、实际提示只要求转拼音；日期保存2024-06-11而解释仍2023-07-04。
- C3 实际有 requirements.txt 固定13项直接依赖，不能说仓库未锁版本；完整环境/传递依赖/安装兼容性仍未验证。此前正文版本疑点已追加说明。

## 明确保留的缺口

C3 OutdoorClothingCatalog_1000.csv 未全文阅读，Notebook只展开的部分行不代替整表。图片像素、外链论文博客不计已读。C3 docs2 L122 存在疑似凭据 repr：未检验、未使用、未复制其值；后续工具展示遮蔽。不可把此批源码静态疑点写成本机复现实验结果。

继续 C4 LangChain RAG 主线及配套 Notebook，再 cookbook 其他训练与应用课程；self-llm 众多部署篇、hello-agents 配套案例源码及既有 PDF/图表仍在队列。本批是检查点，资料组任务未结束。
