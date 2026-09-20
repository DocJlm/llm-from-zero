# 蒸馏独立审校交接

2026-09-20，/root/read_foundations → /root。审校完成；仅新增本审校前缀文件，作者研究包/来源、docs、labs、共享配置均未改，不 Git。

主要说明在 research/reading/distillation-independent-review-notes.md。结论：原温度/散度/JSD停梯度/前缀半梯度算例没有需要推翻的错误。直接核原7页TXT、5页PNG、TRL trainer71—439/config全文112行/collator78—174，精确SHA与范围在本轮freeze。作者22产物+101获取对象身份核验通过，不记为本轮全文阅读。

新增有教学价值的条件：

- 不等教师熵的学生前缀树：固定测度下CE/KL半梯度相同；完整期望的差额是前缀分布下教师熵期望的梯度。本轮根分量差−.01256503868，已发给1008作者。作者回复其Lab56已采用另一棵不等熵树和对应验证，本审校不替代对其实现的独立审读。
- 完整两项JSD的softmax一阶梯度在m detach后可相同，但二阶AD对应基点固定m的局部代理。重新计算每个扰动点的m再对梯度数值作差分是另一问题，不能把两种Hessian混淆。
- TRL内区间原始JSD与β=0/1显式KL分支没有连续的数值极限；温度/目标分母/标签条件依原笔记保留。

数值记录：research/reading/distillation-independent-review-results-final.json，SHA256：

5f73b076500e1b0e840de4c0d86057bc2b1e2acfac6852ebd7385d9759b2bd6b

独立脚本：research/distillation-independent-review-check.py，SHA256：

cef1e12377c71069824679bd3cc718e5cf74594cc4d720497de72d2e13dc2404

89个分项断言通过：20个温度坐标（14个附差分）、15个原散度坐标、25格JSD Hessian及两种差分语义、两棵三参数树与有效位置分母。最大记录差2.2921309295e−10。没有采样/训练/模型加载；不能称89次训练实验。代码独立使用torch表达式，不导入作者helper或TRL。

独立协议记录确认默认不落盘、异cwd完整JSON相同、拒覆盖不改变文件。首次运行只有诊断浮点转换警告；明确detach后数值完全相同，原源码/结果保留，没有修样本或调温度追结果。

复验：.venv/Scripts/python.exe -B -X utf8 research/distillation-independent-review-check.py。默认只打印摘要；需要另存时指定尚不存在的 --output。现有结果、协议和freeze不覆盖。root负责采用结论、课程审校与备份。
