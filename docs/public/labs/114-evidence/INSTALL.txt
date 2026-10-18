# 安装证据笔记

这个目录含两个课程程序轮子：证据笔记，以及它复用的本地学习助手底层包。无需保留整本书的源码目录。首次安装还需要联网取得Pillow、jsonschema等小型Python依赖；这不是离线全依赖安装包。不会安装模型框架或下载权重。

先安装Python3.12或更新版本，在这个目录打开PowerShell。检查Python命令能显示版本：

~~~powershell
python --version
python -m venv .venv-evidence
.\.venv-evidence\Scripts\python.exe -m pip install --index-url https://pypi.org/simple -c .\constraints.txt .\llm_study_assistant-0.1.0.dev1-py3-none-any.whl .\llm_evidence_assistant-0.1.0.dev1-py3-none-any.whl
.\.venv-evidence\Scripts\python.exe -m pip check
.\.venv-evidence\Scripts\llm-evidence.exe doctor
~~~

最后一条会核对安装文件、基础依赖及四件界面资源。若报版本或文件身份错误，先处理安装问题；不要修改清单来掩盖未知来源的文件变化。没有安装模型不影响创建任务和记录你自己的观察。

第一次创建工作库：

~~~powershell
.\.venv-evidence\Scripts\llm-evidence.exe serve --workspace .\my-study --initialize --connection-file .\session-001.json
~~~

终端输出origin。在浏览器打开这个地址，从session-001.json取capability填进“连接令牌”。连接文件只属于本次本地启动，别把它发给别人。创建任务后导入自己的RGB PNG或PCM16单声道WAV，勾选本次材料、写问题、准备材料。可以框选图上的依据，或记录声音对应的操作者文字；你写的内容会明确标成操作者观察。引用检查通过后仍要逐句判断内容是否受支持，再决定保存。

未审核的笔记会保留“语义待审”，以后补审核不会改写旧修订。从笔记册打开历史版本可回到当时的注释和审核。要继续修改，从最新修订打开编辑入口，保存为下一版。终端按Ctrl+C停止服务，工作库仍保留。

以后重开同一工作库，去掉--initialize，并使用新的连接文件名：

~~~powershell
.\.venv-evidence\Scripts\llm-evidence.exe serve --workspace .\my-study --connection-file .\session-002.json
~~~

图页/声音、模型运行记录、笔记和回执都在my-study内。要备份工作库，先停止服务，再复制整个目录。不要把连接文件、私人录音或学习资料提交到公开仓库。

已有指定版本模型环境时，serve可配置--qwen-python/--qwen-model-dir，或--asr-python/--whisper-source-dir/--whisper-weights。目标Python也须安装这两个同版本轮子。模型额外依赖、固定源/元数据与权重身份见课程Lab114两个锁文件和实验说明；基础安装检查不意味着已运行模型或听核音频。应用不会代替你获取模型。

本次已验证Windows/Python3.13.7的独立虚拟环境，依赖实际版本记录在constraints.txt；跨平台完整运行尚未验收。Python运行层与界面素材按CC BY-NC-SA4.0及各自第三方许可；两轮子内保留来源和许可。这是课程制作中的开发版，整书尚未公开。
