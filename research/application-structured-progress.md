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

## 2026-09-22：Lab85落地，1503形成完整候选

前一Goal回合分类为progress：ab12e45包含真实新增正文、Schema及检查；本回合开头核当前工作区干净且HEAD确为该提交，未依据旧计划假定Lab已存在。

### 设计、实现与实际结果

完整设计v2、作者自审和29条全原文fixture/独立作者预期已在ca0712f提交并推送。完整raw_text实际逐条接读，F14保留转义同名、F28保留重复加尾逗号、F29保留内层重复，最大301 UTF-8字节。作者预期不是观察结果。旧暂停设计未覆盖，仍保存历史状态。

随后实现Lab85固定输入管线。内容层为JSON语法、重复成员、有限float、字符串互操作、Schema和C01业务检查；input和human_review分别留在前后。解析器先读完全部原文再处理重复，程序不读取expectations，不自动修复、不运行模型/API。源和原答按实际字节保存，结果最后汇总。

首次六组测试5过1失败，测试曾把尾逗号位置过窄地指定为右花括号；实际Python返回逗号。修正位置断言，仍核真实字符/字节坐标，并补了protocol_event类型保护。第二次六组全部通过；唯一正式CLI已完成29条，4待人工、21内容不符、2未完成、1拒答、1服务错误。63个非报告产物回读长度/SHA一致，全部29条不可自动交付、人工层not_checked。完整范围见lab-validation和implementation-self-review；没有独立代理审阅，不能把作者自审登记为独立审校。

实现、README、原始结果与身份记录提交2420751。该提交初次push及第一次重试均遇HTTPS连接重置；本地提交完整保存。后续同步情况以本段之后的Git记录为准，不把提交成功提前当作push成功。

### 正文与来源

1503新增第4–8节及六题完整详解，形成八节完整候选：事实/数值/人工核对、掩码定义与归一化、字节/token/栈关系、终止预算、XGrammar系统取舍、人工协议事件、一次修复的条件变化、Lab85操作与真实参考结果。纸面mask概率明确为作者假设，不当作模型分布。Schema支持面与生成后端支持面分开；表4的语法指标没有改成答题准确率。

本回合全文接读XGrammar中文primary及既有独立审查记录（过宽合并输出曾截断，随后补读独立审查末64行；没有据截断输出声称旧Lab84源码全文阅读）。40项XGrammar固定文件与阅读产物身份通过。没有重读18页原PDF或查看原页图，不新增原论文通读记录。

官方Python3.13 JSON文档实际接读load/loads回调、decode/raw_decode与JSONDecodeError字段的返回范围；jsonschema4.26.0错误文档实际接读ValidationError路径、关键词及异常字段说明。网页当前小版本显示3.13.15，实验实际解释器3.13.7，两者如实区分，不称字节/实现全同。

完整候选静态首轮通过：八节、六解答、24公式/7显示式、10表、23围栏、2正文内链及元数据引用；正文、独立Schema、Lab schema逐字一致。此前37项Schema探针对同一未变合同仍有用，不为篇幅增长重跑它们。完整静态结果保存于application-structured-complete-static-v1.json；没有整站构建或浏览器动作。

### 最新接续

1. 对完整候选和Lab做整章技术/编辑审查，保留独立审查未完成的真实状态；修正发现的问题再接入正式正文。
2. 正式接入后更新1502回链与站点目录，运行必要构建及桌面/窄屏、搜索/收藏/复制/答案展开检查。
3. 完成局部验收后沿curriculum-applications推进1504有限工具。全书其他编、家族、原文带读和Datawhale通读仍有独立缺口。
4. 私有增量备份继续；213篇正式内容的历史基线未因research完整候选而自动变成214。Goal仍active，完整首版尚未公开。

### 本批同步收口

Git直连先两次连接重置，强制HTTP/1.1后一次连接超时。只读诊断发现系统代理已启用127.0.0.1:7897，而Git没有相应代理配置；GitHub CLI能读远端main，当时确实仍为ca0712f。使用仅作用于本次命令的 `git -c http.proxy=http://127.0.0.1:7897 push origin main` 后成功推送至5451bf7，本地/远端差异0/0，GitHub API也返回同一完整SHA。未修改用户全局Git或系统代理配置。该地址是本次环境诊断结果，不是读者实验要求或其他机器默认值。

本回合已完成的实质增量为设计、29全原文样例、Lab85实现与有限验证、八节六题完整候选及静态检查；整章审校/正式接入/浏览器验证仍未完成。网络暂时失败已经恢复，既不阻塞剩余写作，也不改变Goal的active状态。

## 2026-09-22：1503正式接入、构建与双宽网页检查

前一回合分类progress，开头实际核HEAD5551e41与干净工作区。完整稿由root分轮逐段复审，修正1501指向和§6对照表引语两处表述；没有独立代理审稿，不把作者复审叫独立检查。formal从修订候选只去制作注记，1502只增加related，README/目录计数变为214内容+7导航。Lab九份身份不变，已有六组测试与reference-v1继续继承。

正式静态检查通过八节六题、24公式/7显示式、10表/23围栏、正文内链及Schema一致。首次npm run build因Node默认4144MiB堆上限exit134，保留真实日志。检查环境后以8192MiB堆上限运行同一VitePress构建，117.09秒exit0；只余既有chunk提示。package.json build已映射到同一成功命令，未改变内容/搜索或升级框架；不因改alias重复构建。内存上限是维护构建配置，未进入读者正文的硬件叙述。

agent-browser0.27.0限定检查记录200条。两档根宽正常、24公式/7显示式正尺寸，六题真实键盘展开，移动18/桌面2个本章实际超宽容器真实ArrowRight位移，完整Schema真实复制/粘贴1563字符与DOM/源一致；全标题搜索、1502往返、首页、收藏刷新和1300px进度恢复通过。剪贴板API拒绝、CLI不支持focus子动作、初次点击无效、一次误到1502均原样保留；错页6容器报告排除，不混作本章通过。全部6截图实际看过，其中1张仅诊断用途。浏览器会话已关闭，无页面/console错误，未改样式。详细边界见browser-review与browser.json。

原书全目标仍active，未公开。下一章1504的八节/六题、两件受限工具与拟Lab86错误条件已保存为application-tools-intake-design.md；仅设计，未把ReAct/Toolformer或厂商工具协议列为已读，也没有创建Lab86。下一步按采用协议和来源队列实际接读，推进1504；全书统一审校与独立复核缺口仍保留。
