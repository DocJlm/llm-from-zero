# 1503恢复进度

## 2026-09-22：同一任务重新启用完整Goal，前三节落盘

用户明确要求继续开启原Goal。工具检查当前goal为空后，创建同一完整首版目标，状态active，不设token预算。总范围、私有增量备份、完整验收后公开以及默认不产生云GPU费用均沿用已批准约定；不是只完成1503的缩小目标。

读取HANDOFF、CONTINUE_PROMPT、AGENTS、PROJECT、EDITORIAL及1503 intake/旧Lab起步设计、来源接收记录。前一轮已完整接读全书现状交接及制作日志末尾；本轮没有重新通读全书。正式1502与Lab84的历史检查继续继承，不为迁移重跑。

Git fetch后确认本地与origin/main差异0/0，恢复起点ea38bab；GitHub CLI确认DocJlm/llm-from-zero仍为PRIVATE。Node22.23.2/npm10.9.8，按既有package-lock执行npm ci成功，未升级依赖。新建被忽略的.venv，Python3.13.7，安装jsonschema4.26.0、referencing0.37.0、jsonschema-specifications2025.9.1；本次解析出的其余依赖为attrs26.1.0、rpds-py2026.6.3。没有复制旧虚拟环境。

### 实际接读和来源核验

- 完整读1503 JSON、Schema、validator三份中文primary，Schema ledger和三个manifest。14项原件/阅读文件的长度和SHA与manifest吻合。这是迁移身份检查，不是新一轮全文原文阅读。
- 本轮实际复读固定Core文本974–1030、1385–1407、2370–2482、2602–2696行，Validation275–415、527–536行。观察：类型与断言分开；if只选分支；additionalProperties只看相应局部规则；integer按零小数部分定义；required只检查出现。其他原文已读范围继承2026-09-21台账，不新增整篇“已读”声明。
- 重新打开RFC8259、Schema Core/Validation官方入口，读取页面返回的实际可见内容；jsonschema4.26.0文档实际接读Basics、Validator Protocol至类型检查开头。Python3.13 json页面只打开入口，未称全文通读。在线文档与迁移的固定快照不声称字节相同。
- 未重新阅读XGrammar论文、未执行模型/API/tokenizer/语法引擎，也未重跑旧Lab。

### 本批成果与验证

1. `reading/application-structured-course-candidate.md`完成开篇和第1–3节。全部示例为原创教学材料。明确STRUCT-C01任务变更、三类身份、解析前保存原文、重复键政策、NaN与1e400区别、七字段完整Schema与known/8反例。保留阶段注记，未进入docs正式目录。
2. `reading/application-structured-study-step-v1.schema.json`保存与正文代码块逐字相同的完整2020-12候选合同，供后续Lab85对齐。
3. `check-application-structured-schema.py`执行一次，`application-structured-schema-check-v1.json`保存37个schema行为样例、实际错误路径、环境与文件身份；全部匹配人工预期。另验证了requried拼写错误能通过meta-schema却漏检缺字段。此检查只涉及Schema，不冒充Lab85解析/业务/人工检查管线。
4. `check-application-structured-draft.mjs`执行一次，`application-structured-draft-static-v1.json`记录前三节、8公式/2显示式、3表/11围栏及既有metadata关系检查通过。无生产构建或浏览器操作，不作整章验收。

两次apply_patch封装在JavaScript解析阶段失败，无文件修改；随后修正封装并分块写入。一次指定不存在的旧猜测目录进行rg搜索失败，随后在实际课程目录定位所需id成功。上述失败不计为阅读或测试完成。

### 接续

- 先完成Lab85设计v2：固定输入、约二十条全原文fixture、分层状态/错误位置/输出合同和六组有限检查；以本次完整Schema对齐。旧起步设计保留为历史记录。
- 第4–8节与六道练习尚未写；需要XGrammar等对应采用范围的接读和章节审校。
- Lab85尚无实现、完整运行结果或独立审查；本章尚无正式接入、生产构建或网页验收。
- 全书通读、剩余课程/家族/带读及完整首版公开尚未完成。Goal保持active。
