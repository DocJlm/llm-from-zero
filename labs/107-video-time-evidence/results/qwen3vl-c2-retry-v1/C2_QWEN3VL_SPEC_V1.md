# C2：视频数组怎样变成带时间的模型输入

2026-10-17执行前规格。当前材料中的actual_results=null；没有C2处理器或运行结果。先冻结本规格、作者材料生成器、inputs与expected四原件并私有提交，再实现与首次执行。不得用实际输出回填冻结预期。

## 固定来源与实际执行范围

模型小文件为Qwen/Qwen3-VL-2B-Instruct的89644892e4d85e24eaac8bacfd4f463576704203；代码为Transformers4.57.3，固定47b0e478f324b54f177ea7998a0791870fdd0324。前一轮Qwen3源码manifest、本轮contract及contract-support manifest、逐文件阅读记录共同给出来源身份。所有采用源码须在运行前核SHA及与安装文件字节一致；源码快照保存在.references，不随实验提交。

实际2B配置：视觉24层、宽1024、patch16、temporal2、空间merge2、输出宽2048、DeepStack索引5/11/17；语言28层、宽2048、16个Q头与8个KV头、head_dim128、MRoPE24/20/20、最大位置262144。图像size上下界65536/16777216，视频4096/25165824。这里只用配置确认合同，不实例化完整2B模型。

C2分四类证据，分开报告：

1. V/P/T：真实安装的Qwen3VLVideoProcessor、Qwen3VLProcessor、固定本地Qwen2TokenizerFast及时间辅助方法。用Qwen2VLImageProcessorFast按固定图像配置构造组件，但本轮不传图片或运行图像预处理。仅模板渲染时tokenize=False，随后明确传作者视频数组；没有媒体文件、URL下载或解码。
2. I/D：调用实际类中的位置、交错频率和DeepStack方法，必要时以仅含真实配置的轻量self上下文调用未绑定方法；不是实例化或前向完整语言模型。不得重写算法后称上游执行。
3. A：仅构造原生Qwen3VLVisionAttention小组件，宽4/1头/CPU float64/eager。所有Q/K/V及输出权重、偏置由inputs明确给出；初始化随机值被完全替换。它验证分组注意力合同，不是训练好的2B权重或语义能力。
4. O：三项已读上游限制的直接观察。必须得到指定异常类型和全部消息片段；意外异常、导入失败不能算通过。项目适配层拒绝R另列，不能把适配层保护说成上游已有功能。

禁止权重下载、完整模型初始化、optimizer、GPU、媒体后端、网络和自动安装。运行进程预先设置HF_HUB_OFFLINE与TRANSFORMERS_OFFLINE；分词器只从固定本地目录以local_files_only=True、trust_remote_code=False加载。现有真实依赖缺失时保留首轮启动失败，不用假模块、换版本或静默安装绕过。

## 原创输入和独立预期

inputs保存完整确定性视频生成规则、metadata、用例和拒绝变更；expected保存八组完整逐标量打包参照、全部预期token ID/字符串/位置及组件结果。作者生成器仅用Python标准库、坐标循环和Fraction，不调用被测处理器、分词器、Torch或NumPy。172032个打包参照标量不是上游运行输出。

坐标视频的每个数为offset + 100000*t + 10000*c + 100*y + x，TCHW顺序，所有值低于2^24，使用float32且关闭rescale/normalize。它们是追踪坐标的编号，不是RGB。单独的rgb2为uint8恒色[0,128,255]，开启实际rescale与normalize，期望各通道-1、1/255、1。所有路线关闭resize；仅V05明确开启帧采样，其余保持已给定帧。

| 项 | 执行与必须核对的结果 |
|---|---|
| V01 | 4×3×64×96，grid[2,4,6]，48×1536完整值；对应12个LLM视觉位置 |
| V02 | A形状、B形状、A形状三个视频；恢复原输入顺序，合计40×1536，不只检查shape |
| V03 | 3帧32×32；末帧复制，grid[2,2,2]，完整8×1536，不能偷偷丢末帧 |
| V04 | 两帧恒RGB，grid[1,2,2]、4×1536，逐通道归一值如上 |
| V05 | 原始16帧、10fps、目标2fps；min4约束后索引[0,5,10,15]，8×1536与源帧对应；元数据fps仍10 |
| P01 | c4的完整聊天模板、展开文字与37个token ID；两组时间0.2/1.2，各6个video token；像素参照V01 |
| P02 | 两行样本，第一行两个视频、第二行一个；未pad长度55/18，右pad到55；原视频顺序c4/odd3/small2，全部像素/视觉段/metadata对应 |
| P03 | 明确省略metadata，观察默认索引0–3与fps24警告；时间0.0/0.1，不能标成读出了原片fps |
| P04 | 原索引100/102/103/105、1000fps；两中点0.101/0.104，最终文字都0.1；这是格式碰撞而非模型预测 |
| P05 | 纯文字Q，ID48、mask1，无视频字段 |
| T01 | 奇数索引列表被补末项，时间[0.2,1.0]；同值ndarray原件不被extend，必须记录两者副作用 |
| T02 | 同四个索引改fps20，时间[0.1,0.6]，像素不参与此计算 |
| I01 | 作者直接给19个文本/视觉占位ID及非方形网格，全部三轴位置与delta=-6逐值核对 |
| I02 | 添加长度5样本；左/右padding都查，pad位置保留1，deltas为[-6,-14]；不把padding当视频位置 |
| I03 | 带轴/序号标记的频率张量；完整128个输出、H/W/T槽归属与T平面原地变化；这些标签不是实际旋转角 |
| A01 | Q/K全0、V和输出投影为单位；边界[0,2,6]分别给两组均值。第二组加100不改变第一组；合并边界[0,6]作反例 |
| D01 | B2/L5/D3的全部隐藏值；仅4个指定视觉位置相加，其他位置逐值不变，返回同一张量对象 |

