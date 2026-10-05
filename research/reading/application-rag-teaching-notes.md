# 1509相关Datawhale教学复读

2026-10-06，固定快照静态阅读，没有导入上游模块、执行Notebook、连接API、训练或运行配套服务。阅读过的食谱案例只用于观察讲解与程序边界，不进入本书选题或课程案例。

## all-in-rag：让读者能看到送入模型的材料

固定583a61b09869bc3afc4552289171f6ec188f2c76。ed8714全文读docs/chapter1/03_get_start_rag.md与docs/chapter8/04_generation_sys.md，含全部代码、保存输出、Mermaid源和练习。a8e8ca全文读C1两个示例及C8 generation_integration.py；7a35ce全文读C8/main.py。

03以一个问题依次展示检索、拼接、提示、生成，教学顺序清楚；三个练习分别处理响应字段、切片参数和注释，有助将黑盒函数拆开。本书继承可检查中间对象的写法，材料与任务仍用原创训练记录。

实际疑点：

- 03正文初始化块import自langchain_deepseek，配套代码用langchain_openai；正文用TextLoader，配套用UnstructuredMarkdownLoader；正文max_tokens2048，代码4096。正文api_key行少逗号。只能按具体版本分别核，不能把正文示例和配套代码当逐字同一程序。
- 03把若干page_content用双换行拼成字符串，没有同步传递稳定来源ID/版本/位置。空行改善视觉分隔，却不建立引用身份或权限。提示“只根据上下文”也不是执行层保证。
- 输出样例显示旧deepseek-chat身份，而当前正文/代码有另一服务模型配置；它是保存的上游输出，不是本次运行或当前兼容性证明。finish_reason=stop是协议终态，不能推导回答可靠。
- 04最初流程图让detail保持查询，正文ask_question片段及配套main却只让list保持，其余都可重写。增加“简单家常”等偏好可能改变原问题，本书需要保留原问题和派生查询关系。
- 配套_build_context按Python len累计doc_text，超过2000就break，长度限制不是token预算；50个等号的分隔串未计入current_length。首条过长时context_parts为空，返回仍是一条非空分隔串，不能拿非空context字符串认定有证据；后面的短条也被break挡住。
- main把命中的子块扩成父文档，实际送入段落与检索命中集合不再相同。本书需要重新记录扩展权限、版本、来源位置与打包预算。
- 列表分支是根据metadata拼字符串，并非生成模型产出；detail/general才调用LLM。stream模式也可能遍历一次性字符串逐字符打印，界面逐字出现不能证明后端逐token流式执行。
- query_router对不合约文本回退general，这是明确降级而非被模型正确分类。原文“更准确”“显著提升”“保证一致”等没有本批可复查对照，不采用为质量结论。

这些观察只约束本书采用的拼接、来源、预算和状态分工，没有扩查食谱库、营养推荐、整个检索模块或所有框架依赖。

## llm-cookbook：Notebook本身也是证据

固定92440ede735a6c450228cb924a5ee488a6ae6415。6fa611完整复读必修四第6章Notebook的60 cells教学文字、源码及17份保存文本输出。原文件21917B/SHA83515ab7c8f36b245a76030605e51f5d9639fdf7ff2b55d0769997460a9f8bd4；没有二进制输出图，本次没有把CS229 PDF全文纳入已读。

旧systems-batch12-cookbook03已有60cells全文记录。本次是为1509采用范围复读，不增加一个新教程计数。docs/C4对应Markdown已由旧batch12-cookbook02及systems-cookbook-c4-mirror-evidence.json记录映射；其字节/内容并不完全相同，不能宣称同SHA或本次也全文复读Markdown。

教学观察与边界：

- stuff、map_reduce、refine能解释材料怎样进入一次或多次生成。map阶段压缩可能丢掉跨材料必要条件；reduce仍受上下文与总预算约束，“任意数量文档”不是无成本无界保证。refine是应用级递推，不是把大模型改成RNN。
- 代码return_source_documents有利于打开来源，但没有逐句引用—支持验证；只打印第一个source_document也不等于检查了全回答的所有证据。
- cell27英文模板被cell28中文模板覆盖；中英文问题共享后一个变量。cell32保存输出也超出“三句”提示。提示约束不是强制解析合同。
- 单次中英文map_reduce及refine结果不支持普遍优劣结论。refine的长回答包含“可能”，信息更多不自动更准确；保存材料不全时不能擅自给所有新增句子判真/假。
- cell53的口头状态叙述与cell56保存输出不完全一致。一次无历史查询碰巧答到先修知识，不能证明系统记住上轮；也不能只凭这次输出证明它完全忘记。要用明确歧义题和完整输入做对照。
- 模型日期分支、框架私有_collection和旧客户端都是历史教材配置，不直接给本章作为当前安装/运行建议。

本章将继续沿原创Q01/Q04/Q08、带版本课程卡与逐条主张，保留实际重排失误，展示有材料、无支持、冲突与部分支持时怎样留下可审查对象。
