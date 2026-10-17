# Lab107 A：精确时间、抽帧与可见证据

2026-10-17，执行前规格v1。作者材料在timeline-inputs-v1.json，独立手算预期在timeline-expected-v1.json。本规格冻结时尚无处理器、实际运行日志或媒体文件。所有时间与状态为作者构造，不是摄像机、模型或硬件测量。

## 1. 采用的表示

一条视频源有source_id、time_base=[分子,分母]、origin_tick、end_tick和按呈现时间排序的frames。tick与duration使用有符号64位整数的十进制字符串，避免后续JavaScript把大整数先转浮点；time_base是正整数比，分母不为零。中间算术用Fraction；输出秒写约分的`分子/分母`字符串，整数可写无斜线形式。bool不是整数。

帧含frame_id、pts_tick、duration_tick、content_id、作者状态。frame_id唯一，PTS严格递增；content_id可以重复。duration为正整数tick或null，null表示未知。已知区间不得越过下一帧PTS或声明片段end；小于下一PTS表示未知覆盖缺口，不能默认补满。严格输入范围为origin≤PTS<end。时间字段缺失、重复或倒退时应以原因拒绝本严格路线，不默默排序、平均、补帧或改用best_effort；这不是声称这类实际视频一定无效。

共用参考时间为t=(PTS−origin_tick)×time_base。片段范围[0,(end_tick−origin_tick)×time_base)。末帧持续时间不能仅由“还有一帧”猜测；声明end不自动成为该帧duration。原PTS、单位、origin和duration来源必须留在输出。媒体epoch不是拍摄日期。

## 2. 作者画面与状态

七帧的PTS为1000、1040、1120、1160、1320、1400、1440，单位1/1000秒；共同起点1000，片段终点1520。持续tick为40、80、40、160、80、40、80。相对时间0、.04、.12、.16、.32、.40、.44，结束.52秒。

蓝卡位置依次为left、slot、slot、slot、right、right、right；灯只在F2亮。F1/F3相同内容，F4/F5/F6相同内容。因此七个源帧只有四种像素状态；本A只使用content_id与声明状态，尚未画图或验证像素。真实媒体路线必须另存解码像素身份，不能把content_id冒充SHA。

作者灯亮区间为[.12,.16)，持续1/25秒。卡片进入/退出状态从F1/F4开始；该时间是合成素材的已知设计，不从相机离散观测推定连续动作瞬间。B的实际素材需另冻结原始像素和编码规格。

## 3. 三种选择与槽位

采样请求使用相对共同参考的精确秒。q不在片段半开范围内时返回out_of_segment，不夹到端点。

nearest_pts在所有有效源帧中最小化|t−q|；相等时取较早PTS。输出signed_error=t−q、abs_error及future=(t>q)。可选max_error，超过则为too_far，等于阈值仍通过。它是离线政策，不能当作在线算法。

causal_previous仅在t≤q的帧里取最大t；没有则no_past_frame，有容差但超限则too_far。其语义是最近已有观测，不承诺q时仍显示该状态。

hold_interval只选已知且包含q的[t,t+duration)；落在未知末帧持续范围时unknown_duration，落在显式缺口时uncovered。它与最近PTS不同，也不是“物体仍然如此”的推断。先做片段边界判断；无源帧返回no_frame。

K个均匀槽的请求点为q_j=(j+1/2)×D/K，j=0…K−1；K必须正整数。这是本实验定义，不借用任何库的linspace/round隐含政策。逐槽保存成功或原因，不去重后伪称所有槽均成功；另报告唯一frame_id和唯一content_id数。显式空请求列表合法，比例为null。

## 4. 时间变换与证据

裁剪比较两种合同：PTS位于[a,b)的帧，与已知显示区间和[a,b)有正长度交集的帧。输出应标明采用哪一种；重置以指定clip_origin=a进行，原时间=新时间+a。不能擅自拿第一张选中帧代替裁剪起点。重叠区间不得扩写成整个源帧持续时间。

音频采样点的共同时间为(audio_start_tick+i)×audio_time_base−video_origin_tick×video_time_base。只采用给定共同媒体时轴，不能跨不相关录制直接相减。独立归零的反例单独保存。漂移例仅为正仿射映射t_common=scale×t_local+offset，不是校准过的设备数据。

正长度预测区间与真值区间IoU=交长度/并长度；不相交为0，未知预测为null，不把未知算0或删分母。零长或反向区间拒绝，不定义为满分。可见性判断只回答选中帧是否含作者灯亮状态；没有抽到应输出unobserved，不能输出event_absent。

独立包排序表只展示合法的教学PTS/DTS与I/P/B顺序，pts≥dts；与七帧VFR例是两个不同材料。它不是FFmpeg实测，也不假定每个实际包恰好对应一帧。大整数例只验证精度边界，不是假造超长摄像记录。

## 5. 检查与执行限制

预期先落盘，未来处理器只接输入，不能读expected文件或回填声明真值。独立核对器负责把输出与预期比对；保留首次差异、实现副本、输入/输出/版本SHA。输出到仓库内新目录，已有目录与外部目录拒绝。不得修改v1预期以迎合实现；发现规格错误必须记录原因并建立新版本。

本A采用标准库，不解码媒体、不导入模型、不访问网络。B/C/D分别补实际媒体、采用模型代码和完整资源/训练设计；A通过不代替任何一层。教学输入的非法变异只是未来拒绝预期，不写成已执行成功。