P项中的简短Q/A是作者选定的占位问题，用于核对数据合同。时间字符串的ASCII片段及ID来自已读词表和模板，尚未经分词器运行确认；若首次运行不一致，保留失败并分析，不按输出改预期。分词器大数据文件只做结构一致性检查，不称逐词语义通读。

有padding的P02按完整input_ids及attention_mask核对；expanded_text指有效位置的文本，解码比较时先按mask取有效token，不能把padding的endoftext标记混进原文。视频数组字段即使形状相同，也必须与行、视频和视觉段逐一对应。

## 三项上游限制观察

O01直接调用仅视频的_get_num_multimodal_tokens，预期AttributeError且消息含get_number_of_video_patches。当前继承链中未找到该辅助方法；此前看到的merge_size只在图片分支赋值是更后面的静态疑点，不注入替代方法去人为到达它。

O02调用视频sample_frames时同时给num_frames=4和fps=2，预期ValueError且含mutually exclusive。O03将P01完整输入按max_length=1截断，预期ValueError消息同时含Mismatch in、video、token count。不得将任何其他错误视为等效通过。

## 项目适配层的拒绝合同

以P01解析后的独立副本为envelope：videos为视频规格列表、metadata为对应列表、rows含每行video_count、do_sample_frames默认为False。inputs的每个R都给出set路径和值。只有R14的明确标记{"$float":"nan"}在构造拒绝输入时转换成非有限浮点，不允许它进入正常数据或JSON输出。

检查顺序为资源/形状正整数与上限→3通道→H/W可被32整除→行占位总数→metadata数量→fps类型/有限/正→索引长度/整数非bool/范围/非递减→已抽帧禁止再次采样。资源限3视频、2文本行、每视频T≤16、H/W≤96，总输入标量≤500000；这些只是本次有限CPU合同，不是模型能力上限。各维必须为正整数且非bool。相同帧索引重复可以合法，禁止的是倒序。

| 拒绝项 | 固定错误代码 |
|---|---|
| R01/R02 fps为0/负数 | fps_positive |
| R03 bool充当fps | fps_type |
| R04 索引少一项 | indices_length |
| R05 bool充当索引 | index_type |
| R06 索引达到源帧总数 | index_range |
| R07 索引倒序 | index_order |
| R08 metadata数量不足 | metadata_count |
| R09 四通道输入 | channel_count |
| R10 高65不满足固定打包倍数 | spatial_multiple |
| R11 对c4稀疏输入再次采样 | resample_presampled |
| R12 视频占位数与数组数不同 | placeholder_count |
| R13 T=32超出本次资源上限 | resource_bound |
| R14 fps为NaN | fps_finite |

拒绝必须是本项目C2InputError且error_code相符。不能用IndexError、导入异常、任意RuntimeError替代。P03缺metadata是明确命名的原生回退观察，单独允许；正常业务合同不能因此省略来源时间。

## 结果保存和判定

正常17项、上游限制3项、项目拒绝14项分开统计。每项保存完整输入身份、实际像素/位置/token/metadata或异常和检查细项。坐标浮点中的整数逐项相等；归一化float32 atol/rtol均1e-6，时间均1e-12，attention atol1e-5/rtol1e-6；文本/整数/布尔与对象身份按精确合同。处理器核心不能读expected，独立外层核对全部值，不能只取头尾或只比较自身两次运行。

首次输出目录为results/qwen3vl-c2-first-v1；已有目录、Lab结果根外路径、python -O均拒绝。保存四冻结原件、本次core/runner副本、源身份、环境包版本、配置实际值、stdout/stderr/argv/returncode。启动失败也先有report，保留首轮状态及未运行项；后续修复进入新目录。原A/B/C1不为续作重跑。

C2成功只证明这些输入和小组件合同。完整训练、视频语义回答、长视频定位、模型权重推理与CPU至多GPU实验D分别交付，不能以34项程序检查替代它们。
