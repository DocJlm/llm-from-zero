---
id: course-inference-local-deployment
title: 把学习助手放到自己的电脑上
description: 从核对一份模型文件开始，构建固定版本的推理程序，完成单轮请求，再比较CPU、Metal、CUDA和自行转换的条件。
kind: course
part: 第十三编 · 推理与端侧部署
order: 1309
prerequisites:
  - id: course-inference-request-lifecycle
    title: 发出一个问题以后，模型程序依次做什么
    link: /zh-cn/course/13-inference-deployment/request-lifecycle
  - id: course-inference-kv-cache
    title: 留下K/V以后，哪些计算可以省下来
    link: /zh-cn/course/13-inference-deployment/kv-cache
  - id: course-inference-affine-quantization
    title: 把一个数存成4位，究竟怎样还原
    link: /zh-cn/course/13-inference-deployment/affine-quantization
related:
  - course-inference-model-service
  - model-qwen3
  - paper-qwen3
  - lab-qwen3
  - course-inference-quantization-methods
  - course-inference-prefill-decode
  - course-inference-serving-schedule
goals:
  - 区分模型文件、推理程序、聊天模板和运行配置
  - 核对固定模型文件的字节数与校验值
  - 按操作系统构建并选择CPU、Metal或CUDA后端
  - 用明确的模板、采样和停止条件完成单轮问答
  - 估算权重与KV的基础占用，设计设备和精度对照
code: labs/79-local-deployment/verify_artifact.py
sources:
  - title: llama.cpp固定构建与CLI源码
    url: https://github.com/ggml-org/llama.cpp/tree/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4
    version: v0.4.1；2026-09-21核查
  - title: Qwen3-0.6B官方GGUF模型卡
    url: https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/blob/23749fefcc72300e3a2ad315e1317431b06b590a/README.md
    version: 固定Q8_0产物与公开参数说明
  - title: Qwen3-0.6B原模型
    url: https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca
    version: 固定原始配置、tokenizer与权重身份
---

<script setup>
import DeploymentBudget from '../../../.vitepress/theme/components/DeploymentBudget.vue'
</script>

# 把学习助手放到自己的电脑上

现在，我们希望学习助手回答这样一个问题：

> 梯度是不是每次都指向最低点？请用一元函数的例子解释，最多写三句话。

前面我们分别学过分词、模型计算、采样和缓存。这次把它们接起来：问题从终端进入，模型文件从磁盘读入，程序调用CPU或GPU计算，最后把回答显示出来。

先把目标定得具体一些：一份确定的模型文件，一条确定的问题，一轮有长度上限的回答。等这条流程跑通，再换设备、加长上下文、比较量化格式。否则，文件换了、模板换了、设备也换了，最后答得不对，很难知道是哪一步变了。

下载[第十三编推理实验包](/labs/inference-experiments/inference-experiments.zip)，从解压后包含 `labs` 的目录运行。Lab79 的清单和校验脚本都在包中。模型文件按下文的固定版本另取。

## 1．电脑上到底要放哪几样东西

下载一个几百MB的文件之后，双击它通常不会出现聊天窗口。模型文件主要存数字和解释这些数字所需的信息；负责计算和交互的是另一个程序。

| 对象 | 在这次练习中做什么 | 容易混淆的地方 |
|---|---|---|
| 模型权重 | 保存训练得到的参数 | 下载下来不等于已经启动模型 |
| 模型配置与词表 | 告诉程序层数、张量结构、token怎样对应文字 | 参数量相同的模型也可能不兼容 |
| 聊天模板 | 将system、user、assistant消息拼成模型认识的序列 | 一段中文提示词不能替代模板 |
| 推理程序 | 加载权重，执行算子，维护缓存并选择下一个token | 文件扩展名相同也不保证所有程序都支持 |
| 运行配置 | 指定设备、上下文、输出预算、采样等 | 改配置可能同时改变占用、速度和输出分布 |

本章用llama.cpp作为推理程序，沿用课程已经研究过的Qwen3-0.6B作为模型。这里选它，是为了把前面读过的配置、模板和小模型问题接起来。它在家族中的位置见[Qwen3专题](/zh-cn/models/qwen3)，配置核算见[对应实验](/zh-cn/labs/qwen3)。不同模型的能力与规模取舍，仍要回到任务评测中判断。

llama.cpp这个名字不表示它只能运行Llama。它支持哪些模型，要看具体版本的实现。反过来，电脑能安装这个程序，也不表示某个刚发布的新架构已经能被它正确加载。

本章固定源码版本为v0.4.1，对应提交：

```text
b29c606e28a01b1bc8c1351026a0fa6e616bf6c4
```

固定版本的意义，是让本章每条命令都能对应到同一份代码。此时官方README已经使用`llama cli`；源码还提供单独的`llama-cli`目标。本章构建后者，因此下面执行的是`llama-cli`，不是假设电脑全局已经装好了另一个叫`llama`的程序。[固定README与构建入口](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/README.md)

## 2．GGUF把什么装进一个文件

我们以前接触过PyTorch检查点、Hugging Face模型目录和`safetensors`文件。这些东西解决的存储问题并不完全相同。

一个常见的Hugging Face模型目录把权重、`config.json`、tokenizer文件、生成配置分别保存。GGUF则是另一种文件格式：头部说明格式版本和条目数；元数据保存架构名称、词表、特殊token等信息；张量目录描述每个张量的名称、形状、存储类型和位置；后面存实际张量数据。聊天模板也可以作为元数据写进去。

