# Lab103：先把一次回答保存完整，再给它评分

2026-10-16。这里的程序只使用本地冻结材料、Pillow与Python标准库，不加载模型或processor，不下载权重，不调用API。输出中的authored_fixture表示作者写的测试回答；例如error占位也是作者反例，没有发生对应服务故障。

## 运行已经保存的作者反例

在项目根目录执行下列命令。输出必须是本Lab的results下一个尚不存在的直接子目录，避免覆盖旧证据；命令中的local目录留给读者新运行使用。

```powershell
python -X utf8 labs/103-visual-evidence/verify_evaluation.py --output labs/103-visual-evidence/results/cpu-contract-local
python -X utf8 labs/103-visual-evidence/prepare_requests.py --output labs/103-visual-evidence/results/requests-local
python -X utf8 labs/103-visual-evidence/score_predictions.py --predictions labs/103-visual-evidence/results/cpu-contract-v1/A08-shard-2.json labs/103-visual-evidence/results/cpu-contract-v1/A08-shard-0.json labs/103-visual-evidence/results/cpu-contract-v1/A08-shard-1.json --output labs/103-visual-evidence/results/mixed-cli-local
```

第三条读取已经保存的三个作者文件，特意以2、0、1顺序传入。程序按注册ID与分片分工连接，再对完整90条记录评分。结果不是三片分数的平均值。

## 先写下规则和预期，再实现

[evaluation-spec-v1.json](evaluation-spec-v1.json)和[evaluation-cases-v1.json](evaluation-cases-v1.json)先于本批实现保存，bda973核得SHA分别为bc7c92c934146b66dfb502432d7ff2d30ba0b3d283f755667b4fadbc7f865a3c、c107706a22ca83f2d9303a06f2e6cdc9ccf7859ab53dac2abe5d486201972688。

69项包括24个解析例、11个投影例、8组聚合/分片例、24个拒绝例、2组CLI保护；最后两组各实际调用准备器和评分器，所以包含四次命令拒绝检查。整数只接受0或无前导零的1—9位ASCII整数；只做ASCII大小写和首尾六种ASCII空白归一，`No.`、`030`、全角数字、中文同义词都不会被猜成答案。

这套有限语法是本实验约定，不是关于自然语言“030是否表示30”的普遍判断。先限制语法，便能把文本解析边界与视觉任务分开讨论；改变语法需要新协议版本，不能为某个模型临时放宽后继续比较旧分数。

## 请求里到底传入了什么

`project_request`只接受question与image_order，其他字段一律拒绝。它只允许使用assets表中allowed_input为true的图，核原文件和像素身份后，用解码字节创建新RGB对象。新对象不带源filename、PNG的info或作者侧车；每次出现单独创建，重复两张仍保留两个对象。

从Lab目录导入后的基本连接方式是：

```python
from evidence_eval import load_materials, project_request

materials = load_materials()
registered_row = materials["rows"][0]
public = {key: registered_row[key] for key in ("question", "image_order")}
model_input = project_request(public, materials["assets"], materials["root"])
# model_input只含text和有序images。后续模型适配器只接收这两项。
# registered_row及其gold、evidence、id留在外部运行记录中。
```

准备器将相同像素只保存一份传输PNG，但请求中的image_occurrences不去重。90条任务共81次图像出现，保存22份像素唯一文件；23个允许输入的原PNG中，S01-base与S01-bytes字节不同而像素相同，因而共用传输文件。无图任务的出现列表为空。

`requests.jsonl`是**传输回执**，包含外部ID和hash，不是可以整个发给模型的提示。读取回执后，用冻结注册表得到该ID的expected_digest，再调用`load_prepared_payload(receipt, directory, expected_digest)`，它只返回text/images并重核实际内容。当前准备器对90行都做了保存→读回→身份核对。实际processor的模板、视觉token和缓存还不在这次检查范围。

请求hash对规范序列化后的问题文字和有序RGB身份求SHA-256。不同ID可以有相同请求内容；例如同一道题的S01-base和S01-bytes。ID仍是两个注册条件，不能因hash相同而删除其中一行。材料hash、协议hash、注册表hash分别放在运行头中，不能拿一个hash代表所有层。

## 预测包的必要字段

一个包严格包含header、shard、predictions三项。可直接查看[A06单片作者包](results/cpu-contract-v1/A06-shard-0.json)和[A08第三片](results/cpu-contract-v1/A08-shard-2.json)。

header固定版本、来源声明kind、run_id、材料/注册表/协议三份hash与execution。execution的producer、revision、settings记录实际产生过程。当前作者包明确声明no_model；未来的外部model_predictions声明仍须由真实运行证据支持，评分器不会仅因这个字符串就认证其来源。

