# 证据笔记：独立安装源码

本包属于《零基础入门大模型》Lab114。先安装随课程提供的未改llm-study-assistant==0.1.0.dev1轮子，再安装本轮子；Pillow12.3.0/jsonschema4.26.0由pip解决。旧依赖不承诺已发布到PyPI，不要凭包名猜下载地址。课程发行目录给出两轮子的实际SHA。

安装后执行llm-evidence doctor，或python -m llm_evidence_assistant doctor。首次启动：

```powershell
llm-evidence serve --workspace ./my-study --initialize --connection-file ./session-001.json
```

在浏览器打开输出origin，使用本次连接文件中的capability。重开同库去掉--initialize并换新连接文件名。Ctrl+C停止；可用--stop-file指定尚不存在的文件，在文件出现后收尾。界面上传自己的RGB PNG/PCM16单声道WAV，只接收文件字节。勾选材料、写问题、明确操作者观察、回看依据、逐句审核，再独立保存。旧笔记保存时的审核状态不被后来的审核覆盖。

workspace/model/asr/import/resolve透传原实验对应命令，运行各命令--help查看字段。基础包没有Torch/Transformers/Whisper或权重。配置--qwen-python或--asr-python时，目标Python环境也须安装同一新包和旧依赖；模型源/元数据/权重身份按包内两个锁文件核对，不由程序自动下载。缺依赖失败不能称模型执行成功。

制作状态与实际验收见主项目研究记录。本源码包含完整预编译前端；从sdist执行python -m build可构建。修改ui时在ui执行npm ci --ignore-scripts --no-audit --no-fund和npm run build，随后从项目根执行python tools/refresh_manifest.py，再构建。改业务代码同样需显式刷新清单。身份清单用于核对发行完整性，不是签名或对本机文件修改者的隔离。

Python运行层源映射见source-projection.json，17个复用模块仅改相对导入，bridge另接已安装旧包，另有新入口/身份检查。无权重、原始录音、数据库、凭据、上游教程快照或第三方字体。原作者/许可见包内licenses；界面继续基于Vue和easy-vibe衍生样式，无原站品牌/备案背书。
