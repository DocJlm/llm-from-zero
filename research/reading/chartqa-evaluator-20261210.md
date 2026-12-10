# 从 ChartQA 论文读到作者仓库的两个验证入口

论文第 5.1 节写明数值答案采用 5% 容差。固定仓库的 VL-T5 训练器调用 `evaluate_raw`。该方法遍历实际收到的题号，把参考与提交都转成字符串、去掉首尾空白，比较是否完全相同。`setAccuracy` 再用收到的这批比较结果算百分比。另一个 T5 脚本在解码、去空白和分句后也作字符串比较。由此可以识别这些代码入口的规则；发布表的实际出分流程仍需要与该表对应的脚本和预测文件。[论文评测段](https://aclanthology.org/2022.findings-acl.177.pdf#page=7) · [VL-T5 调用处](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/Models/VL-T5/src/vqa.py#L369-L379) · [逐题比较](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/Models/VL-T5/src/vqa_data.py#L604-L632) · [T5 训练器回调](https://github.com/vis-nlp/ChartQA/blob/044eabfc306abfe9340c5741f0093aefc5973d06/Models/T5/run_T5.py#L520-L546)

从原件提取 VL-T5 的两段完整方法，给它们一组已解码的原创答卷。参考为“20、0.57、蓝、20”，提交为“21、0.59、前后带空格的蓝、22”。原比较只在第三题相等，实际返回 25.0。若对三道正数题使用金标的 5% 容差，并保留这道文字题的去空白比较，则前三题通过。这里的 75% 属于这四道构造题。把提交字典缩到只含第三题，原方法返回 100.0，因为遍历的是提交题号。对目标题集报告时，需要独立核对应该收到的题号、缺答与重复项。[固定代码身份与四题结果](chartqa-evaluator-20261210.json) · [执行程序](chartqa-evaluator-20261210.py)

本次实际运行限于上述两个比较方法，进度条用原样返回迭代器的函数代替。分别记录了图表实验自己的整数判分、论文文字描述和仓库这两条验证路径。未调用 Claude、未运行 T5 训练，也没有重算原论文的模型分数。
