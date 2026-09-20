# 1303候选作者记录

2026-09-21，root撰写。完整候选SHA256 `cedd954bcb11efdb4f474710f2b4576784437061b37d5f7cf26e19f7d69ffc02`。10节正文、深入折叠段与6题详细答案，正在独立章审；本文件不代替审稿和网站验收。

## 写作与实际阅读

正文独立组织层/位置的K/V、因果复用证明、紧凑有效载荷、动态拼接/静态容量、padding位置、生成停止边界、固定实现、滑窗与前缀复用。Lab43只是既有机制证据，使用旧保存结果，不创建新的注意力实验。

- root完整读取903正文、904剩余121–末尾并衔接前次1–120读取；完整读取Lab43 README（第一次批量显示被截断后，35行以后单独补读）。继承903/904既有MQA/GQA/RoPE/PI论文研究，不重新宣称论文全文阅读。
- 本轮逐行显示Lab43 `attention_positions.py` 1–220，核project/attention_core/Cache/forward/chunked/budget；原机制执行与验证已在旧记录，不调用这些函数。
- root只读报告config、cache形状/positions、comparisons和budget，报告SHA `e8cf715818667cddbd515856b7d3fb1793a147faddb0ce7c2228d7bb69f7dc65`。实际打印字段边界明确，不把解析整个JSON等于审过全部数组。
- 新固定Transformers4.57.6缓存资料由torch_mode_source子代理全文读两份文档、读指定8个完整类。root全文读其notes/reading/manifest，再定点全文显示DynamicLayer与DynamicSlidingWindowLayer（84–249），StaticLayer正文249–355；不冒称root通读cache_utils.py。
- root新增读取既有generation_utils.py 549–653，完整覆盖本章采用的通用position_ids条件/cumsum/padding赋1与输入切片段。最末mask构造函数不在采用范围，正文不声称审过具体模型或最终kernel。
- 官方固定GitHub cache explanation网页另打开确认来源页面；不是新的全仓或链接递归通读。网页公式的乘法mask简化没有照搬，正文用零槽softmax反例解释排除规则。

## 一次有界查看

候选唯一Python块经过AST解析，且实际执行一次纯标准库JSON查看，输出保存于 `research/inference-kv-cache-reader-check.json`。代码hash `33490bb773ef5bfff693b58ff5757352bcde66b318ea3e4da6b4e5615683c9d7`。报告前后hash相同；没有调用Lab43标量验证器、主程序或torch。

输出K形状(2,2,7,4)、V形状(2,2,7,3)，196数字，float64载荷1568字节；BF16假设392字节。读取原差值约2.2e-16、0.221502、0.078868。它读取原结果，不重新证明等价，也不构成新的模型性能成绩。

纸面算例另包括静态容量12载荷2688/有效7位置1568/空槽1120字节；32层B1T8192Hkv8dk=dv128BF16为1GiB；有效5位置140数字1120字节。所有计算明确给条件，不是原Lab测量。唯一新增可执行片段是查看器，无模型加载/forward/采样/训练/基准/依赖安装。

独立审稿与最终公式/链接/构建/移动端检查尚待合并，发生修订保留本候选身份及变更说明。没有改旧来源、旧实验或冻结报告。
