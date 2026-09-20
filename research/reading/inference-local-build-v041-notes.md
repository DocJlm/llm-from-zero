# 1309本地部署：llama.cpp固定构建来源

2026-09-21，root。承接inference-deployment-intake的A项，仅核本章采用的CPU、Metal、CUDA构建与产物路径。没有编译、安装、下载模型、运行推理或回跑旧Lab。本记录是实际阅读，版本/API清单不是整库通读。

## 1．先解析tag，不能拿release页面字段充当源码版本

官方v0.4.1 release发布于2026-09-14T18:27:29Z。其`target_commitish`为391fac16460f15233a7740550d858ac96df3419d，但annotated tag的引用对象是29aaf1c27faa48292357cea2120d94114a545006，解引用后实际源码是**b29c606e28a01b1bc8c1351026a0fa6e616bf6c4**。后者提交说明是版本升至0.4.1。正文及所有源码链接采用后者。

release此时仅有7字节nightly-tag.txt资产，内容`b10964\n`。不能给新手一条“去v0.4.1下载Windows压缩包”的不存在路径。此次不调查夜版二进制等价关系；教材主线使用固定源码构建。源码取得可用`git clone --branch v0.4.1 --depth 1 ...`，之后检查`git rev-parse HEAD`是否等于固定commit，异常时停止，不让tag未来变化悄悄换掉课程条件。

已完整读取README.md、LICENSE、docs/install.md、docs/release.md及根CMakeLists.txt。README已使用`llama cli`和`llama serve`，示例模型也已改变；它们不直接替代本书采用的Qwen3-0.6B实例。release.md仍说不创建GitHub Release，与当前API可见release对象不一致；其固定版本编译选项仍由CMake印证。阅读资料时要分别核对叙述与实际入口。

## 2．构建什么，以及文件会放在哪里

根CMake设置运行时输出到`${CMAKE_BINARY_DIR}/bin`。单配置生成器使用`CMAKE_BUILD_TYPE=Release`，Visual Studio等多配置使用`--config Release`，文件通常进一步置于bin/Release。两者不应给同一个未经说明的执行路径。

根文件声明LLAMA_VERSION=0.4.1，但默认LLAMA_BUILD_IS_DEV=ON使它显示0.4.1-dev。教材从固定tag构建时显式`-DLLAMA_BUILD_IS_DEV=OFF`，同时记录实际commit；版本字符串不能代替源码身份。

完整读了tools/CMakeLists、app/CMakeLists和tools/server/CMakeLists。`llama-app`目标输出名为`llama`，链接多个工具impl；独立工具可以单独构建。tools中的cli与server都在LLAMA_BUILD_SERVER条件内，关闭它会使本章要用的CLI目标消失。CLI复用server实现，因此“只要命令行就关闭所有server编译”的老直觉在此版本不成立。CLI自身参数与请求流程由独立A-CLI阅读负责，不从这几个构建文件推出运行行为。

教学构建取独立`llama-cli`目标；转换延伸取`llama-quantize`。可以关闭LLAMA_BUILD_APP、LLAMA_BUILD_EXAMPLES、LLAMA_BUILD_TESTS来缩小目标；保留LLAMA_BUILD_TOOLS、LLAMA_BUILD_COMMON和LLAMA_BUILD_SERVER。此处“缩小”指构建目标，不声称依赖全部离线、二进制最小或编译耗时已测。

## 3．新CLI的UI构建依赖

完整读tools/ui/CMakeLists，另读scripts/ui-assets.cmake的1–27、145–274完整emit_files函数、519–592主控制流；其余辅助函数没有全文阅读。前者将LLAMA_USE_PREBUILT_UI映射到HF_ENABLED，LLAMA_BUILD_UI映射到BUILD_UI，构建时调用脚本。即使LLAMA_BUILD_UI默认OFF，预构建UI开关默认ON仍可从HF下载资产。

本章只用CLI，在干净构建目录显式设置`-DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF`。主流程因此既不npm构建也不走HF下载分支，缺少UI时发warning，再生成无嵌入资产的源文件。不能把这条warning写成“模型加载失败”。如果已有tools/ui/dist或构建目录旧dist，脚本可能嵌入已有资产；所以教程每种后端另开干净目录。

根CMake最低区间起点3.14，但该UI脚本最低3.18。课程不根据根第一行断言3.14能完整构建CLI。课程建议使用现代CMake并记录版本；最低范围仍由各依赖确定。没有读完整UI资产校验/下载实现，也没有执行源文件中的删除/网络操作。

## 4．CPU、Metal、CUDA各自改变什么

docs/build.md本轮有编号的连续阅读是1–247及830–845。前一次一次性输出被截断，不能作为全文读完凭证。247之后未纳入上述区间的其他后端/旧CUDA修补流程不用于正文。相关完整定义另在ggml/CMakeLists的85–150、185–214、238–249行读取。

- **CPU**：CPU后端默认ON。Windows指引要求VS2022的C++桌面开发工具及Developer PowerShell/Command Prompt。Linux需要本地C/C++编译工具、CMake、Git。root文件设定C++标准的各工具仍需其各目标支持，不能拿“无依赖”的README文案当系统无需编译工具。
- **Apple Silicon**：APPLE条件下GGML_METAL_DEFAULT=ON、BLAS默认Apple，GGML_ACCELERATE选项ON；Metal与CPU可在同一程序存在。纯CPU构建可显式GGML_METAL=OFF，Metal构建显式ON以便实验记录。统一内存不意味着操作系统、模型、缓存各自拥有整机标称容量。
- **CUDA**：GGML_CUDA默认OFF，构建显式ON，需CUDA Toolkit。build.md给出检测失败时指定CMAKE_CUDA_ARCHITECTURES的办法，不能把源码示例86/89当所有显卡值。旧11.7路径和手工改CUDA头文件是有历史背景的说明，不作为本章通用排错步骤。`GGML_NATIVE=OFF`也不能据一句文档推广成任何年代CUDA卡/驱动都兼容。

build.md的Metal段称`-ngl 0`禁用GPU推理，但末尾明确说该选项下仍可能有GPU计算，**`--device none`才完全禁用GPU加速**。CPU对照采用后者，且检查日志实际设备。`--list-devices`用于查看已注册设备，不能把编译开关ON或nvidia-smi可见当成推理已上GPU。具体flags解析再由A-CLI核查。

本章不产生tokens/s、峰值显存或跨设备质量一致性的实测结论。架构、量化格式、后端支持、编译成功、实际加载与任务效果分层检查，任何上层成功都不能由更早一步替代。

## 5．正文采用与不采用

正文会解释源码/编译程序/模型文件的区别，给三类平台有条件的构建步骤，说明相对路径的工作目录；用一份固定GGUF先完成单轮学习助手，再换设备并记录条件。已训练的教学小模型仍保留自己的字符词表、checkpoint和加载代码，不能改扩展名就成为GGUF。

官方模型身份及模板差异由B项负责；GGUF规范、转换类和Q4_K_M两步流程由A-GGUF负责。未取模型文件字节，不把HF元数据中的hash声称为本机实读hash。前述CUDA/Metal操作都是读者实验设计，构建和端到端推理的实际验证范围留在维护记录。

来源都来自ggml-org/llama.cpp固定commit。源码版权为2023–2026 The ggml authors，MIT；本书给原始链接与自写解释，不复制其网页品牌或把第三方作者当背书。每个缓存文件的原始字节校验值、URL和阅读范围见`research/manifests/inference-local-build-v041.json`与同名前缀reading.jsonl。
