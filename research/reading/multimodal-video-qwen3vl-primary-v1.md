# 1611：Qwen3-VL视频时间与语言连接的采用核查

2026-10-17，从已私有同步78f3efb60f986acc545be3ea06dad7b14bad286c接续。本文是作者研究记录；没有运行Qwen模型、处理器或视频工具，没有下载模型权重、安装依赖或启动GPU。

## 实际阅读范围

报告固定[arXiv 2511.21631v2](https://arxiv.org/abs/2511.21631v2)。PDF实际42页；本批逐页读文字并查看原页PNG的是1–14、20、24–25、33、38–39，共20页。其余22页仅缓存，不能称报告通读，不增加唯一全文论文计数。具体页级观察和身份在multimodal-video-qwen3vl-paper-v1.jsonl；采集manifest的not_read是原采集状态，不回填。

PDF首页日期为2025-12-01，侧栏与arXiv版本日期为2025-11-27，原样保留。页面获取与渲染共88资产；Poppler正常退出但stderr有Symbol、ArialUnicode显示字体提示，已保存。实际查看的图1、表1/10/11/12、图3与提示框可辨；不把未看页面或未核的大比较表当已审查。搜索结果出现的其他页数/日期不是本次固定PDF身份。

代码固定两条来源：

- [QwenLM/Qwen3-VL 96588727](https://github.com/QwenLM/Qwen3-VL/tree/96588727e44c78b25ba03ea03b8e12f7e64fd0da)：工具版本0.0.14，采用vision_process.py、工具README、pyproject与导出入口；仓库主README和完整LICENSE只缓存。
- [Transformers 47b0e478](https://github.com/huggingface/transformers/tree/47b0e478f324b54f177ea7998a0791870fdd0324)：与已安装4.57.3的六个Python文件逐字节相同。实际读完processing328行、video_processing276行、configuration287行；modeling只读1–338及564–1244，共1019行。生成来源modular、旧图像处理器、模型文档和完整LICENSE缓存未读。

合计7文件全文、1文件局部、6文件未读；实际2667行。独立JSONL按文件列范围，不将generated和modular重复算阅读。这里只采用dense Qwen3VL模型路径，未审MoE实现或全仓库。代码头和项目元数据指向Apache2，原许可文件保留在.references，未复制上游源码进提交。

## 从视频数组到文字时间戳

Transformers处理器169–247行先得到video_grid_thw和metadata，再扩展视频占位。以空间merge_size=2时，每个时间组占Hgrid×Wgrid/4个视觉位置。每组前插一段保留一位小数的秒文字，再包围视觉起止标记；视觉位置数量之外还有时间字符串和边界的token成本。

314–325行的时间函数只接indices、fps和merge_size：索引除fps，不足整组时重复末索引；每组首尾时间取中点。传入Python列表时extend会改这个列表；数组先tolist。调用处传的是空间merge_size，而视觉打包用temporal_patch_size，两者默认都为2，不能任改一个后假定仍一致。缺fps时处理器和采样路径均有24回退及warning，不能当作检测出的原视频帧率。

此函数不接逐帧PTS，也不接原片裁剪偏移。真实媒体到metadata的映射须单独验证。普通时间文字不是特殊的一个“时间token”，其分词数量待固定实际tokenizer后测；一位小数也不是事件边界精度承诺。

辅助_get_num_multimodal_tokens的仅视频分支在282行使用只在图片分支赋值的merge_size；可选mm_token_type_ids只标image位置。以上是静态定位，尚未执行证明错误路径，不扩写成所有视频推理失败。

## 两种预处理入口不能混用

Transformers视频类默认patch16、temporal2、merge2、目标2fps、min4/max768；这些是类默认值，不是论文2048帧评测上限，也不代替模型仓库preprocessor配置。采样用linspace端点加round的索引网格，不等于对每个物理时间槽找最近PTS。smart_resize用时间长度乘空间面积做预算；奇数帧末尾复制在默认temporal2时补成偶数，非默认temporal值的补齐不能未经检查泛化。

qwen-vl-utils已自行解码/抽样/缩放。README的Qwen3示例显式传image_patch_size=16、return_video_metadata=True，解包metadata后传do_resize=False；process_vision_info返回do_sample_frames=False避免再次抽样。缺少这些配套参数，不能把两条入口说成相同。

工具的torchvision路径先按秒裁剪再生成裁剪后0起索引；decord/torchcodec路径则先按fps计算原片start/end索引，再以原片索引取帧。自动后端选择和异常回退可能改变时间参考系；这是源码观察，未实际调用解码器。工具calculate_video_frame_range使用闭合末索引、ceil起点/floor终点，不是Lab107 A的半开区间合同。读者正文不将上游差异改写成本书已验证的统一行为。

图片列表路径构造的metadata使用顺序0..n-1、sample_fps默认2，并可另外指定raw_fps。单改raw_fps而不对应调整indices，会改变送给时间计算器的秒数；它并未自动找回原片中每幅图的真实索引。相同图片列表可以由不同采样历史产生，像素本身不能恢复这些历史。

## 视觉块、空间合并与跨时间关系

video_processing242–259按batch/时间组/空间合并大格/格内位置/通道/组内帧/块内行列排数据。T=4、H=64、W=96的已备好输入，在不再resize/sample、patch16/temporal2/merge2时，网格为(2,4,6)，48个原始块，每块3×2×16×16=1536数；空间合并后12个LLM视觉位置，每时间组6个。该例为作者形状推导，非实跑输出。

modeling59–106用Conv3d投影局部两帧块，再由MLP merger把空间2×2特征合并；不是对四个feature简单平均。564–755给视觉塔的二维位置、绝对位置插值和cu_seqlens；168–248的注意力按cu_seqlens划分时间组，组内非因果，默认路径不在视觉塔里对所有时间组做全局注意力。不同组之后经文字/视觉混合序列进入有causal mask的LLM。局部两帧已经混合信息，因此“LLM自回归”不自动表示逐原始帧无前视的流式模型。

get_rope_index将video_grid_thw的时间组拆成t=1的多个块，块内时间坐标为0再加序列偏移；秒数通过文字内容传递，不能再画成时间ID直接等于物理秒数。交错MRoPE仍保留三轴频率：默认[24,20,20]下64个旋转频率槽，H占1,4,…,58，W占2,5,…,59，其他24槽给T。实际型号需以所选config为准，未把默认构造器当发布模型配置。

DeepStack读取config指定的视觉层，分别投影并在LLM相应早期层后仅加到视觉位置。它不增加序列位置，但要计算、存储额外特征和merger。表12是内部15B-A2B、200B预训练、无后训练的消融，平均74.7→76.0而TVQA80.6→80.5，不能宣称每项提升或对应公开所有型号。

## 训练与评价的采用边界

报告3.2.7把时间文字、短到长caption合成、时空定位标注和自适应采样放在同一数据流程；第3.1节的扩窗训练同时调整数据混合。不能把改一个时间模板或max_position字段说成获得长视频能力。对本书实验的启发是保留完整作者真值、实际输入可见证据和目标答案三层，尤其区分事实真值与输入能否支持回答。

5.9的协议为最多2048帧、224K视频tokens，Charades4fps而其他2fps；每帧上限768用于VideoMMMU/MMVU，其余640。上限需要联合满足，不可全部相乘当输入长度。作者承认对照模型512/256/100帧输入限制不完全公平；正文不据此直接给同预算榜单。视频基准原始协议仍待回到Video-MME、Charades-STA等原文，读到名字不增加这些论文已读数。

图3找针使用插入的显著帧、1fps、动态分辨率，原生256K与YaRN外推1M不同。它测试特定检索/回答条件；不能支持任意两小时视频全部事件、细节与因果100%正确。图注写百分比、色条0–1；没有逐格样本数与区间，不生成假热图或实测曲线。

页38–39已读全部视频提示：字母选择、秒单位定位、另带图片的VideoMMMU适应题与MMVU答案模板不能混用。思考模板同时出现仅字母和逐步分析要求，评价时须明确最终答案提取。定位提示写秒还不够，还需区间、解析与IoU规则。

报告另有几处暂不采用的文字疑点：页2的three/four dense数目、页13–14的79.4/79.0却称胜出，页6语言数量措辞。本批不扩展无关排行榜审计，留待实际采用相应家族结论时核完整表格与版本。

## 后续有限检查与未完成项

C2仍未冻结/运行。拟先固定实际小型号config/tokenizer/preprocessor及基类metadata路径，然后设计并先提交独立预期：完整坐标打包与48→12位置、双样本/双视频顺序、奇数帧重复、indices/fps中点与一位小数碰撞、缺fps、已抽帧禁止二次抽样、非方形三轴位置、视觉组隔离、DeepStack仅视觉位置、辅助计数异常。拒绝条件须与错误类型/字段绑定，不以任意异常为通过。

保持报告未读22页列表；如果后续要做完整报告带读或采用未读比较结论，须补齐文字、原图表及具体观察。TimeSformer其余C、完整D资源/模型实验、第6–8节、六解答、全章审校和正式站点仍待继续。没有新的16编独立代理审阅授权；本批由作者完成。
