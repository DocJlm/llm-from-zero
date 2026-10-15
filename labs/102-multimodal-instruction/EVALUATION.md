# 生成输入、输出边界与严格评分

`prepare_evaluation.py`只调用固定处理器、分词器和位置函数，不调用生成模型。它从冻结39条记录中移除最终assistant，保存39份prompt数组；作者给定的历史助手轮保留。最终参考答案与evidence单独存于targets.json，不进入模型消息。

```shell
python prepare_evaluation.py --out results/my-evaluation
```

现有[evaluation-v1](results/evaluation-v1/report.json)首轮55项通过：9输入检查、10输出截取检查、32手写评分反例、1完整分母例、3预测记录保护。实际prompt长55–340，最长预留64新token后为404，2048预算内；每条IDs均等于旧训练序列最后助手答案之前的完整前缀，图像和前缀三轴位置逐值相同。

混合左pad对照的T01-R1/G01-R3/G01-R6长度55/340/143，统一输入宽度340。输出截取从340开始，不能分别从55/340/143开始。这里的完整输出序列是作者答案经真实分词后拼接的**机制fixture**，不是模型回答；64个X的长度用例也同样是作者构造。

## 将prompt送给主动加载的模型

模型权重/许可/环境准备、参数身份与资源要求见[完整协议](REAL_MODEL_PROTOCOL.md)。在已核模型和同一固定tokenizer存在时，单样本连接方式如下；它是待执行的预训练代码，下面没有自动下载动作：

```python
import json
import numpy as np
import torch
from transformers import GenerationConfig
from generation_io import generation_array_inputs, decode_sequences

folder = lab / "results/evaluation-v1"
with np.load(folder / "prompts/G01-R1/arrays.npz", allow_pickle=False) as z:
    arrays = {k: z[k].copy() for k in z.files}
cfg = json.loads((folder / "generation-config.json").read_text(encoding="utf-8"))
inputs = {k: torch.from_numpy(v).to(device)
          for k, v in generation_array_inputs(arrays).items()}
if "pixel_values" in inputs:
    inputs["pixel_values"] = inputs["pixel_values"].to(next(model.parameters()).dtype)
with torch.inference_mode():
    sequences = model.generate(**inputs, generation_config=GenerationConfig(**cfg))
decoded = decode_sequences(sequences.cpu().numpy(), arrays["input_ids"],
                           tokenizer, cfg)[0]
prediction = {"id": "G01-R1", "status": decoded["status"],
              "finish_reason": decoded["finish_reason"], "text": decoded["text"]}
```

generation_array_inputs只挑IDs、attention和存在的pixels/grid；审查用position_ids、rope_deltas及offset不直接塞进generate，生成路径自行维护新增位置。纯文字不传空图像张量。正式执行还须保存原始sequences、raw_decode、new_ids和环境，不只保留prediction中的评分投影。

decode_sequences先核输出前缀逐ID等于完整输入，再截后缀。首次EOS后只允许pad；正文中的角色/视觉等控制token会拒绝，不能用skip_special_tokens把它们悄悄删掉再判正确。没有EOS且达到64记length；提前无EOS停止、没有新token、超过预算、行数不等或不在分词器词表的ID均返回明确错误。每个失败请求仍生成error行并保留原始异常；不能直接从注册请求中删除。

## 预测文件与评分命令

预测JSON外层恰含三个字段：kind、targets_digest、rows。targets_digest取对应targets.json中的值；它绑定本次39个评分目标。真实外部输出声明kind为`model_predictions`；作者构造的答案使用`authored_scoring_fixtures_not_model_outputs`。来源声明不等于模型执行证据，评分器不会认证外部权重或API调用。

rows的正常项含id/status/finish_reason/text，status为ok，finish_reason为eos或length；错误项为status=error、finish_reason=error、text为null或保留残片，可附字符串error。完整生成细节另存，不能把未经定义的字段直接塞入这个严格评分接口。缺少的注册ID自动形成missing行；重复或未知ID、状态搭配错误拒绝文件。

运行已保存作者汇总反例：

```shell
python score_predictions.py --targets results/evaluation-v1/targets.json --predictions results/evaluation-v1/authored-predictions.json --out results/my-authored-scores
```

已实际运行[authored-scores-v1](results/authored-scores-v1/report.json)。39条注册，37正常结束，36通过字段/格式条件，1错误、1缺失；总体36/39，正常结束条件下36/37。这些数字只说明作者反例的计数，不是模型准确率。错误文字中的OOM也是明确构造的占位，不是硬件故障实测。输出复制目标、预测文件和实际评分源码，保留各行以及按split/task/group的分子分母。

## 五列不能混成一个判断

`raw_exact`逐码点比较，不做空白裁切、Unicode折叠或子串救援。`format_valid`核完整句式或严格JSON；JSON键顺序和合法空白变化可以格式有效，但raw_exact仍false。文本整数允许ASCII负号与前导零，因此VALUE是018可字段正确而原文不同；全角１８不会偷偷改成18。

`supported_fields`逐项核页/行/列/值、比较差或发送次序，`factual_all`仅表示**本合同能解析的这些字段**全部符合已审核证据。DETAIL是18对VALUE问题会得到column=false/value=true；region正确数字配错页也不能通过。未能解析时这两列为null，不冒充普遍语义错误判断。

`success`要求正常EOS结束、格式可解析、所有约定字段受支持；length即便残片与参考字面一致也不成功。bool/浮点数不作为整数，重复键、NaN、额外字段、代码围栏和JSON数组不能满足本题对象格式。

规范未知答案可以通过；其他未知表述保留manual_review，不事后扩大成功集合。已知任务上的明确弃答单列false_abstention；“不是无法确定”只记mention_needs_review，不因包含关键词就判弃答。G01-R3最终轮是DETAIL字段题，评分依据最终evidence.kind，不能仅凭记录级history_compare标签套比较句式。

作者原始图像标注和见证仍是可信边界；这些程序不识别任意自然图片事实。预训练生成、模型质量和真实硬件成本均未在本轮执行。
