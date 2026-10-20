# 公开语料：先确认两种训练条件真的不同

这部分承接已经冻结的去重问题：相同模型、目标呈现预算和确认材料下，保留精确副本与去重后的训练有什么差别？如果选定材料里没有副本，这个对照就不存在。此时应保留数据检查结果，而不是继续训练后把几次随机波动解释成“去重效果”。

## 先保存来源，再截取故事

`source-lock-v1.json`固定`roneneldan/TinyStories`的revision `f54c09fd23315a6f9c86f9dc80f725de7d8f9c64`，采用原版两个文本文件：

| 文件 | 完整字节数 | 固定选择 |
| --- | ---: | ---: |
| TinyStories-train.txt | 1,924,281,556 | 前20,000个完整故事 |
| TinyStories-valid.txt | 19,447,282 | 前2,000个完整故事 |

卡声明英语合成故事与`cdla-sharing-1.0`许可。完整SHA在源锁中；不混入同仓库GPT4-only V2，也不把下载数据卡算成读过全部故事。前缀选择有顺序偏差，并不代表从完整语料随机抽样。

获取程序检查HTTP状态、响应长度和整文件SHA，只在完整校验后把`.partial`改成最终文件名。失败保留原partial与失败记录；不会把64KiB的范围响应当作完整文件。原文件仍须在转换时重新核完整身份，校验通过后才截取故事。

源锁里的`full_payload_locally_verified:false`保留最初设计时的状态。当前事实由获取回执和转换回执证明，不回写历史记录。上游全文与由其派生的故事/训练流放在`.references/`，不进入本书仓库或下载包。

## 把哪段字节算作一篇

分隔符是单独一行`<|endoftext|>`，行末可为LF或CRLF。正文中间出现同样字面串不会截断故事。每篇保留原始字节、在源文件中的起止偏移、序号和原SHA；未出现结束分隔符的末尾片段不能算完整故事。

先按固定数量取得完整故事，再用和数据准备阶段相同的NFC/换行规范化计算正文SHA。非法UTF-8、空故事或超过明确大小边界的故事会拒绝，不悄悄跳过一条再把下一条补进来。

原train文件的20,000篇按以下规则分为训练和开发验证：

~~~text
text_sha = SHA256(规范正文UTF-8字节)的64位十六进制字符串
bucket = int(SHA256(ASCII("small-lm-study-v1:" + text_sha)).hexdigest(), 16) % 10
bucket 0..7 → train
bucket 8..9 → validation
原valid文件的2,000篇 → test（本研究确认角色）
~~~

80%桶不保证正好80%的文档；精确相同正文必在同桶。原文件角色与本研究角色是两套名称，代码明确记录映射。

`source_group`这里表示同一上游文件中观察到的精确正文组，不是已知的生成提示家族。跨文件相同正文仍由后续准备器整组暂存。这个设计没有证明生成来源独立，也没有完成近重复识别。

## 完整命令与输出

以下在项目根执行，所有目标目录必须不存在。总下载量约1.94GB，还需留出转换文本、准备结果和临时产物空间。先确认要执行这次公开资料获取，再运行：

~~~powershell
python -X utf8 labs/121-small-lm-project/public_data_v1.py acquire --lock labs/121-small-lm-project/source-lock-v1.json --output .references/research-methods/my-tinystories-source
python -X utf8 labs/121-small-lm-project/public_data_v1.py convert --lock labs/121-small-lm-project/source-lock-v1.json --source-dir .references/research-methods/my-tinystories-source --output .references/research-methods/my-tinystories-import
python -X utf8 labs/121-small-lm-project/prepare_v1.py --index .references/research-methods/my-tinystories-import/records.jsonl --output .references/research-methods/my-tinystories-prepared
python -I -X utf8 labs/121-small-lm-project/verify_prepared_v1.py --index .references/research-methods/my-tinystories-import/records.jsonl --prepared .references/research-methods/my-tinystories-prepared --output .references/research-methods/my-tinystories-audit.json
~~~

转换阶段保存全部选择身份与来源偏移。准备阶段生成两种训练流、共同验证/确认文档、偏移、tokenizer与清单。最后一条命令不导入生产准备器，从原故事字节重新构造规范化、分组、流与偏移。

本次公开数据过程的命令、原输出、源身份、选择身份、准备统计和独立核对保存在`research/small-lm-project-public-intake-v1/`；故事正文与大二进制仍在忽略缓存。七项前置方法使用原创格式材料和本地HTTP服务，不能把这些模拟下载检查当作真实公开文件校验；真实下载另有两份整文件回执。

## 怎样处理没有副本的材料

固定子集经准备与独立重建核实为15,902篇训练、4,098篇验证和2,000篇确认材料，没有检测到精确正文重复或跨角色精确组。两训练流均为14,201,954个uint16位置，逐字节相同；训练正文14,170,150字节，验证3,639,353字节，确认1,585,638字节。正式决定保存在`study-material.json`，其中`effect_comparison_enabled:false`。

实际研究入口已拒绝这份比较；除材料状态外，执行器还核实际两训练流是否相同，不能只改一个布尔字段就放行。这不说明“去重对语言模型没有用”，只说明本次预先选定的两个条件没有形成差异。更改子集、salt、规范化或人为增加重复，都是新的研究协议，不能把新问题的结果挂在旧协议下面。

可以用原创工程材料继续检查GPU内存、通信和恢复，但要明确选择engineering用途。工程检查与公开研究不共享“已经得出效果结论”的状态，具体入口见[分布式设计](DISTRIBUTED-README-v1.md)。
