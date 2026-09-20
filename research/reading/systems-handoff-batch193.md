# 系统/应用研究交接：第193批

2026-09-20。只做本组固定语料研究；没有运行上游、支付服务、修改书稿或发布。完整媒体阅读仍未完成。

191–193新记34媒体路径：hello-gpu 8张PNG、zero-to-sglang 13张中文及9张英文配图逐图实际看；另4个英文路径与已看的中文图下载字节完全相同，明确重复映射。英文新增公式和措辞也独立核读，未按“译文相似”去重。输出截断的三张KV图已重新一张一调用查看，不继承失败调用为已读。

## 对本书有用的发现

- GPU作者图的有效字节率不等于HBM实测流量。matmul/attention/rmsnorm正文引用SVG，本次看的是PNG版本，SVG仍待核，不能把格式不同直接判作同图。历史软件/测量日期、3进程样本、两个纵轴和特定输入条件均留在逐文件记录。
- zero-to-sglang中文图2-4单层写 `2Nd²+2N²d`，用它的d=4096、L=32、N=1000算得1.335885824 TFLOP；图表写14.5。正文155–164行另用 `24Nd²+4N²d`，N=1000得13.409189888、N=3000得43.373297664。表中其余行并不由同一公式产生。英文图同样存在该差异。
- 更关键的是：总FLOP除以峰值FLOP/s得到秒。图中按一秒理论预算计算的2.3%–86.5%不能推出实际GPU利用率，也不能支持“N≥16000接近峰值算力”。正文把两个请求总token N用于attention的N²项，还需根据各请求长度取平方和。`systems-sglang-image-arithmetic.json`给出自己的整数复算和一个1500+1500的有界反例，没有把这个反例说成作者实际batch。
- 中文/英文KV占用576/4608实际为MiB，0.5625/4.5为GiB。8倍是固定形状稠密KV的增长，不是整个请求含权重和临时空间的显存增长；Qwen配置仅作为教程的历史输入假设，本次未核新模型卡。
- 英文图4-2额外增加的下标不一致：上一轮采样写t+1；历史K_{1:t}又追加K_t，attention仍用K_{1:t}；末token显示E5。英文图4-1的It未明确指Q、统一d_model也不能直接套GQA。课程需自己定义当前输入位置、已缓存位置与输出采样位置，不能照搬公式图。
- 英文训练/推理协作图把INT8描述为必须训练时做QAT，误排除了PTQ；“不做推理训练就不可能”的表述也混淆训练可执行和训练得到可靠评估。

以上均为固定截图/旁文与独立算术的静态审校，不把它升级成A100测量、当前框架复现或原论文全文核查。资料截止仍以固定提交为准。

## 当前覆盖与剩余

11仓库母集6060；下载3282，全部SHA通过；批记录3227，加39短稿为3266路径；独立完整正文仍602。状态full_text_read 2315含源码、配置、媒体，不是正文篇数；duplicate87、non_tutorial861、partial3、unrecorded2794。

媒体2579，2421还无逐文件记录（2409图片、12音视频）；至少1362被独立正文引用。按实际上下文新分类80，2499仍待分类：53解释图、9表、10曲线图、1教学界面、2封面/logo、5字节重复。早期已有记录的媒体继续保留原read_scope，尚未自动通过本轮角色核对。

新增`systems-media-context-refresh.py`只合并手工逐文件上下文，不根据后缀/下载/引用自动标已看；对重复key会报错。已与全母集审计和systems-refresh一起实际运行。母集仍为all_reading_complete=false、image_audio_video_review_complete=false。

接下来继续zero-to-sglang GPU/benchmark/系统请求图，及RAG/Agent原理图，再按实际依赖核截图。音视频播放、Notebook内13个PNG/200HTML/8JS富输出仍不因源码已读而清空。39短稿、9上游不完整稿、2损坏Notebook格式、3遮挡截图、不可得外部依赖继续保留，详情仍见完整例外审计。

逐文件证据：`systems-batch191-gpu-performance-images.jsonl`、`systems-batch192-sglang-prefill-kv-images.jsonl`、`systems-batch193-sglang-english-prefill-kv-images.jsonl`，及对应`systems-media-context-batch191–193.jsonl`。下载与状态清单已刷新至manifest，汇总以`systems-corpus-audit-summary.json`和`systems-media-context-summary.json`为准。
