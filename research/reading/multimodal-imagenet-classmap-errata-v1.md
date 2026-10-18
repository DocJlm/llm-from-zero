# 选定ImageNet类别映射的两项勘误

2026-10-18，核Lab110作者demo八类时发现；不是对整个1000类标签体系的全面审计。

固定LDM `a506df5756472e2ebaf9078affdde2c4f1502cd4`的`data/index_synset.yaml`（SHA256 27fe5e01f57534b91799986355bfc94eba6d2ecf637ad2973e53e17adc65c7d2）在两条中与同仓库文本标签和Keras发布映射不一致：

| 零基class ID | LDM index_synset | LDM文本名 | C采用Keras映射 |
| ---: | --- | --- | --- |
| 360 | n14765785 | otter | n02444819 / otter |
| 417 | n02782329 | balloon | n02782093 / balloon |

依据是[Keras固定版本的加载合同](https://github.com/keras-team/keras/blob/15fdc4ed5f28722ef49c757f71c83dd387e70e7c/keras/src/applications/imagenet_utils.py)及其[TensorFlow托管的class-index](https://storage.googleapis.com/download.tensorflow.org/data/imagenet_class_index.json)，文件发布MD5 `c2c37ea517e94d9795004a39431a14cb`已匹配，本地SHA见`../manifests/multimodal-dit-c-labels-v1.json`。这里只以它核采用的ID/WNID/名称，不把网络搜索摘要当完整验证。

Lab110保留原class ID，不重编号、不改变条件输入；人工条件审查采用这份已核八类表。模型并不接收WNID字符串，错误会主要影响数据目录匹配、名称展示和条件评分的解释，因此仍须修正。

Lab109已人工选定的25/187/448/992四类另核一致，旧四类证据保持；其全部模型/真实数据作业仍未开始。完整1000类映射须在真实数据门槛中逐项比较，发现未解冲突时停止数据绑定，不静默接受原index_synset。旧源、旧规格、旧检查和既有验收文件不覆盖；这份补充应与Lab109/110来源合同一起读取。

实际证据：c6385d读旧八条；985e88核发布表和八条差异；060589读Keras24行及Lab109四条。下载的是35363字节标签JSON，没有下载图像、模型或devkit。其余未选条目只有机器解析，没有人工通读信用。
