# 混元翻译代码采用之后

已读固定Hy-MT2评分/SFT入口与三HF结构配置。30评分路径+26模板mask/loss+25原创合同检查通过；2纯logits loss/1tensor backward、0神经模型/更新、9模拟裁判/0真实API。四候选v2和协议v2已修，旧版保留；正式361+7不变。

直接下一：实施原创预约通知实验，建议在空闲的labs/156-reservation-translation建立正式实验目录（先确认编号/目录尚未占用）。采用本目录experiment-design.md与protocol_contract.py。

1. 先做语义AST、双语独立渲染、按内容族划分和只读输入/真值分离；固定seed、全分母、同源bootstrap。建立独立受限解析器与语义/约束/联合评分，正负对照覆盖否定、条件、单位、主体、变量、合法JSON但意义错。protocol_contract只有身份/得分界限/JSON叶约束，不冒充完整语义评分器。
2. 然后既定teacher/student Transformer、SFT与on-policy/参考前缀对照、候选融合。CPU12步诊断与5+7恢复验证真实状态；完整CPU与单/多GPU按预算设计明确标注。独立验证选点、失败分母、模型/数据hash、包外重建与推理隔离不得省略。
3. 不复制上游评分失败默认通过、跨语言fallback或全-100目标进入优化器的行为。若引入裁判，保留unknown上下界、显式离线/在线模式，默认无API。仅FP32解码量化权重的误差实验不叫原生加速。
4. 用真实实验补四候选，再正式家族/三报告/实验页与交互、资源包、搜索/进度/书签/公式/移动验收。不要把本批81协议检查说成预训练翻译质量或完整上游训练复现。
5. 继续其余已批准家族、专用模型、17方向与Datawhale逐篇、全书最终公开验收；保持Goal active、原私有仓库备份。

未解但不阻塞原创教学：论文WMT13/12方向映射、量化表指标口径、比赛checkpoint映射；完整FCPT未由现有SFT入口证明公开。源码/数据全文与部分/结构扫描范围见reading/hunyuan-mt-code-v1.md。没有把LF/DeepSpeed整套运行、真实BPE或7344行语义通读补记为已做。
