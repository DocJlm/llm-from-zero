# 1618接续：源码本地界面已接通，进入独立安装

2026-10-19，父a195ed58；上轮/本轮progress，Goal active。不要重做已经通过的A/packet/持久/模型/ASR/素材/HTTP矩阵，也不要把B初稿和D完整设计改回只有计划。

已落地web_cli_v1.py、web_service_v1.py、web_workspace_v1.py、ui/与web-v1/。复用原Lab96事务/HTTP和easy-vibe衍生Vue样式。首次HTTP34检查/66请求通过；最终补11检查/6请求，浏览器真实上传、作者观察、逐句审核、两修订及最终12项补验通过，控制台0/0。详见assistant-web-v1.md、research/evidence-assistant-web-acceptance-v1.json和浏览器目录。原故障/组件副本保留。当前源码不是独立发行版。

直接下一步：

1. 新建独立llm-evidence-assistant发行，复用选定Lab114模块并改成包内相对导入，分发web-v1/锁文件/许可。依赖未改llm-study-assistant==0.1.0.dev1，统一Pillow12.3.0/jsonschema4.26.0；基础app无须Torch，模型依赖保留可选环境。不静默升级原env或改旧轮子。
2. 已核旧轮子labs/96-assistant-delivery/results/release-build-v7/llm_study_assistant-0.1.0.dev1-py3-none-any.whl SHA0d82e3cc827d95a06899b5409d361751c01f4fefdc0e1a649611a934bffb4a06；旧Store SHA315ea409812f7d47fe00341eec4c948f3f9b78f2de9aa8b13809f4e8124860b7/jsonio SHA0e5820593b4bb680ad4ec0d17c4aa5550a505039a634f538b4af7a8c53bd96f9。包内新bridge要验证安装的旧模块身份，不能再用checkout父目录sys.path。旧resources硬编码llm_study_assistant包资源，不宜复制改名旧包。
3. 实际隔离venv，从wheel在仓库外启动/上传原件/候选/审核/保存/重开/断开和停止，保留产物与实际环境。可以先有限缺权重路径，不默认执行大模型。源码检查不能冒充这一项。
4. 写第8节、六完整练习与交互，审全章并接正式1618和网站验收；后续多模态收束、第17编、家族、原文、Datawhale、整书验收/完整首版公开保持。

已问用户的B音频核听仍pending_user_reply：两WAV已展示，待对照speech-scripts确认漏读/清晰。不要重复发问，不把静音控件检查算听核。收到答复须绑定现有两SHA和真实范围；TTS产物再分发条件待最终公开审计。

所有本批服务句柄24336/61240/19519/91333已终止，Playwright session lab114-evidence-v1已关闭；受控父子进程已终止，HTTP探针也终止。无待poll/新代理。最终QA数据库冻结在research/evidence-assistant-browser-v1/workspace-final，里面只有作者素材/测试记录；连接信息始终在被忽略local-data的同级文件，未复制。

正文67175B/d2a18c19a58f6482a86957ee5776e548f7f2f96634074c560f2132350e85e5d0，七节74小节81公式30显示10来源4图不变；正式244+7。旧1607不含assistant的文件不能覆盖。HANDOFF marker后12558B固定，课程前缀、日志追加；继续私有commit/push，未完成整书前不公开。

补充：最终又修复分页poll归零，217108构建/8547fa五项作者响应控制通过，真实DB不写入；最终界面快照final-source-v2。分页服务42585/浏览器均终止（4321d2/0e398a）。原12项流程/HTTP首轮按版本保留不重复。
