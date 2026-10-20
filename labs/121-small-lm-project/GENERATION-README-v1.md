# 生成以后，先保存模型实际吐出的字节

一个字节模型的输出编号不一定能拼成合法文字。它可以连续选出几个UTF-8续接字节，也可以在一个多字节字符中间用尽生成步数。此时把错误字节丢掉，只展示剩下的几个字，会改变我们看到的结果。

本阶段读取两份已经固定的最终12步CPU检查点，不增加训练。`generation-plan-v1.json`在查看生成输出之前固定四个提示、四个采样seed、温度1和最多32次采样；两种条件全部执行，不按输出挑提示或换检查点。

## 明确分布与终止条件

模型输出259个logit。评估损失时使用完整259类分布；这次生成则禁止BOS=256和PAD=258，允许0—255字节及EOS=257。对允许集合中的分数除以温度，再重新归一化，得到采样分布。它与原模型分布不同，所以轨迹分别保存`unrestricted_model_probability`和`sampling_probability`。

每一步只抽一个编号，使用提示专属的CPU Generator。`torch.multinomial`这次调用结束后，下一步会重新根据模型分布抽样；默认的单次无放回选项不表示“整段生成不能重复一个字节”。

遇到EOS即停止，EOS本身不写进字节文件。否则达到32次采样就停止。32是token步骤上限，不是32个汉字，也不保证最后一个字符完整。程序没有施加UTF-8语法约束；若另加这种约束，需要记录它对允许集合和分布的改变。

## 输入窗口怎样移动

提示先按既定NFC/换行规则规范化，再转换成BOS和字节。每次模型只看最近32个ID，绝对位置从0重新编号。长提示可能在第一次前向前就丢掉BOS和一些字节；截断点也可能位于一个字符内部，模型收到的仍是字节ID。

四个提示是空提示、“清晨，阿宁”、“窗外的雨”和75字节的长记录提示。最后一个初始共有76个ID，第一步保留最后32个，丢弃44个。轨迹逐步保存实际`input_ids`和`dropped_history_tokens`，不能把完整提示长度当作模型实际可见长度。

## 运行和检查

在可读取原CPU检查点的匹配PyTorch环境中，从项目根运行。输出目录必须不存在：

~~~powershell
$lab121FinalSha = (Get-Content 'labs/121-small-lm-project/results/cpu-stage-v1/continuous/checkpoint-000012.json' -Raw | ConvertFrom-Json).sha256
python -X utf8 labs/121-small-lm-project/generate_v1.py --checkpoint labs/121-small-lm-project/results/cpu-stage-v1/continuous/checkpoint-000012.pt --expected-sha256 $lab121FinalSha --plan labs/121-small-lm-project/generation-plan-v1.json --output labs/121-small-lm-project/results/my-generation-retain
~~~

去重条件使用`cpu-stage-v1/dedup/checkpoint-000012.pt`及其独立预期SHA，另开输出目录。不要用当前文件重算的SHA冒充先前保存的可信身份；已有参考结果不能覆盖。

每个提示有`.bin`原始输出和`.json`完整轨迹，另保存原plan和运行身份。严格UTF-8解码失败时，`strict_text`为空、`valid_utf8:false`，错误位置/原因保留；`replacement_preview`只是带替换字符的显示预览，不能当作原生成文本。

七个前置方法分别覆盖EOS、禁止ID、截断输入、严格解码、独立采样器、非法方案/身份和非有限logit。独立审计不导入生成器：从检查点重算logit，使用标量指数/求和重新构造分布，按独立发生器重放全部选择，并重建上下文、原字节与解码错误。它仍使用同一个decoder实现，不是第二套模型数学实现。

## 这次输出说明什么

`results/generation-v1/`保留两条件共8份完整输出。全部用了32步、产生32字节，没有选到EOS；8份都不满足严格UTF-8。三个提示的两条件输出字节相同，“窗外的雨”这一对有一个字节不同。相同样例不证明两个模型分布相同，一个字节差异也不构成能力优劣。

生成器与审计通过，意味着记录和采样行为符合约定；它不使乱码变成好结果。两份检查点只训练12步，既有损失也明显落后于共同unigram。完整报告保留这一局限，不为了展示流畅段落再挑选其他提示、seed或检查点。