每条预测保留id、request_sha256、attempt、status、raw_text、finish_reason、error。v1只接受attempt=1；同题再次尝试应另建run_id并记录与旧运行的关系。ok只配stop/eos且error为null；length必须配length；error要求错误类型和消息，finish_reason为null。布尔值不能冒充整数attempt或分片索引。

评分器只对正常完成的文本做有限解析。合法但答错为state=ok、correct=false；语法不接受为invalid、correct=null；length/error/missing也保留correct=null，不从半段文本猜已经完成了任务。success只有正常完成且合法答案严格等于金标时才为true。

## 完整分母和分片

分片按冻结记录位置对count取模，每个文件声明index/count。所有索引都必须出现且运行头一致，包内只能有分配给该片的ID。一个已到达的片内漏题可以生成missing；整个片没到则拒绝合并，避免把仍在运行的工作器当成已经失败的若干题。重复ID、重复片、额外ID、错误请求hash都拒绝，不能后到覆盖先到。

全注册行分母90、完整问题组18、对照边72固定。组内所有条件都成功才通过；边的两端都成功且满足指定关系才通过。“关系看起来成立”另列诊断，可能由两端都错造成。分类混淆矩阵只看已知boolean金标和合法yes/no输出，同时列38个已知金标题上的覆盖率与被排除状态。零分母为null并说明原因。

| 作者预测 | 行成功 | 完整组成功 | 对照成功 | 说明 |
|---|---:|---:|---:|---|
| 标准答案oracle | 90/90 | 18/18 | 72/72 | 校验材料与评分合同一致，不是模型满分 |
| 全yes | 27/90 | 0/18 | 17/72 | 38个整数任务格式不接受；二分类F1为54/65 |
| 全no | 11/90 | 0/18 | 3/72 | 二分类F1为0，precision因无正预测为null |
| 全unknown | 26/90 | 0/18 | 0/72 | 32条保持关系成立仍不能算对照成功 |
| 无预测 | 0/90 | 0/18 | 0/72 | 90条missing，分母不消失 |
| 混合反例 | 85/90 | 13/18 | 61/72 | 1错答、1length、1error、1invalid、1missing |

混合反例把S01-Q2-change答成YES；S03-Q1-base文本虽是3但状态length；S04-Q2-mask放作者error；S05-Q1-base写030；S06-Q3-repeat缺失。这五项损失五个不同问题组。两个base失败各影响4条边，另三个非base失败各影响1条，共损失11边。其已知二分类覆盖37/38，TP27/FP1/TN9/FN0，条件F1=54/55；这些较高的条件分数仍不能替代85/90的完整成功率。

## 实际执行证据

- 6a94b6终态exit0：[69项报告](results/cpu-contract-v1/report.json)，53305B，SHA0e2e27670152accd544aba0013f0d18c7b57d9b69e1521347ce5be5bddd1eeb3。
- 93a326终态exit0：[请求准备报告](results/requests-v1/report.json)，90次读回、18无图、81出现、22份唯一像素文件。
- 66b4da终态exit0：[独立CLI评分](results/mixed-cli-v1/scores.json)，三片乱序输入仍得到85/90、13/18、61/72。
- fbc6b3读完69个结果摘要及五条混合失败原记录，并逐值比较独立CLI与A06的summary、90行、18组和72边，完全一致。

上述69检查没有运行真实processor或模型。后续独立的[processor-v1](results/processor-v1/report.json)已完成真实处理器/分词器与23项输入和作者截取检查：90默认solo、6额外预算solo、四行混合左pad、字节相同/不同层、交换/重复/无图及11组输出边界。4e92d5启动session33901，5e761e确认终态exit0；report60375B/SHA2822bb0972e138567dd98693f28fe28dd860d98f8056432361fa600a402af0cd。aa9970读完全部23项结果摘要与实际源码/模板身份。

默认90输入长92—232；混合batch原长93/163/223/223，统一宽223，五次图像出现1080patch。S01一像素红通道200→201后，解码RGB不同而全部processor数组相同；它是数值微扰观察，没有改题目语义金标。14条实际答案变化边的视觉数组均不同；这仍不证明模型能正确使用差异。

运行方式、三档几何、可选预训练连接与CPU至多GPU设计见[模型实验协议](REAL_MODEL_PROTOCOL.md)。没有预训练/随机模型实例化、forward/generate、GPU性能或真实多卡通信结果。请勿把CPU作者序列当成模型能力结果。

最后的[截取到评分连接检查](results/decoder-bridge-v1/report.json)先保存processor-bridge-case-v1.json的手算预期，再将D02已保存的四条作者decode映射到其原注册ID。f56d14终态exit0，结果4/90成功、86missing、0/18组、1/72边，符合预期。只S06-Q1的base/repeat两端同时在场；报告5581B/SHAbaf96a5d5bb1691a36288b605ef5a8082c3b3cf817a17748c433dc7554a88dce。这项没有重跑processor或调用模型。
