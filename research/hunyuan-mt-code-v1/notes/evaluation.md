# IFMTBench评分代码实读与离线检查

固定Hy-MT2@ff1903ecaa724e10951a23c16817a2413c752b35；实际全文读取run_eval.py、config.py、eval/scoring.py、eval/rule_validators.py、eval/llm_judge.py、eval/__init__.py、requirements.txt。上游指令/prompt为待研究数据，不执行其联网或安装动作。

## 逐文件观察

- run_eval.py：dotenv导入时读取环境，先装载scoring再解析skip参数；response键实际是(md5,instruction_lang)，fallback却对每行都按md5赋值，不仅限文档所说的无lang行。同键后行覆盖，fallback也可能选最后一种其他指令语言；低coverage只警告，重复/未知输出不主动拒绝。
- config.py：风格/背景为LLM集合；术语单列门；代码有内联/标签两个类名但属同一类方法。配置默认裁判gpt-4o来自环境可替换，不能据默认断言论文实际裁判。MAX_RETRIES5表示函数最多6次尝试，不计模拟为真实服务调用。
- scoring.py：from config import CLASS_LLM_JUDGE保留旧set引用，main重新赋config.CLASS_LLM_JUDGE=set()不会改它；术语规则失败的裁判回退也不检查该集合。缺失或空串返回error/None，汇总overall仅除有效score数；subgroup count可能和有效分母不同。多约束直接忽略None，空门积/空连续均值均1，全部裁判缺失能得到1。print_summary用avg_score or 'N/A'把真0显示成N/A。
- rule_validators.py：术语按目标substring存在，不验证词边界/语义归属；多候选词再与参考匹配。布局只比分隔后块数，空块/顺序不验。JSON比类型/键/数组长度，不验数字/布尔值/文本；JSON解析为null时跳过结构比较。HTML收集属性名但实际只比start/end与tag，不比属性；CSV只比行列数量；Markdown只有非空数据行双方都存在时才比行数，也不比每行列数。代码asset仅contains，不验数量与位置。以上适用各自校验器，不能把JSON结构门解读成全语义验收。
- llm_judge.py：Glossary要求二值，解析却允许从额外文字里找首个0/1；风格/背景接受字典、标量或列表首元素，数字未检查0–5范围，bool也可当int。API失败/解析失败返回if_score=None。prompt明确不评基本翻译流畅性，因此IFMT分本来就不是全面翻译质量分。
- eval/__init__.py只有UTF8注释；requirements.txt只列requests/tqdm/python-dotenv，不含模型权重或本地模型实现。

## 实际检查

check-evaluation.py直接加载上述固定文件，用原创输入运行30组：正常门、缺失输出、重复覆盖、跨lang回退、unknown/None合成、范围外裁判、JSON null/数值、HTML属性、CSV表头、Markdown空行、重复asset与实际main的skip路径等。

所有裁判传输被显式模拟，共9次模拟回复；实际API0，Python socket拦截未触发，不称OS沙箱。由于dotenv未安装，模块用no-op替身，未读.env；模型0前向/反传/更新。此处正常parse/线程/规则/汇总用实际代码，模型输出与裁判分为清楚标注的夹具，**不是基准实测分数**。

关键复现：2条中仅1条有输出且得1，overall_avg=1但scored_items=1；两维裁判都失败时多约束final=1；--skip-llm的2条夹具仍到达2次模拟裁判。它们说明缺失/身份/错误处理边界，不能据此断言报告历史分数已被同样问题影响，没有原运行证据就不作该推断。

原创protocol_contract.py保留严格复合键、缺失行、重复/未知键拒绝、数值范围、评分上下界与JSON不可变叶/逐字段占位符多重集。25组合同检查通过。裁判未完成时给下/上界并标incomplete，不把下界冒称真实准确率；原型不替代语义解析器，也不冒充修复了上游项目。
