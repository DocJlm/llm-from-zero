# 1709 / Lab123：固定处理器与图像输入证据

2026-10-21，父3732f4624504a58ee8e042b8ca927af0179d68c6，Goal active。上一轮97进程/42持久控制属于progress；本轮只读既有工作库和投影，不重复检索、候选保存或恢复矩阵。正式仍262内容+7导航。

## 范围与来源

processor-protocol-v1先冻结48文本输入、P01—P06当前数据页的Full/Number12图像诊断、固定问题/像素/上下文与三个guard。原Qwen2-VL提交895c3a49、Transformers4.57.3、min784/max200704、context8192/reserve512保持，不加载权重。

4c9381工作树干净/HEAD确认；a5550b核Python3.13.7、Torch2.9.1CPU/Torchvision0.24.1CPU、NumPy2.3.5/Pillow12.3/Tokenizers0.22.1/Jinja2 3.1.6及11元数据。启动.venv-resolution但实际模块来自.venv-dense，真实路径记录，未新装依赖。

实际阅读范围：qwen_adapter_v2前125行；固定上游image_processing_qwen2_vl的smart_resize/预处理核心（55—110、219—313附近）、完整1050B chat_template与347B preprocessor config；安装image_transforms的rescale/normalize/resize函数；后续安装tokenization_utils_fast第179—218行。image_utils仅身份哈希，不记为正文读过。通用helper身份按实际文件记录，模型相关七源码按既有锁校验；无新论文/Datawhale全文阅读信用。

## 运行、失败和修正

- c8b2df/5de53f：处理器驱动退出0，60成功输入、三个预定拒绝通过，112.653秒/首次构造98.425秒；实际60成功分词加一次超限分词，另外两项分词前拒绝。所有原输入、工作库清单不变。
- 95151d：首次审计退出1，manual tokenization不一致，源和stderr保留在processor-audit-v1与audit-intake-v1。没有修改生产结果。
- 3e3611：首文字746 token的raw/wrapper/保存ID相同。4bc280遍历定位48文本一致、12图像不一致，错误发生在image_pad；所有差异存JSON。
- 07e0ec/0d28ee：原tokenizer.json词表151655，image_pad/video_pad未注册，tokenizer_config声明151655/151656，from_pretrained合并新增项。仅修审计加载固定新增项并严格核ID，不改适配器、预处理、60原输入、数据或条件。
- 8a37d5：修后audit-v2退出0，60份序列完全一致，12份全部像素张量显式循环重建误差0；不是抽样像素或模型前向。旧审计与实际失败完整保留。
- 9ca4e2：原数据汇总实核，完整图364×504/grid1,36,26/936patch/234图像占位，裁剪1092×84/grid1,6,78/468patch/117占位；六对总输入差119。六张实际裁剪通过view_image逐张查看，数值可读、单位/更正/限制段均不在视图，记录在processor-maintenance-v1/crop-visual-review.json。

文字主24题atomic总17851/范围699—782/均值743.7917；adjacent18692/705—878/778.8333。总差841，但逐题10增14减，差−57至+167。不能称等token/计算。图像总输入Full538—544，Number419—425；2个额外差来自尺寸标签的token，117来自图像占位。最大输入数组4411672B不是显存或进程峰值。

## 交付与边界

PROCESSOR-EVIDENCE完整解释实际分母、图像/坐标/slot/token差别、审计失败原因与同作者复核边界。README留旧后更新并给两CLI；新诊断源码/产物、两个审计版本与原失败留存。生产处理器始终只运行一次60矩阵，修复仅重跑审计，未为结果调预算/问题/材料。

0模型前向/权重加载/ASR/训练/GPU/云费/代理/新下载/依赖，无build/browser/公开站，全部进程终止无待poll。B全片听核沿用、不重新询问；短窗/词时间/TTS另核。还未执行预热后三次性能测量，不推断模型效果、速度或费用。

直接下一步：完整300秒受控研究启动器、原operation/status、超时/中断/失败/重试最多两次、资源分段与CPU至多GPU方案；真实模型条件与作者控制继续分开。完整模型权重仍默认不下载。之后完整报告/1709正文题解互动包/正式站，再1710和家族/原文/Datawhale/整书公开。不要重跑60预处理或97进程/42状态/24检索48包；使用现有processor-v1与最终audit-v2。

首LF/历史12558B/课程前缀/日志追加/旧1607、Inter/大chunk总体审校保持。每批成果持续私有提交并push，不能把本阶段或备份当完整首版验收。
