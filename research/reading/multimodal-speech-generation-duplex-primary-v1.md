# 1610双工与打断：来源阅读与采用边界

2026-10-16。1400f8核父ffec3647=origin/main且洁净。上一批B首次15组与另14边界已实际通过并提交；本批从第7节研究接续，未重跑旧实验。

## VAP两份正式会议文件

952844下载ISCA正式文件；e4f044用pdftotext/Poppler转5页与2页，渲染均exit0且stderr空。1d03d7完整读2022前3页，282bf0读其后2页及2023两页；随后两批逐张查看2022全部5原页图及2023全部2原页图。均包含参考条目，未运行作者代码、下载权重或听演示。

| 文件与页 | 具体观察 |
|---|---|
| [2022，第1页](https://www.isca-archive.org/interspeech_2022/ekstedt22_interspeech.pdf#page=1) | 区分语音活动与话轮；模型输入图含当前/历史VA，自监督不等原始音频无需任何活动表示。 |
| 2022，第2页 | 2秒窗口分四种长度、双方共8位/256状态；只给边缘概率不足以确定真实联合依赖，但独立乘积仍是一个有假设的联合模型，不照抄“不能统计建模”的过强说法。 |
| 2022，第3页 | 四个任务各有事件筛选和评测时段；BC的未来静音条件用于离线标签，不能偷放进在线判断。 |
| 2022，第4页 | 混合单声道+CPC100Hz与VA历史，11训练/验证划分共享135测试对话；weighted S/H .899与SHIFT类.510不同，阈值在验证集选择。 |
| 2022，第5页 | 30条参考只读题录，不算被引原作全文；版权/DOI保留在原PDF，未搬用图像到正文。 |
| [2023，第1页](https://www.isca-archive.org/interspeech_2023/ekstedt23b_interspeech.pdf#page=1) | 双声道16kHz、图标50Hz，采用共享/交叉注意力；与2022输入结构分开。bin多数活动为正，平票细节未展开。 |
| 2023，第2页 | 四段示例不是系统成功率；跨说话人归一化活动值不代表双说/双静音不存在。图轴p0…p3与部分caption p1…p4不一致。 |

2022论文为5页/2694552B/SHA1487230b5dd957548c2e282a288a269dd89ec6e72744612915d777f1dc8c8d12，2023为2页/658452B/SHA7e7213d2e4b2f39faa56398cc67f8ec75b8b6a0454566a5ddb10e2e9cae9cbab。采用出版原件，未与arXiv逐字比对。

阅读用于说明“未来活动预测→事件概率→动作政策”的层次。本书的双位联合分布、成本阈值与中文对话材料为另写的作者算例，不抄论文权重/分数当实测。未来标签跨度不等运行必须等待同样长；声学前端实际前瞻仍需按具体实现核查。

## Moshi固定客户端文件

599b65获取既定1fbbf36提交树；952844下载六文件，d536bb补取UserAudio组件。6105fb全文读四文件，b825ac读useSocket与Conversation全文，d536bb读UserAudio全文。七文件均为静态阅读，未构建或在浏览器运行；不是整个客户端通读。

| 路径（相对client/src） | 证据 | 具体观察 |
|---|---|---|
| pages/Conversation/hooks/useUserAudio.ts | 6105fb | 将约束交getUserMedia，再用Opus recorder；编码配置24kHz/20ms帧/最多2帧一页。数据回调未按VAD筛选。48k时间位置注释涉及库接口，未读该依赖而不推广到所有Opus API。 |
| pages/Conversation/components/UserAudio/UserAudio.tsx | d536bb | 请求echoCancellation/noiseSuppression/autoGainControl=true与单声道；按连接状态发送音频。请求值不是抑制效果测量。 |
| pages/Conversation/hooks/useServerAudio.ts | 6105fb | 解码worker→PCM→worklet，连接时reset；统计中的missed是累计渲染时长减实际复制时长，不等网络丢包数。 |
| audio-processor.ts | 6105fb | 初始80ms+额外10ms，超初始总100ms门槛时丢旧样本到90ms，再调整余量；timeInStream随丢弃推进，但actualAudioPlayed不增。它与B拒收新块的政策不同。 |
| pages/Conversation/hooks/useSocket.ts | b825ac | 握手后标connected；10秒无消息检测是连接活性，不是用户话轮判断。stop关闭连接，未因此证明已交设备的音频立即停止。 |
| pages/Conversation/Conversation.tsx | b825ac | 会话连接、录制/下载与UI状态在同组件；stopRecording用于录制图，不能从函数名推定扬声器清空。没有采用URL中的认证/邮件字段或执行示例。 |
| pages/Conversation/hooks/audioUtils.ts | 6105fb | 仅clamp辅助，未含回声消除或轮次模型；读过此小文件不扩大成所有音频工具阅读。 |

原根MIT许可沿用moshi-code-v1已读记录；AudioCraft许可只对应此前相关Python来源，不套到所有前端文件。原文件不上Git，正文只做固定SHA归属引用，不复制客户端实现。依赖SDK、浏览器实现、全部媒体资源释放行为及真实取消效果未审计；不因局部未见某字段而断言整个项目没有相关能力。

重点采用：丢旧内容能降低队列延迟，却制造未播放区间。此时“最大流位置”不是“用户已听到的连续前缀”，历史整理须保留区间/词对齐的不确定性。本书generation合同为原创控制器设计，不声称是Moshi现成协议。

## 媒体采集草案的七条选读

[W3C Media Capture and Streams，2025-10-09候选推荐草案](https://www.w3.org/TR/2025/CRD-mediacapture-streams-20251009/)，不是正式推荐标准，也不是浏览器兼容性证明。952844缓存HTML1064169B/SHAa5b825c2f691cb776575a25eddf24c78aa43b93d32c5eff1a749fff798383a27；ab35a7完整读七个选定条目，提取3268B，范围记录在manifest。

- getSupportedConstraints：识别支持哪些约束名，不是当前启用值。
- getCapabilities：该来源可提供的设置范围。
- getSettings：当前目标设置，可能与实际测量表现不同。
- supported echoCancellation字段：其true不能当抑制质量分数。
- capability echoCancellation字段：支持/可切换取值，草案还涉及模式。
- settings echoCancellation字段：当前设置类型，不是误差测量。
- echoCancellation定义行：试图去除播放回录，处理本身可能引入伪影。

仅这些条目完整阅读；草案其余部分、模式的完整算法、浏览器支持表和实现未通读/运行。不要把所读定义行外的网页摘要补记为全文。

## 沿用与未知

b825ac定点复核Moshi v2 p15/16/21及旧README128—191：实时固定用户音频、自己文字为音频条件，训练中有回声/噪声增强；这不等终端AEC或强制停止保证。原67页阅读不重复计数。

本批新增完整出版文件2份，共7页；新增客户端全文7文件、草案局部7条。Datawhale新增全文0。没有用户录音、设备测试、VAP/Moshi执行或上游代码修改。此来源记录生成时，第7节待写作与静态/作者核对；C/D及整章/全书验收继续原范围。
