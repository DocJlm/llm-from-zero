# 1606：新增采用资料的范围与观察

2026-10-15，root。清单`research/manifests/multimodal-instruction-intake-v1.json`固定13个小文件，共11,594,368字节，并保留3个API元数据响应。清单状态是获取时的`acquired_not_read`，后来的阅读另记，不回填历史。没有数据集样本或模型权重下载。

## Cauldron：统一格式不抹掉来源条件

固定数据集仓库`HuggingFaceM4/the_cauldron@847a98a779b1652d65111daf20c972dfcd333605`。`8349a4`读README1105–1211（介绍/加载/字段/全部正文统计表/去污染）和1798–1815（许可/引用），其余元数据和参考文献未逐项通读，1107的远程示意图未查看。不是全部卡片或50个数据集已读。

卡片说明收集50个训练子集，用`images`列表及`texts`轮次表示；图片置于文字前。这不是任意交错图文位置的无损表示。图片数、问答对和token不是同一单位，统计表也不能直接当采样权重；PlotQA token栏含小数，不采用它作精确整数计数或汇总。

作者报告移除了与MMMU/MathVista/MMBench测试图重合的一些样本；这是限定去污染声明，不证明所有外部评测、近重复或文本泄漏都排除。各子数据集保持自身许可；作者有权许可的提示词另以CC-BY4.0提供，不能把这个条件覆盖全部图片。没有实际获取或训练这些数据。

来源：[固定卡片](https://huggingface.co/datasets/HuggingFaceM4/the_cauldron/blob/847a98a779b1652d65111daf20c972dfcd333605/README.md)。

## OBELICS：当前仅入口与仓库组织

固定`huggingface/OBELICS@c50923f346abda02aa35fb48872266ac5dc8d896`。`912406`完整读README53行；此前`9433fd`批量输出截断，不据那次计完整。仓库按WARC获取、HTML/DOM简化、抽取、过滤、行去重和可视化组织，README给了相应代码入口。仅这些组织关系可采用，具体算法/阈值、数据规模统计的生成口径与效果需要论文和准确代码继续阅读。

论文2306.16527只搜索/打开摘要入口，不算正文或附录通读；没有下载它的PDF，也没有读/执行上述Python源，更没有运行网页爬取。

来源：[固定README](https://github.com/huggingface/OBELICS/blob/c50923f346abda02aa35fb48872266ac5dc8d896/README.md)、[论文入口](https://arxiv.org/abs/2306.16527)。

## Qwen2.5-VL处理器：本轮仅用于限定探针

模型修订`66285546d2b821cf421d4f5eb2576359d3770cd3`；Transformers4.57.3对应`47b0e478f324b54f177ea7998a0791870fdd0324`。所有取得的HF小文件按API Git blob SHA1核，另存SHA256。配置/分词资产不等于权重，更不等于模型已执行。

- `968e0e`完整读预处理配置及chat_template：patch14、temporal2、merge2，图像项产生vision_start/image_pad/vision_end。原始min3136/max12845056与本探针max50176分别记录。模板没有generation块，不能推断任意API能自动生成助手mask。
- `968e0e`读processing_qwen2_5_vl.py1–180，`9433fd`读181–278（代码部分完整显示，截断发生在后面混合输出）。已完整读这278行及版权头：逐图按grid/merge²展开占位符，再tokenize、检查特殊标记和拼BatchFeature；可选mm类型字段只识别视觉位置，不等于loss标签。get_num辅助和decode路径已读，但本批未调用视频处理/生成。
- `912406`读模型README1–18、98–232，`3b3384`补233–239结束完整多图代码。范围为许可元数据、要求、单图/多图输入示例；未通读525行模型卡或视频/评测部分。真实调用依赖固定版本，不执行其中安装/权重下载命令。
- `8349a4`完整读LICENSE54行；该3B材料明确为Qwen Research License，并非自动与其他尺寸或Transformers代码同许可。只记录适用材料与研究边界，不给所有使用场景作法律结论。
- tokenizer/vocab/merges及model config只获取/校验，并供处理器加载；不称其每个token条目或架构配置均已逐项阅读。另取得的263行库文档没有全文阅读，Context7仅用于核该版本模板/图片输入示例。

Context7本轮先解析到`/huggingface/transformers`，随后查`/v4.57.3`，结果同时含Qwen2-VL与Qwen2.5-VL片段；只用明确标Qwen2.5-VL的路径作2.5接口依据。视频docstring的类名与实际实现不同导致一次探针import失败，随后核实际`Qwen2VLVideoProcessor`后修正，本轮没有对视频能力下结论。

来源：[固定处理器源码](https://github.com/huggingface/transformers/blob/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/models/qwen2_5_vl/processing_qwen2_5_vl.py)、[固定模型卡](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct/blob/66285546d2b821cf421d4f5eb2576359d3770cd3/README.md)、[固定许可](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct/blob/66285546d2b821cf421d4f5eb2576359d3770cd3/LICENSE)。

## 下一步

新增资料支持输入合同与来源分层，不等于1606采用来源全部闭合。继续读OBELICS固定论文/采用代码，以及一种视觉偏好数据构造的一手来源；随后完成原创输入、独立预期和完整实验合同。先前LLaVA/Flamingo等已有阅读台账按原范围复用，不增加重复全文计数。正文、Lab102和16编独立审阅本批均未完成。