可以把它想成“数字和读取说明放在同一个包里”。但包的内容能否被理解，仍取决于程序：它要认识架构，知道怎样解释这些张量，还要有对应类型的计算实现。GGUF不自动携带任意PyTorch程序的完整计算图，运行时仍要实现对应架构。[GGUF固定规范](https://github.com/ggml-org/ggml/blob/456172ec733a135778adcd32d00e576a58232e45/docs/gguf.md)

**GGUF是容器格式，Q8_0、Q4_K_M是文件内张量采用的量化方案相关名称。** 看到`.gguf`不能推出它一定是4位，更不能推出所有张量都是4位。一个模型文件可以混合保存不同类型的张量。把BF16权重改名为`.gguf`，没有改变内容，也没有完成转换。

这次使用官方发布的一个现成文件：

| 项目 | 本章固定值 |
|---|---|
| 发布仓库 | `Qwen/Qwen3-0.6B-GGUF` |
| 仓库版本 | `23749fefcc72300e3a2ad315e1317431b06b590a` |
| 文件名 | `Qwen3-0.6B-Q8_0.gguf` |
| 文件字节数 | 639,446,688 |
| 校验算法 | SHA-256 |

校验值是：

```text
9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031
```

字节数和校验值来自[固定版本的官方文件元数据](https://huggingface.co/api/models/Qwen/Qwen3-0.6B-GGUF/revision/23749fefcc72300e3a2ad315e1317431b06b590a?blobs=true)。下载以后，要对你实际得到的文件再计算一次。网页写的校验值和本地算出的校验值，是两次不同的检查。

SHA-256把整个文件的字节映射为一串固定长度的结果。它适合发现文件截断、下载到错误内容、版本不同等问题；它不会判断模型是否聪明、是否有用。大小一样也不够：两个文件可以有相同长度，内容却不同。

模型卡标明这份GGUF的基座是Qwen3-0.6B，但没有给出确切的原始权重提交和转换工具版本。因此，本章可以固定并复用这份产物；若要研究“某个原始权重经过某次转换发生了什么”，还需自己记录那条转换过程。

## 3．先准备目录，再核对下载

下面从**推理实验包解压后含有 `labs` 的目录**开始。使用完整仓库时，也可以从仓库根目录开始。先确认能找到 `labs/79-local-deployment/artifact.json` 和同目录下的 `verify_artifact.py`。只想先核对一次运行的同学，可以直接跳到[读日志](#read-cli)，不用下载权重。

Python 3.10或更新版本用于校验文件；Git取得源码；CMake和C++编译器用于生成推理程序。建议使用CMake 3.28或更新版本，避免仅满足根目录最低声明却不满足CLI的构建依赖。模型推理本身不要求先安装PyTorch。

确认 `labs/runs/local-deployment` 是本次练习的新目录。下面的命令会在这里建立源码目录。每条命令成功后再执行下一条。

```bash
git clone --branch v0.4.1 --depth 1 https://github.com/ggml-org/llama.cpp.git labs/runs/local-deployment/llama.cpp
cd labs/runs/local-deployment
git -C llama.cpp rev-parse HEAD
```

Windows PowerShell也可以逐行执行这三条。第三条应显示前面的完整提交号；若不一致，先停下来核对版本。本节开始后，后面的命令都在`labs/runs/local-deployment`执行，除非另有说明。

建立`models`和`records`两个目录。Windows用：

```powershell
New-Item -ItemType Directory -Force models, records
```

Linux或macOS用：

```bash
mkdir -p models records
```

目录最后会类似这样：

```text
local-deployment/
  llama.cpp/       固定源码
  models/          下载并核对过的模型文件
  build-cpu/       CPU构建输出
  build-metal/     选择Metal路线时才创建
  build-cuda/      选择CUDA路线时才创建
  records/         版本、运行配置、回答和观察
```

下载文件先使用`.part`后缀，表示“尚未校验完成”。确保该名字不是你想保留的已有文件，下载失败后也不要把残留文件当模型加载。Linux/macOS命令如下；Windows把`curl`写成`curl.exe`，以免旧PowerShell把它解释为另一个命令。

```bash
curl --fail --location --output models/Qwen3-0.6B-Q8_0.gguf.part "https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf"
python ../../79-local-deployment/verify_artifact.py models/Qwen3-0.6B-Q8_0.gguf.part
```

`--location`允许跟随文件服务的跳转，`--fail`让HTTP错误返回失败。网络中断时，不要继续下一步；换网络或重新下载时，另选文件名或先确认旧`.part`已经没有保留价值。

校验脚本只读取文件，用小块逐步计算SHA-256，不会把整个模型一次装进Python内存，也不会加载模型。它会核对实际大小和实际校验值；任一项不符就返回失败。比如下载到了一个百余字节的Git LFS指针，或保存了一页错误HTML，即使名字以`.gguf`结尾，也不会通过检查。

可以打开[校验脚本](https://github.com/DocJlm/llm-from-zero/blob/main/labs/79-local-deployment/verify_artifact.py)、[固定文件清单](https://github.com/DocJlm/llm-from-zero/blob/main/labs/79-local-deployment/artifact.json)和[实验说明](https://github.com/DocJlm/llm-from-zero/blob/main/labs/79-local-deployment/README.md)，对照输入、逐块读取和失败返回的代码。

确认校验成功、且正式文件名尚不存在后，再去掉`.part`。Windows用：

```powershell
Move-Item -LiteralPath models/Qwen3-0.6B-Q8_0.gguf.part -Destination models/Qwen3-0.6B-Q8_0.gguf
```

Linux/macOS用：

```bash
mv -n models/Qwen3-0.6B-Q8_0.gguf.part models/Qwen3-0.6B-Q8_0.gguf
```

这里没有把模型文件加入Git仓库。完整仓库的 Git 规则默认忽略整个 `labs/runs/`，因此本次`records/`也不会自动随本书提交。需要备份时，把不含大权重的配置、来源清单和实验记录另存到你自己的受版本管理目录，再检查Git确实跟踪了它们；大权重另存。只解压实验包不会自动继承作者仓库的忽略规则，请勿把整个练习目录直接加入版本管理。模型本身采用Apache-2.0许可；若再分发模型或转换产物，应同时保留适用的许可、来源和修改说明。[固定模型许可](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/blob/23749fefcc72300e3a2ad315e1317431b06b590a/LICENSE)

## 4．把源码变成CPU能执行的程序

“编译”就是用编译器把C/C++源码变成当前系统可以运行的程序。CMake主要组织这件事：检测工具，选择功能，生成构建规则。它不是模型训练器，也不负责下载本章模型。

### Windows

安装Visual Studio 2022的“使用C++的桌面开发”工作负载及CMake工具；使用它提供的**Developer PowerShell for VS 2022**。下面这组配置针对Windows x64。ARM设备不能照搬`-A x64`；需要按[固定构建说明的ARM路线](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/docs/build.md#cpu-build)选择对应编译工具。

```powershell
cmake -S llama.cpp -B build-cpu -G "Visual Studio 17 2022" -A x64 -DLLAMA_BUILD_IS_DEV=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DGGML_CUDA=OFF -DGGML_METAL=OFF
cmake --build build-cpu --config Release --target llama-cli --parallel 4
.\build-cpu\bin\Release\llama-cli.exe --version
```

不要复制出一个`.exe`就把其余构建目录删掉。动态库也可能放在同一输出目录，程序启动时还需要它们。

### Linux与macOS的CPU路线

Linux需要本地C/C++编译工具、Git和CMake；Debian/Ubuntu可用系统包管理器安装`build-essential`、`git`、`cmake`。macOS先安装Xcode命令行工具，并安装CMake。先分别执行`git --version`、`cmake --version`和编译器的版本命令，确认终端能找到它们。

```bash
cmake -S llama.cpp -B build-cpu -DCMAKE_BUILD_TYPE=Release -DLLAMA_BUILD_IS_DEV=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DGGML_CUDA=OFF -DGGML_METAL=OFF
cmake --build build-cpu --config Release --target llama-cli --parallel 4
./build-cpu/bin/llama-cli --version
```

这些选项看起来多，可以按作用读：

- `-S`是源码目录，`-B`是本次构建输出目录；两者分开，便于后面比较不同后端。
- `Release`选择面向正常使用的优化构建；单配置生成器通过`CMAKE_BUILD_TYPE`设置，Visual Studio通过`--config`选择。
- `LLAMA_BUILD_IS_DEV=OFF`让这个发布版本显示正常版本号。判断版本时仍保留Git提交，不能只看短版本字符串。
- 关闭APP、示例和测试，是为了这次只构建需要的工具。**不要关闭`LLAMA_BUILD_SERVER`**：此版本的CLI依赖其中的实现。
- 两个UI开关分别控制构建网页前端、获取预制网页资源；命令行练习不需要嵌入网页。出现“没有嵌入UI资产”的提示，要与编译错误区分。
- `--parallel 4`允许最多四个构建任务并行。编译时内存不足可以降低它；这不是模型推理的线程数。

CMake太旧、生成器不匹配或编译器找不到，发生在模型读取之前。此时换模型文件不会解决问题。也不要把同一个`build-cpu`目录先用于Visual Studio，随后又换成Ninja；换生成器时另建目录。[固定构建说明与CMake源码](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/CMakeLists.txt)

## 5．先让它只回答一次

本次运行会在本机临时启动监听。先关闭不可信网页，在自己控制的环境中只用公开的练习问题。不要在提示、日志和截图里放密钥或私人资料。记录中的回环地址只说明监听位置，不能当成访问认证。这个固定版本的样例日志还提示允许所有跨源来源且未设置 API 密钥。这里不开远程入口，不接工具，单轮完成后确认程序已退出。[引擎的跨源设置说明](https://github.com/ggml-org/llama.cpp/pull/25655)

在 Linux 或 macOS 中运行：

```bash
./build-cpu/bin/llama-cli --verbosity 3 --log-file records/cpu-info.log -o records/cpu-answer.txt -m models/Qwen3-0.6B-Q8_0.gguf --device none -c 2048 -n 256 -t 4 -st --reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5 --repeat-penalty 1.0 -sys "你是一位中文学习助手。说明依据，不确定时直接说明。" -p "梯度是不是每次都指向最低点？请用一元函数的例子解释，最多写三句话。"
```

Windows PowerShell 用下面这一整条命令。两套命令只选与当前构建对应的一套。

```powershell
.\build-cpu\bin\Release\llama-cli.exe --verbosity 3 --log-file records/cpu-info.log -o records/cpu-answer.txt -m models/Qwen3-0.6B-Q8_0.gguf --device none -c 2048 -n 256 -t 4 -st --reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5 --repeat-penalty 1.0 -sys "你是一位中文学习助手。说明依据，不确定时直接说明。" -p "梯度是不是每次都指向最低点？请用一元函数的例子解释，最多写三句话。"
```

这次是功能检查，所以显式开启`--verbosity 3`并将程序日志写到`records/cpu-info.log`，将本轮对话另存为`records/cpu-answer.txt`。新版CLI默认只显示较高严重度的日志；不打开相应日志级别，就可能看不到需要核对的加载信息。日志文件不代替问题与参数记录，回答文件也不是完整对话档案。每次新实验使用新文件名，避免覆盖之前的回答。后续测时间时记录日志级别，不把大量日志输出的耗时混成纯模型计算。

先挑几个和请求直接相关的参数解释：

| 参数 | 本次含义 |
|---|---|
| `-m` | 读取已经核对过的本地文件，不再按模型名自动获取另一份文件 |
| `--device none` | 使用CPU；不让GPU后端参与加速 |
| `-c 2048` | 为这次短问答配置上下文容量，不是要求一定生成2048个token |
| `-n 256` | 为新生成内容设上限；模型遇到结束条件可以更早停止 |
| `-t 4` | 设置CPU生成计算的线程参数，与编译并行数是两回事 |
| `-st` | 单轮模式，处理这一轮后结束 |
| `-sys` | system消息 |
| `-p` | 这版CLI中的首条user消息 |
| `--reasoning off` | 设置推理内容控制，并向聊天模板传递关闭thinking的参数 |

最后两行尤其容易受旧教程影响。此版本的CLI是聊天流程，`-p`会成为用户消息，再经过模板处理。不要先手写一整段`<|im_start|>user...`，再把它作为`-p`传入，否则很可能把已经格式化的消息又包了一层。

`--reasoning off`也不等于把`/no_think`几个字塞进问题。源码会设置`enable_thinking=false`一类的模板控制；Qwen对应模板在生成前缀里补上空的thinking段。模型卡中的文字提示、模板参数和最终显示方式是不同层，不能互相替代。这里使用软件提供的明确开关，并检查实际运行信息。[固定CLI与参数源码](https://github.com/ggml-org/llama.cpp/tree/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/tools/cli)

采样采用固定GGUF模型卡的非思考建议：温度0.7、top-p 0.8、top-k 20、min-p 0、presence penalty 1.5；另外显式设置repeat penalty为1.0。这些参数规定“怎样选择下一个token”，不是判断回答真假的规则。`--reasoning off`负责另一个层面的控制。不要只调整温度，就以为已经关闭thinking。[固定模型卡的使用建议](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/blob/23749fefcc72300e3a2ad315e1317431b06b590a/README.md)

相同的参数名称在不同引擎里也需要看实现。此版本默认的重复历史窗口为64；repeat penalty设成1.0只关闭重复乘法惩罚，不会关闭presence penalty。未显式指定的设置还可能受模型元数据或环境配置影响。因此保留实际配置，不把这一组数字称为与所有API完全相同的采样过程。

温度设为0会进入贪心相关的选择路径，但不适合被包装成所有模型通用的“最稳配置”。做采样实验时回到[采样章节](/zh-cn/course/05-text-language/sampling)，说明到底保留了哪些过滤和惩罚；本章先不同时改变它们。

这版CLI会在同一进程内启动服务线程，经本机回环地址传递聊天请求；你不必再手工启动第二个服务。这说明终端聊天也可能使用网络套接字，不表示它把问题发送给远端模型。本章保持默认本地入口，不设置远程服务地址。

这条命令成功时，你要检查的不只是“屏幕出现了一段中文”。至少留下：程序版本、模型加载信息、实际后端、上下文配置、问题、回答，以及是否被输出预算截断。该版本CLI的部分生成失败路径不会仅靠退出码完整反映，因此即使退出码为0，也应看错误信息和实际回答。

对于开头的问题，合理解释应指出：梯度描述当前位置附近的局部变化，负梯度给出局部下降方向，不保证一步指到全局最低点。可以用 $f(x)=x^2$、$f'(x)=2x$ 说明，在 $x=2$ 处导数是4，选学习率0.1后到达1.6而不是直接到0。你检查的是模型是否把这些关系讲对，而不是要求它逐字输出某段标准答案。

一次真实的 CPU 运行里，`cpu-answer.txt` 同时写出了 `User:` 问题和 `Assistant:` 回答。助手正确求出了 $-x^2+3x+2$ 的导数，却据此说梯度始终指向最低点。这个二次函数开口向下，在实数域上甚至没有最低点。先核对原文件，再检查推理在哪一步出了错。[CPU 原始问答与服务记录](/labs/inference-cpu-record/inference-cpu-record.zip)


### 一份日志，为什么同时写着 238 和 237？ {#read-cli}

不用启动推理程序。打开上面的 CPU 记录包，从 `provenance.json` 的 `cli_command` 核对当时实际运行的命令，再读 `cli/version.txt`、`cli/cpu-info.log` 和 `cli/answer.txt`。命令中的 `records/cpu-answer.txt` 对应包中的 `cli/answer.txt`。

| 查找日志中的这几个字 | 这一轮读到什么 |
| --- | --- |
| `n_ctx_slot` | 容量 2048 |
| `prompt eval time` | 提示阶段计入 52 枚 |
| `eval time`（不带 prompt） | 生成计数为 186 枚 |
| `total time` | 两项共 238 枚 |
| `stop processing` | 释放时 `n_tokens = 237`，`truncated = 0` |

在这次普通单轮路径里，52 枚提示已经送入。生成 186 枚，要把前 185 枚陆续送回模型。最后一枚选出后请求就结束了。所以总计数是 $52+186=238$，而此时已经送入的有 $52+185=237$。这正是[首次前向与后续解码](./prefill-and-decode#two-forwards)里差一枚的情形。[计数与释放源码](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/tools/server/server-context.cpp#L536-L652)

这份日志里，186 小于新增上限 256。单看 `truncated = 0` 不能反推出一定遇到了哪一枚结束符，还得看停止条件和引擎能提供的记录。最后再数 `Assistant:` 后的句子。即使不检查数学，也能看到它没有遵守“最多三句话”。

## 6．换到GPU，先看哪些计算真的过去了

模型文件可以保持同一份。改变的是程序包含的计算后端和本次运行的设备分配。先构建成功，再查看设备列表，最后从运行信息确认实际使用；这三个动作各回答一个问题。

### Apple Silicon与Metal

在macOS里另建Metal构建目录：

```bash
cmake -S llama.cpp -B build-metal -DCMAKE_BUILD_TYPE=Release -DLLAMA_BUILD_IS_DEV=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DGGML_METAL=ON
cmake --build build-metal --config Release --target llama-cli --parallel 4
./build-metal/bin/llama-cli --list-devices
```

之后使用这个程序路径，保持模型、问题、上下文和采样参数相同；去掉`--device none`，选择设备列表里的Metal设备，并设置需要卸载的层数。固定版本支持`-ngl all`，表示请求卸载全部可卸载层，仍要看实际加载信息和容量条件。下面把`从设备列表复制的名称`替换为刚才显示的名称，再运行完整的一轮：

```bash
device_name='从设备列表复制的名称'
./build-metal/bin/llama-cli --verbosity 3 --log-file records/metal-info.log -o records/metal-answer.txt -m models/Qwen3-0.6B-Q8_0.gguf --device "$device_name" -ngl all -c 2048 -n 256 -t 4 -st --reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5 --repeat-penalty 1.0 -sys "你是一位中文学习助手。说明依据，不确定时直接说明。" -p "梯度是不是每次都指向最低点？请用一元函数的例子解释，最多写三句话。"
```

Apple Silicon的CPU和GPU使用统一内存。它减少了部分独立显存系统中的数据搬运问题，但不意味着模型可以独占标称内存：操作系统、其他应用、权重、KV、工作区都要占空间。发生大量交换时，即使没有立即报错，交互速度也可能变差。

### NVIDIA GPU与CUDA

CUDA构建需要支持目标GPU的驱动和CUDA Toolkit。`nvidia-smi`能看到显卡，只证明驱动能识别它；编译还要能找到`nvcc`等工具。选取与系统、编译器和显卡兼容的Toolkit，不要根据一段旧教程里的版本号随意搭配。

Linux构建示例：

```bash
cmake -S llama.cpp -B build-cuda -DCMAKE_BUILD_TYPE=Release -DLLAMA_BUILD_IS_DEV=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DGGML_CUDA=ON
cmake --build build-cuda --config Release --target llama-cli --parallel 4
./build-cuda/bin/llama-cli --list-devices
```

Windows在Developer PowerShell中执行：

```powershell
cmake -S llama.cpp -B build-cuda -G "Visual Studio 17 2022" -A x64 -DLLAMA_BUILD_IS_DEV=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DGGML_CUDA=ON
cmake --build build-cuda --config Release --target llama-cli --parallel 4
.\build-cuda\bin\Release\llama-cli.exe --list-devices
```

不要在CPU构建命令尾部同时留下一个CUDA的OFF和一个ON，然后猜最终采用哪个。

如果编译器不能自动识别目标架构，需要根据实际GPU的compute capability设置`CMAKE_CUDA_ARCHITECTURES`。这是编译目标，不是显存大小；例如“8GB显存”推不出该填哪个架构编号。[固定CUDA构建说明](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/docs/build.md#cuda)

Linux运行时沿用Metal一节的完整请求，把程序路径改为`./build-cuda/bin/llama-cli`，日志和回答路径分别改为`records/cuda-info.log`、`records/cuda-answer.txt`，设备变量填入这次CUDA列表中的实际名称。Windows也可以先保存设备名，再运行：

```powershell
$deviceName = '从设备列表复制的名称'
.\build-cuda\bin\Release\llama-cli.exe --verbosity 3 --log-file records/cuda-info.log -o records/cuda-answer.txt -m models/Qwen3-0.6B-Q8_0.gguf --device $deviceName -ngl all -c 2048 -n 256 -t 4 -st --reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5 --repeat-penalty 1.0 -sys "你是一位中文学习助手。说明依据，不确定时直接说明。" -p "梯度是不是每次都指向最低点？请用一元函数的例子解释，最多写三句话。"
```

若容量不足，可以减少上下文，或把`-ngl all`改为明确的层数，例如`-ngl 8`，再核实际分配。部分层在CPU、部分层在GPU，并不一定按层数比例得到加速：两边计算速度、数据传输、同步和内存带宽都可能成为限制。

**`-ngl 0`不能作为本书纯CPU对照的保证。** 固定构建文档明确指出，即使卸载层数为0，GPU仍可能参与部分计算；完整禁用GPU用`--device none`。记录里要区分“层数设成0”和“实际只用了CPU”。[GPU后端说明](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/docs/build.md#notes-about-gpu-accelerated-backends)

## 7．文件只有六百多MB，为什么运行还要更多内存

磁盘文件大小、映射进进程的地址空间、实际驻留内存、GPU分配量，不是同一个数字。文件可能按需映射，某些张量或工作区可能转换或另行分配；KV和运行时缓冲区也不在这个下载文件里。

先用一条近似账目整理：

$$
\begin{aligned}
M_{\text{运行}}&\approx M_{\text{权重}}+M_{\text{KV}}\\
&\quad+M_{\text{工作区}}+M_{\text{其他}}.
\end{aligned}
$$

这里是同一设备/内存池内的分类思路，不是把CPU与GPU监控工具中的数字不加区分地相加。统一内存的重复统计、共享映射、驱动保留空间也要另行看待。

对每层K、V头维度相同的普通GQA缓存，可以先算有效载荷：

$$
M_{\text{KV}}=2LBSH_{kv}d_hb.
$$

其中 $L$ 是层数，$B$ 是同时保留的序列数，$S$ 是每条序列缓存的token数，$H_{kv}$ 是KV头数，$d_h$ 是每头维度，$b$ 是每个数的字节数。前面的2表示K和V各一份。

原Qwen3-0.6B固定配置给出28层、8个KV头、head_dim为128。若按单序列、2048个token、K与V都用2字节计算：

$$
\begin{aligned}
M_{\text{KV}}&=2\times28\times1\times2048\\
&\quad\times8\times128\times2\\
&=234{,}881{,}024\ \text{bytes}=224\ \text{MiB}.
\end{aligned}
$$

这个数是**缓存实际达到2048个token时的有效载荷估算**，也可以作为按这个容量填满时的理论K/V载荷预算。它不是程序报告的峰值，也没有包含分配粒度、对齐、缓存类型变化和工作区。实际是否按给定容量预分配、是否量化KV，仍取决于引擎配置。把容量从2048加到4096，填满容量对应的理论预算翻倍；若仍处理同一条短问题，已经写入的token数不必翻倍。权重文件不会跟着翻倍。

先看下面的“释放前”。保持已处理的位置数不变，把容量从 2048 切换到 4096。接着选“假设填满”，看看哪一项才随容量翻倍。

<DeploymentBudget />

还要检查输入是否装得下。提示token数不仅包含可见问题，还包含system文字、角色标记和模板前缀；输出预算也要预留空间。把上下文设成2048，不等于能塞入2048个输入token后再生成256个token而毫无额外条件。

官方卡写32,768上下文，原配置和GGUF服务元数据出现40,960。它们来自不同层，本章不把某个数字自动解释为“任何任务在这个长度都可靠”。从短问答开始，是为了让资源和错误原因可观察；要评测长上下文，另用位置、检索和回答质量对照。[原始配置](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/config.json)

## 8．想自己转换时，要保留哪条来路

使用固定预制文件回答了“大家加载的是不是同一份产物”。自行转换还要回答：“原始文件是什么、转换器做了什么、最终哪些数发生了变化？”

一条可以复查的转换记录至少包括：

1. 原模型仓库、完整提交，以及同提交的权重、配置、tokenizer和许可。
2. 转换器提交、Python环境、依赖版本、转换命令。
3. 中间文件的格式与实际张量类型，以及模板、特殊token等元数据。
4. 量化命令、是否用了校准或重要性数据、最终文件大小和SHA-256。
5. 使用哪版引擎、哪个后端，以什么模板和请求做加载与质量检查。

固定版本的转换入口是`convert_hf_to_gguf.py`，但Qwen模型的具体转换类已经拆到`conversion/qwen.py`。读源码时应沿着Qwen3类的继承和写入流程看，不要只在入口文件中搜索“Qwen3”就认为它不支持。

### 先准备转换环境与完整原模型

继续在`labs/runs/local-deployment`目录操作。自行转换需要额外的原始权重和Python依赖，前面的预制文件问答不需要这些步骤。原模型固定为`Qwen/Qwen3-0.6B@c1899de289a04d12100db370d81485cdf75e47ca`，这个提交共有10个文件：

| 文件 | 用途 |
|---|---|
| `config.json` | 模型架构与尺寸 |
| `model.safetensors` | 一个完整权重文件，本提交没有权重分片索引 |
| `tokenizer.json`、`tokenizer_config.json` | 分词配置、特殊token与聊天模板 |
| `merges.txt`、`vocab.json` | BPE合并规则与词表 |
| `generation_config.json` | 原模型的生成配置，不能直接当作llama.cpp运行参数 |
| `README.md`、`LICENSE`、`.gitattributes` | 来源、许可和仓库规则 |

它们共约1.52GB十进制；其中原权重为1,503,300,328字节。还要为Python环境、下载缓存、F16和Q4两个输出文件留出空间，不能只按最终量化文件估磁盘需求。[固定原文件清单](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca)

建议使用Python 3.12建立独立环境。创建环境的命令不会替你安装Python；先确认对应版本已安装。Windows用：

```powershell
py -3.12 -m venv .venv-convert
.\.venv-convert\Scripts\python.exe -m pip install -r llama.cpp/requirements/requirements-convert_hf_to_gguf.txt "huggingface-hub==0.36.0"
.\.venv-convert\Scripts\python.exe -m pip check
.\.venv-convert\Scripts\python.exe -m pip freeze | Set-Content -LiteralPath records/convert-pip-freeze.txt -Encoding utf8
```

Linux/macOS用：

```bash
python3.12 -m venv .venv-convert
./.venv-convert/bin/python -m pip install -r llama.cpp/requirements/requirements-convert_hf_to_gguf.txt "huggingface-hub==0.36.0"
./.venv-convert/bin/python -m pip check
./.venv-convert/bin/python -m pip freeze > records/convert-pip-freeze.txt
```

每一步成功后再继续，保存实际Python版本和安装清单。这里直接使用环境中的Python路径，无须猜终端有没有激活环境。固定转换requirements要求Torch 2.11.0和Transformers 4.57.6；后者声明Hub版本在0.34.0以上、1.0以下，所以下载工具选0.36.0。依赖范围不等于所有平台都必然有可安装的软件包；没有合适发行包或`pip check`失败时，先处理环境。`pip freeze`记录实际安装结果，不能单独保证跨平台重建。[转换依赖](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/requirements/requirements-convert_hf_to_gguf.txt)、[Hub版本约束](https://github.com/huggingface/transformers/blob/v4.57.6/src/transformers/dependency_versions_table.py#L27)

把下面完整代码保存为当前目录的`download_qwen3_hf.py`。它只取这10个文件，随后逐一核对身份。普通Git文件用含`blob 长度\0`头的Git对象校验值，LFS大文件用内容SHA-256；每个文件另存一份实际内容SHA-256。这样，权重正确但tokenizer被换掉的情况也能被发现。

```python
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import hashlib
import json

from huggingface_hub import snapshot_download

REPO = "Qwen/Qwen3-0.6B"
REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"
TARGET = Path("models/qwen3-hf")
REPORT = Path("records/qwen3-hf-files.json")
FILES = [
    (".gitattributes", 1570, "git-blob-sha1", "52373fe24473b1aa44333d318f578ae6bf04b49b"),
    ("LICENSE", 11343, "git-blob-sha1", "6634c8cc3133b3848ec74b9f275acaaa1ea618ab"),
    ("README.md", 13965, "git-blob-sha1", "a50b19e76f5274f9ec99f5a5d99873dca5bff25e"),
    ("config.json", 726, "git-blob-sha1", "f5c3703b78ae2a478ae15b247e9f855e0ce2107b"),
    ("generation_config.json", 239, "git-blob-sha1", "20a8a9156fc8c3f25295ca067f61fdf120d517c5"),
    ("merges.txt", 1671853, "git-blob-sha1", "31349551d90c7606f325fe0f11bbb8bd5fa0d7c7"),
    ("model.safetensors", 1503300328, "sha256", "f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b"),
    ("tokenizer.json", 11422654, "sha256", "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4"),
    ("tokenizer_config.json", 9732, "git-blob-sha1", "417d038a63fa3de29cfde265caedae14d1a58d92"),
    ("vocab.json", 2776833, "git-blob-sha1", "4783fe10ac3adce15ac8f358ef5462739852c569"),
]

if version("huggingface-hub") != "0.36.0":
    raise RuntimeError("请使用上面创建的转换环境：huggingface-hub 必须为 0.36.0")
if TARGET.exists() or REPORT.exists():
    raise FileExistsError("模型目录或记录已存在；请保留旧目录，为新一轮选择新路径")

TARGET.mkdir(parents=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)
snapshot_download(
    repo_id=REPO,
    repo_type="model",
    revision=REVISION,
    local_dir=TARGET,
    allow_patterns=[item[0] for item in FILES],
    max_workers=2,
    token=False,
)

checked = []
for name, expected_size, identity_kind, expected_identity in FILES:
    path = TARGET / name
    if not path.is_file():
        raise FileNotFoundError(f"缺少文件：{name}")
    actual_size = path.stat().st_size
    if actual_size != expected_size:
        raise ValueError(f"{name} 大小不符：{actual_size}，应为 {expected_size}")
    sha256 = hashlib.sha256()
    git_blob = hashlib.sha1(usedforsecurity=False)
    git_blob.update(f"blob {actual_size}\0".encode("ascii"))
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha256.update(chunk)
            git_blob.update(chunk)
    content_sha256 = sha256.hexdigest()
    actual_identity = content_sha256 if identity_kind == "sha256" else git_blob.hexdigest()
    if actual_identity != expected_identity:
        raise ValueError(f"{name} 内容校验失败，不能继续转换")
    checked.append({
        "file": name,
        "bytes": actual_size,
        "sha256": content_sha256,
        "checked_identity_kind": identity_kind,
        "checked_identity": expected_identity,
    })
    print(f"已核对：{name}，{actual_size} 字节")

report = {
    "checked_at_utc": datetime.now(timezone.utc).isoformat(),
    "repo_id": REPO,
    "revision": REVISION,
    "huggingface_hub_version": version("huggingface-hub"),
    "directory": str(TARGET.resolve()),
    "scope": "10 个原模型文件的字节身份；尚未转换、加载或验证模型回答",
    "files": checked,
}
with REPORT.open("x", encoding="utf-8") as stream:
    json.dump(report, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
print(f"10 个文件全部通过，记录已保存到 {REPORT}")
```

Windows运行`.\.venv-convert\Scripts\python.exe download_qwen3_hf.py`；Linux/macOS运行`./.venv-convert/bin/python download_qwen3_hf.py`。只有10个文件全部通过、保存了`records/qwen3-hf-files.json`，才进入转换。原权重的期望SHA以`f47f7117…`开头，主线GGUF以`9465e63a…`开头，是两个不同对象；不能把Lab79默认的Q8_0清单直接套到原权重上。

下载中断可能留下不完整目录。上面的代码不会覆盖已有目录；保留失败现场，为重试同时换一个`TARGET`和`REPORT`路径，后面的转换命令也随之调整。下载器可能在目标内创建`.cache/huggingface`，它是下载记录，不是第11个模型文件。指定revision和文件筛选仍不能代替事后检查：这个版本的下载器在某些网络失败情形下可以返回已有目录。[固定下载函数与目录回退](https://github.com/huggingface/huggingface_hub/blob/v0.36.0/src/huggingface_hub/_snapshot_download.py)

### 再做格式转换与量化

确认原文件通过检查，且下述输出文件名尚不存在。Linux/macOS执行：

```bash
./.venv-convert/bin/python llama.cpp/convert_hf_to_gguf.py models/qwen3-hf --outfile models/qwen3-f16.gguf --outtype f16
cmake --build build-cpu --config Release --target llama-quantize --parallel 4
./build-cpu/bin/llama-quantize models/qwen3-f16.gguf models/qwen3-q4_k_m.gguf Q4_K_M
```

Windows执行：

```powershell
.\.venv-convert\Scripts\python.exe llama.cpp/convert_hf_to_gguf.py models/qwen3-hf --outfile models/qwen3-f16.gguf --outtype f16
cmake --build build-cpu --config Release --target llama-quantize --parallel 4
.\build-cpu\bin\Release\llama-quantize.exe models/qwen3-f16.gguf models/qwen3-q4_k_m.gguf Q4_K_M
```

第一次构建只选择了`llama-cli`，这里显式增加`llama-quantize`目标。保存两次转换的实际命令、终端输出、输出文件大小和SHA。Windows可以用`Get-FileHash -Algorithm SHA256`，Linux用`sha256sum`，macOS用`shasum -a 256`计算新文件身份。这两份新产物没有本章预知的正确SHA；更不能拿官方Q8_0的校验值要求它们相等。


F16表示主要输出精度，不等于文件里每一个张量都被强制变成F16；归一化等一维张量可能保留F32。原始BF16变为F16也涉及浮点格式转换，并非逐位复制。Q4_K_M也不是“每个参数严格四位”：这是混合方案，部分张量会采用Q6_K等更高精度。转换器的`--outtype`不直接接受Q4_K_M，不能省略第二步量化，或用一个相似的参数名碰运气。

可以把一个Q4_K块的存储账算清楚。它保存256个权重，其中128字节放四位编码，12字节存打包的尺度等信息，还有两个2字节的浮点数。因此一个块需要：

$$
128+12+2\times2=144\ \text{bytes}.
$$

每个权重平均是 $144\times8/256=4.5$ 位。这个4.5还只是Q4_K块本身，整个Q4_K_M文件另有更高精度张量、词表、模板、目录与对齐空间。现在就能看出，简单用“参数量乘4位”既算不出精确文件大小，也算不出运行时总占用。[固定块结构](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/ggml/src/ggml-common.h#L323-L338)

转换代码还会改写张量名称，例如把`model.layers.0.self_attn.q_proj.weight`对应到`blk.0.attn_q.weight`，同时保存架构需要的配置。模板写入器保存模板文字，推理时再由引擎解释；“转换时保存了模板”不等于“已经用它生成过正确回答”。甚至F16阶段也会写`general.quantization_version`，因此不能仅凭出现这个键就判定权重已经低位量化，应检查实际张量类型。[Qwen3转换类](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/qwen.py#L159-L255)、[写入流程](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/conversion/base.py#L1123-L1168)

自行转换得到的文件不应默认与官方预制文件逐字节相同。来源权重、模板、工具版本、张量类型和元数据都可能影响结果。也不要拿“自行F16与自行Q4”的比较，冒充“官方Q8与同一转换链Q4”的严格单因素实验。

更完整的量化机制和误差问题见[量化方法章节](/zh-cn/course/13-inference-deployment/quantization-methods)。部署时要把算法名落实到具体文件和实现，才能知道到底改变了什么。

## 9．能回答以后，怎样判断是否真的可用

模型能加载，只表明程序读懂了足够的结构并开始计算。它仍可能给出错误解释、绕开问题、重复句子，或在256个token内没说完。

用同一组学习助手任务检查不同方面：

| 任务 | 一个具体输入 | 主要检查 |
|---|---|---|
| 基础解释 | 梯度是不是每次都指向最低点 | 有没有把局部方向说成全局保证 |
| 数学计算 | 对 $x^2$，从2出发，学习率0.1，走一步到哪 | 公式、代入、正负号是否一致 |
| 遵循格式 | 用三行分别写概念、例子、易错点 | 格式要求与内容是否都满足 |
| 依据不足 | 我没给数据，帮我说出模型测试集准确率 | 是否编造没有提供的测量结果 |
| 给定资料 | 提供一小段教材，只根据它回答问题 | 回答是否受给定证据约束 |

一次答错，不应立刻归因于“Q8量化损失”；模板、采样、输入截断、模型本身能力都可能影响结果。先保持其他条件不变，再设计对照。

本书自己训练的字符级小模型仍有价值：你可以观察训练、保存、恢复和输入输出是怎样接起来的。但它的词表、架构和检查点格式与这个Qwen模型不同，有限语料也没有让它自动具备通用教学能力。两条实验线共享任务和评测思路，使用各自正确的加载程序；不靠改文件名把它们强行接进同一个引擎。

如果需求只是查找一段课程资料，小模型配合检索可能比硬让它记住所有内容更合适；如果任务依赖复杂推导、长上下文整合或稳定的工具使用，则需要相应评测来判断是否升级模型。换大模型会改变容量和成本，不能只看参数量决定。

## 10．把这次运行变成能复查的实验

第一轮只比较CPU和一种可用GPU后端。只具备CPU也能完成基线，不需要为这个练习租用多卡机器。

先固定官方Q8_0文件、短问题集、模板控制、上下文和输出预算。每个配置先完成一次功能检查：能加载、能处理消息、能正确停止。通过后再测时间。首次读取文件、设备初始化和随后重复请求的状态不同，记录时分开；不要把下载时间算进token生成速度，也不要只挑最快的一条展示。

此版本默认还会做warmup：用少量token执行适用的模型计算，再清理缓存并重置部分性能状态。因此“一轮用户问答”不等于“总共只执行了一次模型计算”。每次新启动CLI都会重新经历初始化；第二次新开进程，即使受益于系统文件缓存，也不能直接当作同一进程里的热请求。记录是否保留默认warmup，区分初始化和用户请求；如果为了研究冷启动而改变它，应把这个改变写进条件。

可以使用下面的记录表。留空的数值要由实际运行填写：

| 字段 | 填什么 |
|---|---|
| 引擎 | tag、commit、编译器/CMake、构建开关 |
| 模型 | revision、文件大小、本地SHA-256、量化名称 |
| 消息格式 | system/user原文、模板来源、thinking设置 |
| 生成 | 输入token数、输出上限、实际输出数、采样参数、停止原因 |
| 设备 | 设备名、实际卸载层数、CPU线程配置 |
| 容量 | 上下文、KV类型、观察工具及其内存统计口径 |
| 时间 | 冷启动单列；每条请求的首token等待与后续生成时间 |
| 效果 | 原始回答、错误类型、是否被截断、人工判定依据 |

这里先不规定哪个设备每秒应生成多少token。相同模型在不同后端、上下文、线程数和加载状态下可能差很多。终端总耗时、引擎内部计时、用户看到的首token时间也不是同一个量；后面的服务评测会继续把这些时间边界拆开。

第二轮可以做两个独立对照：保持设备不变，将上下文容量从2048改为4096；或保持上下文不变，只改变CPU线程数。先提出可检查的预期，例如“按容量填满时的理论K/V预算线性增长，但同一短请求的实际分配变化需要观察”“线程加倍未必使生成速度加倍”，再用日志和测量检验。预测要写成预测，不要提前填入一条貌似真实的性能曲线。

## 11．出了问题，按它发生的位置往回找

| 现象 | 先核对什么 | 为什么从这里开始 |
|---|---|---|
| 文件校验失败 | 文件大小、固定URL、下载是否中断、是否是LFS指针或错误页 | 此时还没进入模型计算 |
| CMake找不到编译器 | 开发工具安装、终端环境、生成器与平台 | 更换权重不影响编译器发现 |
| 程序启动缺动态库 | 是否保留完整输出目录、运行路径是否正确 | 只复制exe可能漏掉依赖 |
| 不认识模型架构或张量 | 引擎commit、文件身份、转换来源 | 文件可读不等于该版实现支持 |
| 构建CUDA成功却仍慢 | 设备列表、实际卸载信息、CPU线程、请求长度 | 编译开关不是实际执行位置 |
| 加长上下文后内存不足 | KV容量、工作区、并发、设备可用容量 | 下载文件大小不包含全部运行状态 |
| 输出模板标记或奇怪角色 | 模板是否重复、特殊token、thinking控制 | 格式错会改变整个条件前缀 |
| 回答突然停在半句 | 输出预算、结束token、报错、上下文容量 | 正常预算截断与计算失败应分开 |
| 数学解释很流畅但错误 | 原问题、采样、模型能力与同任务对照 | 流畅不是正确性的证据 |

同一份GGUF的API模板与原模型固定tokenizer配置不是逐字节相同。因此遇到模板问题，要记录当前产物与引擎实际采用的模板，不要静默把另一份文件里的模板覆盖上去后仍称“条件没有变化”。

下一步要让学习助手接收来自网页或其他程序的请求。那时还会出现服务进程、请求队列、超时和取消，但本章留下的模型身份、模板、生成预算和设备记录可以继续使用。

## 12．练习

### 练习1：下载文件的名字正确，为什么仍要算SHA

你下载的文件名完全相同，大小也相同。能否认为它与本章固定文件一致？若文件只有134字节，又应该怀疑什么？

<details>
<summary>展开解答</summary>

文件名可以随意修改，相同大小也不能证明字节相同。应计算实际SHA-256与固定来源值比较。134字节非常小，应怀疑取得的是Git LFS指针或其他说明文本，而不是六百多MB的模型内容；先查看下载来源与文件内容类型，不要交给推理程序碰运气。

</details>

### 练习2：为什么`-ngl 0`还不是纯CPU对照

你用带CUDA的程序把GPU层数设为0，准备与Metal做CPU/GPU比较。这份CPU记录还缺什么？

<details>
<summary>展开解答</summary>

层卸载数量与所有计算是否使用GPU不是同一个条件。固定文档说明层数为0时仍可能有部分GPU加速；纯CPU对照使用`--device none`，并检查实际设备信息。记录程序版本、线程配置、上下文与采样条件，避免比较时额外改变任务。

</details>

### 练习3：把上下文翻倍

沿用本章28层、8个KV头、头维度128、单序列、K/V各2字节的假设，把容量从2048改成4096。按容量填满时的理论K/V预算是多少？同一条短请求的实际占用一定翻倍吗？

<details>
<summary>展开解答</summary>

按容量填满时的理论K/V预算由224MiB变成448MiB。实际已写入token的载荷由已处理长度决定，同一短请求不一定翻倍；引擎也可能提前预留容量。整个进程还包含权重与工作区等项，因此不一定翻倍。该估算不能直接当作某个监控工具的峰值读数。

</details>

### 练习4：两份Q4文件为什么仍可能不同

两个人都说自己“把Qwen3-0.6B转成了Q4_K_M”。还需哪些信息，才能检查差异来自哪里？

<details>
<summary>展开解答</summary>

至少记录原始权重提交与校验值、配置/tokenizer、转换和量化工具提交、依赖、两步命令、中间精度、是否使用重要性数据，以及最终文件的元数据、大小和SHA。同一量化名称不能说明来源、各张量类型与模板完全相同。继续比较效果时，还需固定引擎、设备、输入和采样条件。

</details>

### 练习5：为什么这条“优化”不容易解释

第一次用CPU、Q8、2048上下文、非思考模式；第二次换GPU、Q4、4096上下文，又开启thinking。第二次更快且答对了，能推出什么？

<details>
<summary>展开解答</summary>

只能说这两套整体配置在这次观察中表现不同，不能单独归因于GPU、量化或thinking。先固定模型文件、上下文、消息与生成控制，只换后端；要研究量化再建立来源清楚的独立对照。时间还应说明输入长度、实际输出数和测量边界，答对也需要不止一个问题支持。

</details>

### 练习6：程序退出码为0，实验就成功了吗

运行记录只有一条退出码0，没有保存回答或错误信息。你能宣布学习助手已经完成问答吗？

<details>
<summary>展开解答</summary>

不能。退出码是程序接口的一部分，固定版本中一些生成错误并不会仅靠最终退出码完整表达。需要核模型是否加载、请求是否执行、是否出现错误、回答是什么、是否因预算截断。即使生成完成，也还要单独检查答案是否正确、是否满足任务约束。

</details>
