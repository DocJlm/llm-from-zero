# 1618 · 从已安装的程序回查证据

2026-12-09。先核对站点可下载内容，再在仓库外安装和运行。以下记录按操作区分。原安装包、首轮有限检查、旧构建记录与用户原听核记录都保留。

## 保存成功，为什么点不开？

在 [dev1 复跑](part16-lab114-installed-dev1.json)中，保存接口已成功返回，界面显示修订号，随后还要请求一次工作库列表。故意暂缓这次列表请求，立即点“重新打开这份笔记”，原按钮可点，客户端却在忙碌时直接返回，根本没有发出读笔记请求。让刷新完成再点，笔记可以打开。由此将点击问题与事务丢失分开。

[证据笔记 dev2](../../docs/public/labs/114-evidence/llm-evidence-assistant-0.1.0.dev2-local.zip)在忙碌期间禁用回执查询、打开和编辑入口，已有按钮样式同时表示不可操作。未修改持久层。重新投影源码、构建源码包并从中构建 wheel，核对 45 个包内清单成员。排除版本入口、应用清单和前端构建文件后，39 个包内文件与旧版摘要相同。Lab96 底层轮子沿用原字节。源码包保留 Vue 源码、锁文件、来源和许可。[发行脚本](part16-lab114-release.py) · [发行记录](part16-lab114-release.json) · [归档清单](part16-lab114-source/archives.json) · [原包](../../labs/114-multimodal-evidence/results/llm-evidence-assistant-0.1.0.dev1-local.zip)

[安装程序](part16-lab114-install.py)在外部新目录建立独立 venv，清除 PYTHONPATH、PYTHONHOME，按包内约束安装，检查两个包实际位于该环境，确认基础环境没有 torch、transformers 或 whisper。dev1 使用之前构建的站点文件，dev2 先用待构建的下载文件，待生产构建后再逐件核对。两次都经 doctor 和 pip check，并重做换版练习的 26 条命令、九项判定。第 15 条命令故意使用过期材料保存，退出码 2，返回 source_stale 与未提交状态。原来的工作库和连接文件不进入 Git。[dev1 安装](part16-lab114-install-dev1.json) · [dev2 安装](part16-lab114-install.json)

[浏览器复跑](part16-lab114-installed.py)从站点讲义上传原图，选框 [64,560,968,1080]。先让应用实际提交第一版，再在浏览器拦截已经返回的响应，使界面只看到连接失败。查询原操作拿回同一结果。随后审核并保存第二版，暂缓刷新时两个按钮均已禁用，刷新结束可以重新打开。停止进程、更换令牌重开，在窄屏选择两版，审核和注释各自保持，回看第一版能找回相同选框，原 PNG 摘要和浏览器解码的 RGB 都与原始记录一致。新进程重放原始保存请求拿回第一版回执，最新修订仍为二。[dev2 回执](part16-lab114-installed.json) · [引用框](../../output/playwright/part16-evidence/citation-1280.png) · [第一版](../../output/playwright/part16-evidence/note-1-360.png) · [第二版](../../output/playwright/part16-evidence/note-2-360.png)

制作检查程序的初稿把模块名误读为动作，修订后核对完整命令前缀。下拉框改按审核区域定位。读取回看原件时，初试在页面另取 blob URL 失败，自动化响应对象还曾返回空体。最终复核直接取回应用原请求的响应并原样交给页面，再由浏览器解码页面实际装载的图片，未改应用的内容安全策略。旧版按钮问题单独用延迟列表请求稳定复现。

## 追一条真实转写

[素材记录](part16-lab114-material.json)核对整段脚本与两份原件，未将人工听核延伸到任意短窗。原讲解 B5 是 302,640 个采样帧，更正 B6 是 219,840 个采样帧。均为 16 kHz 单声道 PCM16。首秒切片来自 B5，不能替代 B6。

[语音进程环境](part16-lab114-speech-env.json)另建 venv，显式继承已有 CPU torch 及 NumPy，核对原生 Whisper tiny 的 18 份源码与资源、权重身份和两个课程包。仅使用本地已有模型。安装版用两个新操作在同库执行转写，默认中文、FP32、单线程、温度 0、无预置讲稿、无词时间。每个原操作再提交一次，返回既有操作，未再次转写。两份完整模型返回按原字节存放。报告中的 segment 起止值只保留作输出观察。例如第一段返回 18.91 秒，原始窗口终点按采样点算是 18.915 秒。没有拿模型时间替换原件边界。[运行关联](part16-lab114-speech/asr.json) · [B5 原答](part16-lab114-speech/B5-response.json) · [B6 原答](part16-lab114-speech/B6-response.json)

[引用测试](part16-lab114-citations.py)复制已经停写的实验库。两条原转写分别含有“6除以90億”“6改為期”，完整逐字摘录范围为 [23,29) 和 [3,7)。每段都用同一摘录支持两条不同主张。机械检查通过。作者明确写入的判读区分“转写有这些字”和“能否据此确认原讲解的数量”，前者支持、后者不支持。修订一保存时未审核，修订二整体为不支持。两个错引都被拒绝保存。擅改转写、父窗口或响应摘要，六次准备均被拒绝。隐藏 B5 后只返回受限状态，更正段仍可读。恢复后原有派生和判读不变。[保存与访问结果](part16-lab114-speech/citations.json)

真实模型运行只指两次语音识别，主张和判读是作者控制。没有重新作用户听核，没有测通用准确率、逐词时间、Qwen 生成、训练或 GPU。读者[文字包](part16-lab114-bundle.json)含原答、文字参考与脚本，未附 WAV、语音引擎、模型源码、权重、用户回复或凭据。原仓库中的系统语音和历史包仍须在公开发布前完成再分发审计。

## 复做顺序

从项目根目录执行。使用已构建的站点和已备好的本地模型。语音复做依赖原有的本机模型快照、PyTorch 环境与安装时使用的依赖摘要。复跑会建立新工作库，重新生成同名维护报告，操作 ID、进程时间和不同平台的模型输出可能变化。先在独立副本中复做。普通读者从[实验页](../../docs/zh-cn/labs/multimodal-evidence-assistant.md)直接使用下载包即可。

~~~powershell
$prefix = 'research/first-edition-review/part16-lab114'
foreach ($stage in 'material','install','installed','speech-env','asr','citations','bundle') {
  python -B -X utf8 "$prefix-$stage.py"
  if ($LASTEXITCODE -ne 0) { throw '保留失败现场，检查本步的输入和环境' }
}
~~~

本轮制作在 build 之前运行安装程序时用过 `--staged`，默认命令读取生产目录。开发者重新构建发行包时，在 Lab114 的 ui 目录用固定依赖执行 npm run build，再从仓库根目录运行发行脚本。发行脚本保留原始 dev1 依赖并核对完整目录，生成 dev2 源码归档和下载文件。不同构建时间的归档字节可能不同，需重新核对身份。
