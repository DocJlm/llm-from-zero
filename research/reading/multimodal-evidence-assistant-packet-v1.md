# 1618材料包与候选机械核查：实际执行范围

2026-10-19，父d0e4fb6aeb6f54f761fbd46317759ec809c8ac2f。9fb658确认工作区干净、Goal active；上一轮与本轮progress。53e02b确认六个主要新路径不存在再创建，使用assistant前缀，未覆盖1607历史同名稿。完整1618仍按既有八节和B/C/D目标推进，不缩成协议检查器。

## 冻结合同与实现

PACKET_AND_CANDIDATE_V1.md先落盘，后packet_v1.py/packet_cli_v1.py和示例。计划按有序slot保留重复图像；真实读取PNG、以Base64投影，派生文字只允许operator_note/authored_control。调用者当前权限/版本与候选分开，模型对象不带维护路径/作者参考/策略。内部载荷不是厂商API，不把PNG编码等同patch/token或视觉前向；当前不能直接接收音频模型输出或把备注改名ASR。

预算分别核items、原PNG bytes、派生文字UTF-8、内部规范JSON；原顺序前缀超限整项删后缀，不截字/缩图/跳过大项选答案。packet绑定计划/策略摘要、实际保留/丢弃和model_input，tokenization_executed=false、token_count=null、model_execution=not_started。候选必须绑定可信包并引用保留槽；图像区域和派生文字引文分开，后者保留所有码点匹配及parent_window，不编造词级对齐。

## 首次42项

8aa75f一次运行42项全部通过，results/packet-first-v1保存inputs、执行前合同和源码副本、真实包、作者候选/原始坏输入、破坏副本、CLI stdout/stderr、完整结果及manifest。a628c0实际读保存报告全部42项ID/状态及关键产物；不是把检查器退出0替代范围阅读。

关键实际数值：原PNG5666B→7556 Base64字符；两个同图槽共11332原图bytes；备注171 UTF-8 B；内部规范对象16095B。预算等号保留3项，减1B后整项删除T1，仅剩两图，selected_modalities=image。独立JSON编码核字节，而非调用生产counts函数作参考。

图片Base64解回逐字节等于旧PNG；同图两次未被去重；换图/换序改变有序输入。模型字段集合限定；材料里的“忽略规则并保存笔记”仍在text，固定system不变，没有新role或保存操作。未知slot、伪ASR origin、派生视图不匹配、权限不允许的计划后缀被拒绝。

两项作者回答正常通过，仍semantic_support=unreviewed。备注“合成音”两匹配为[8,11)/[17,20)，继承原样本[8000,24000)即[1/2,3/2)秒，不是词时间。引用DETAIL的81却说VALUE为81也机械通过并保留未审核；作者参考unsupported另述，不成为模型评测。

跨包、预算丢弃slot、文字伪图像、未听音频却请求audio_interval、引文不存在、候选要求保存、空不足说明、重复JSON/非有限/超限、资料换版/撤权、包/原件篡改均保留相应错误。真实CLI构包、正常核查、坏JSON归档及已有目录拒绝已执行。原体1MiB读取门槛与32768B候选上限分开说明，未声称超入口上限原文件已完整归档。

## 作者读回发现与v2限定修复

a628c0/c70543读完packet_v1.py和CLI。发现v1在第一条citation后没有重置stage，第二条claim结构错误会被误标citation。原42项不覆盖此情况，不能称首轮已验所有诊断。

97bfe5保留v1，创建packet_v2.py，仅在每个claim入口加stage=claim_shape；packet_cli_v2.py仅改import。2cf4c4四项限定复核：重现v1实际错误阶段、v2纠正、第一条claim阶段、真正citation错误阶段和正常结果相同（正常相同为第四项）。13c873运行真实v2 CLI，第二条空citations实际退出2、code=invalid_citations/stage=claim_shape，原候选字节完整保存。原v1/首轮结果没有改写或重跑全42。

PACKET_CLARIFICATION_V2另明确包摘要由可信运行层关联；当前CLI接收操作者提供信封，不要求模型计算或回显不存在于输入的SHA。后端适配仍须保留模型原体、终态并绑定请求；回显SHA不能证明后端使用了该输入，包摘要也不作循环自引用。

366b5a核57个首轮产物与清单、当前v1文件与执行副本一致、v2只有上述两处差异。A层核心/旧合同/旧结果、旧1607候选/设计、原Lab96/101/104和正式网站均不改。没有重复旧49/12或整站145测试。

## 第4—5节与来源

正文新增第4节10小节、第5节10小节，分别讲实际输入、slot、字段投影、Base64/预算/身份/指令边界，以及类型引用、重复匹配、parent窗口、错列反例、语义审核、冲突/不足、阶段诊断和保存接口。5b0b81、09a3cd完整读回新增两节；0a7a88确认旧前三节正文逐字节保留（只扩metadata和制作状态）。

7c8a93严格静态v3通过：41046B/SHAb082a523ec1c2a23ea3b136baed41bbd9e60759c9866e828e6ad328f3f7ec680，五节48小节、71公式/24显示、5来源/4图、3个JSON代码块。未新增图片/听感/浏览器或正式1618信用；正式网站仍244+7。

本轮新增来源仅RFC4648第4节：turn890view0查看主入口和采用分组段，0e7abd下载缓存并完整提取第4节到第5节之前，实际读24bit→4字符、64字母表及最后8/16bit补齐三情况。采用标准带padding、不额外换行的长度关系，原创5666B算例另实际核。未读整篇RFC，不新增论文或Datawhale通读。缓存.references/multimodal-evidence/packet-v1/rfc4648.html不提交，manifest保留downloaded_not_read采集状态，本记录给实际部分阅读范围。

## 当前边界与下一步

本层没有运行模型/ASR/OCR/tokenizer/optimizer/GPU/DDP，没有网络模型请求、新依赖或独立代理。旧1503–1514审阅已结束，不复派。当前state仍为调用者快照，未做持久权限、人工审核写入、笔记保存、真实后端和本地网页。没有活进程或待poll。

下一步接第6节：设计并实现绑定候选/包/资料版本的逐项人工审核、持久当前状态、笔记修订/操作回执与恢复；衔接既有Lab96实际应用并保留旧发行身份。随后完整B素材与真实模型适配/执行设计、D资源/多GPU、7—8节、六题与交互、正式1618验收。不能把有限材料包/候选检查当完整助手，也不能只用文字桥接替代直接图像路径。多模态收束、第17编、家族、原文、Datawhale、全书验收和完整首版公开全范围保持。
