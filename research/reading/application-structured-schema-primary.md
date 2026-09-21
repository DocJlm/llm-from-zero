# 1503 来源B：JSON Schema采用的有限规范范围

2026-09-21，root读完本章采用的Core/Validation规范小节，范围逐项保存在ledger。不是两份规范全文通读，也没有读取所有附录、引用或验证器实现。

首次用urllib取得json-schema.org官方Core页面返回403，未重试该请求。web工具能显示官方HTML，实际读取其metadata/目录；随后从IETF官方公开归档取得`draft-bhutton-json-schema-01`和`draft-bhutton-json-schema-validation-01`纯文本作为固定采用对象。归档头日期为2022-06-10，官网HTML头显示2022-06-16，两者不能声称字节相同。本轮按IETF固定文本的小节核采用概念；其中明确给出2020-12 dialect的meta-schema URI。没有把Internet-Draft的历史到期标签说成协议目前最新状态，也不把编号里的2020当本次读取日期。

Core162,227 B，Validation64,328 B，精确SHA见manifest；提取以Python `splitlines()`编号，对应4445/1709行。实际完整读采用小节的正文、原代码示例及页脚，未将只看目录的其他节登记已读。

## 准备写schema之前，先纠正几个容易误解的地方

Core§4.2给数据模型，§4.3区分schema与被检查的instance。本章的回答对象是instance，说明它要有哪些字段的JSON才是schema。schema自身可以是对象或布尔；`additionalProperties:false`中的false是总失败的子schema，不是要求额外字段的值必须等于false。

数字按数学值比较，字段顺序、缩进和相同数值的不同文本写法不属于常规schema断言对象。Validation§6.1.1里的integer是小数部分为零的number，所以1与1.0不能直接按Python运行时int/float类型区分成“一定一个通过一个失败”。boolean仍与number不同；本实验应核实际库的类型处理，不能直接用`True == 1`替代验证。

Core§7.6.1的重要条件是：只对某类值起作用的关键字，在其他类型上通常并不负责拒绝。只写`minLength:1`不会自动要求它是字符串；只写`properties`也不是要求字段必须出现。完整示例要把`type`、`required`和子字段规则分别写明。`required`检查存在性，不能自己排除null；`null`能否通过取决于该字段的schema。

## 用在本书batch对象的规则

本书的unknown分支要求value为null、needed_record为非空字符串；known分支允许正整数value、needed_record为null。Core§10.2.2规定if只决定检查哪条分支，不单独使整体通过或失败。if/then/else不能跨不同子schema互相找搭档。若条件里只用properties而没有规定字段必须有，缺字段可能使条件成立，因此本章在batch的共同层required三项，并在条件中明确检查status；不能依靠读者猜测。

Core§10.3.2中additionalProperties依赖**同一个schema对象**内properties/patternProperties覆盖的属性。完整例子把共同字段定义与额外字段禁令放在同一batch/root对象；不要把属性藏进另一个allOf分支，却以为外层的additionalProperties自动认识它。本文也实际读了patternProperties的完整定义作为依赖，但课程没有采用正则属性名，不扩读ECMA正则标准。

Validation§6.1.2/3的enum/const约束值，§6.2区分含边界与不含边界的数值范围，§6.3的长度按字符意义而不是UTF-8字节数。`minLength:1`仍允许一串空格，更不能确认计算过程正确；若产品需要去掉纯空白或核事实，要另写规则并保留原字符串，不能把那一步算成schema原本已经做了。

字段合同允许known/8并不表示当前C01有batch=8的证据。来源ID、来源版本、梯度与一步更新、说明文字的事实一致性应各自有明确检查，格式验证通过不等于课程任务通过。这是本书原创卡片带来的业务要求，不是从规范里借出的数学例子。

## 扩展、默认值和实现边界

Core§4.3.1说未知关键词通常作为注释处理。拼错`required`之类名称，未必被通用验证器的schema检查判为错误；完整schema还需针对采用的正例/反例核行为，不能把meta-schema通过夸成“保证所有约束都按我的意图存在”。

Validation§9的title/description/default属于注释用途。`default`这个名字不自动承诺验证时改写instance或补缺字段；若库或应用做了填充，要记录那是额外操作。当前课文不靠默认值把未知batch填成常见数值。

Core§6.2及Validation§4.2保留程序语言的范围限制。JSON/JSON Schema可描述大范围数值，不代表某浮点实现可无损保留。实验若拒绝数值溢出、孤立代理项或超大输入，应称采用实现/资源政策，不能改写成JSON语法本身没有这种值。

Core§13只为采用固定本地schema和有限fixture提供边界提醒，未因此扩成任意不可信schema的生产服务审计。没有读取后端对所有关键词的支持表，没有运行JSON Schema库，也没有把这些规范转换成模型受约束解码速度或正确率结论。
