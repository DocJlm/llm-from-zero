# Lab114下一步：素材与完整应用

2026-10-19，父7a35e309。ASR来源链已实现，详见assistant-asr-v1及本批acceptance。Goal保持全书完整范围。

- 当前统一入口workspace_cli_v3.py、model_cli_v3.py、asr_cli_v1.py；Qwen仍qwen_adapter_v2，Whisper用whisper_adapter_v1。持久链workspace_v3→workspace_model_v2→workspace_asr_v1，packet_v4读旧v1并生成含ASR的v2。保留所有旧版与首次证据。
- 37项新检查通过。实际原生前端1秒音得到16000点/80×3100；Qwen-v3读登记作者派生得到318token。完整ASR/VLM均未执行，没有识别成绩。asr_control不是合成纯音中的人声；词引用回父输入窗口，不用预测段时间冒充逐字对齐。
- 七节正文仅制作状态更新，公式/来源/正文不改；仍74小节81公式30显示10来源4图。完整模型设计已完成，不重写。B原创图声仍未制作/核听。
- 直接推进B原创素材与核对、任意新素材的受限导入、新Vue界面/只按ID访问媒体、依赖统一/独立可安装包；第8节六题与交互、全章审校正式1618及网站验收。不要继续重复A/packet/持久/Qwen/ASR既有通过矩阵。
- 脱离源码安装尚未验收：旧全局源码环境Pillow12.0.0/jsonschema4.25.1，Qwen/ASR检查环境12.3.0/4.26.0，ASR从已核固定上游缓存导入；迁移到发行包时必须明确整合。
- 11199已终止，所有五个CLI子进程完成，没有待轮询句柄。上轮本轮progress，无新代理/依赖/权重/ASR/VLM/GPU/TTS/build/browser/论文或Datawhale信用。私有备份持续；HANDOFF历史后缀12558B固定。
