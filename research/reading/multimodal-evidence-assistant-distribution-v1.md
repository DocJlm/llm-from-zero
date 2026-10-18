# 独立发行：脱离源码的安装与真实使用

2026-10-19，父067e5da185ca5155b3ec81f38df3df4f9d3db007。上轮与本轮均progress，Goal active。合同先行：DISTRIBUTION_CONTRACT_V1。此批验收基础独立安装，不代表整章或全书完成。

## 包边界和真实复用

96905f用AST递归确认六个入口共有18个本地模块。distribution-v1/src/llm_evidence_assistant包含17个仅改相对导入的模块，反向恢复ImportFrom.level后AST与原源码相等；新legacy_bridge检查实际已安装llm-study-assistant0.1.0.dev1路径、Store/jsonio摘要和旧发行清单。新__init__/release_identity/cli提供发行身份校验及七命令，未改旧Lab96源码或轮子。

新包固定Pillow12.3.0、jsonschema4.26.0，携带两个模型锁与四件既有Vue静态文件；45个包内成员启动核对。模型依赖另选环境，该环境也须安装新旧轮子。基础环境没有torch/transformers/openai-whisper/numpy，没有用源码sys.path补洞。哈希是本地完整性记录，不是签名或对有磁盘写权者的隔离。

sdist含Vue源与原依赖锁，两处输出位置调整到包内；改前端后要显式刷新package-manifest再构建。Vue静态成品沿用已验证字节，不重复跑浏览器旧矩阵。12件原许可文件摘要由b65067核对保持；新NOTICE另说明Lab114，旧NOTICE按原字节另存Lab96-NOTICE。包中不放上游源/模型权重/TTS音频/字体/私人库。

## 构建证据与原问题

6bbfda→efdd3b首构建退出0，归档成员检查通过，stdout读取线程却因Windows本地编码出现UnicodeDecodeError，记录中stdout=null。v1原脚本/结果保留，不能拿它称完整日志。

v2按字节捕获并显式UTF-8，7e3a7d→44b2e0退出0；e4ad8c实际stdout32344字符，保存原字节。stderr中setuptools清理临时展开目录出现WinError32/145；a0df3d核绝对路径后移动少量残留到v2/cleanup-residue保留，不删除证据。归档逐项成员/SHA校验与后续安装通过，清理问题不影响已验证的分发字节，也不改写成无告警。

v2 wheel142592B，SHA9e0369915da4e2874378c676d195736876bf7259b7d8e0b1a2b3fee5dbd4ad41；sdist135309B，SHA060ace53d2850956d768bfea3702dfda71222502b16514df8be7e70e47839cfc。包内清单SHA712b1cd702b62df406d0e6070ffe8af492e77ac271994f2fdbf6c19b6f7df755。旧轮子SHA0d82e3cc827d95a06899b5409d361751c01f4fefdc0e1a649611a934bffb4a06保持。

## 仓库外实际验收

28aa84启动70342，f9d5aa终止exit0，f7cd74完整读检查清单。Temp/lab114-installed-0nymncrf是新隔离环境，清除PYTHONPATH/PYTHONHOME，pip安装实际两轮子，非editable；实际Python3.13.7/Windows、Pillow12.3.0/jsonschema4.26.0，其余版本与下载SHA见pip-install-report.json。pip check通过。

25检查、18命令、42HTTP请求：doctor资源与依赖身份、console/module入口、工作目录放置同名裸模块仍使用相对包导入、真实CLI导入和原图坐标、受权HTTP图声原字节/新视图、操作者候选、未审核r1、独立审核后r2、原回执/重试、撤权、两次安装版服务重开、缺模型元数据/Whisper源的真实后台子进程失败、资源破坏时启动拒绝、恢复后doctor通过。所有模拟观察明确operator_supplied，不是模型输出。

为覆盖“资源核对后才遇可选依赖缺失”，995bbf另做3项/5命令限定补验。复制现有11件Qwen元数据和18件Whisper采用源到仓库外、逐件先核旧锁，没有权重；真实已安装model/asr入口分别归档ModuleNotFoundError: No module named 'torch'，阶段processor_load/source_load，无转写派生。81d668读回2/4.stdout实际错误，误尝试不存在的5.stdout没有阅读信用，后续按报告实际5命令记录，不额外重跑。上游文件只复制/核摘要，不计正文通读。

安装版浏览器由外部venv的llm-evidence.exe启动，cwd也是仓库外。5f7bb6实际服务65537；6ed46a七项无mock检查通过，原图Blob/引用框[70,580,1050,500]、保存r3并重开、r1仍待审、手机390px无溢出、断开清理。两截图实际查看，f09835控制台0/0。670cbd关闭浏览器，06494d停服exit0，7b7cb0监听已关且冻结库integrity ok，3笔记/15操作。之后缺依赖补验有独立终态库，不覆盖先前副本。

## 可交付文件与界限

results/llm-evidence-assistant-0.1.0.dev1-local.zip含新旧两轮子、INSTALL.md、constraints.txt和SHA256SUMS.json，23b3b6逐成员解包比较原字节。不是离线依赖合集，首次联网安装小型依赖；未公开上传GitHub Release/PyPI，继续私有Git备份。

B原有用户听核问题仍pending，不重复问；此次没有试听、没有ASR/VLM完整推理、权重/GPU/云费用或新代理。基础包只声明本次Windows/Python3.13.7验证；其他平台完整运行未验证。旧SOURCE_ENVIRONMENT_V1继续作为当时源码环境历史，不能拿它否定新安装环境或改写旧结果。

b65067候选仅制作状态改动，67166B/SHAee52a700a3672476a714cbc0fea55042c1d4551624c6739ff3048696a84e7111；七节74小节81公式30显示10来源4图保持，不重渲染。正式站仍244+7，无主站build或正式1618。

## 本轮阅读范围与下一步

只采用setuptools pyproject配置中的metadata/entry_points/discovery、datafiles的package-data和PyPA build默认sdist→wheel说明（turn899view0/1/2、Context7定位），不是全文或整库阅读。e77099完整读本项目1618设计/发行合同/新identity与cli。cbdf2e大输出有截断，不称旧build/resources全文通读。

下一步按既定第8节完成新素材导入→提问→引用回看→逐句审核→保存→重开→变更/撤权的读者带做，六道完整推导与失败排查、机制交互、全章审校和正式1618/网站。不能把C安装完成改回待首次制作；D完整模型/资源设计已完成，不重写为默认GPU运行。后续第17编、家族、原文、Datawhale、整书验收与完整首版公开全范围保持。
