# Lab96模型与CPU至多GPU实验设计

状态：完整设计输入，未执行模型。程序的默认extract和协议替身结果不进入模型成绩。先完成应用实现与冻结输入，再按本设计自愿执行；不自动下载权重、申请GPU或调用付费API。

## 固定输入与问题

model-design.json列完整model case原始问题、默认Policy/资料包、所需导入/更新动作和逐条判读要点。每次创建新任务/尝试，不沿用旧上下文。用Lab96真正的允许集合、词法检索和打包得到两消息，保存原文/版本、完整消息及SHA；模型不得读取作者判读要点。无命中或范围拒绝不调用模型，单列为应用控制，不算模型拒答。

同一问题在不同backend/数值精度下，先核完整messages相同；分词结果、后端模板和输入ID不同就不能当成同一计算设置。HTTP profile使用服务/tokenize与生成IDs核对；HF profile把apply_chat_template直接tokenize，与先渲染再encode(add_special_tokens=false)交叉检查。任何不一致保留为配置失败，不截短输入来“凑相同”。

## 模型身份与环境

采用Qwen/Qwen3-0.6B @ c1899de289a04d12100db370d81485cdf75e47ca。model-design.json继承既有四配置/分词文件与model.safetensors的预期身份；这是历史预期，执行前重新核实际文件。不得把一个相同目录名/服务别名当验证，也不下载不明同名量化文件替代。

| profile | 固定主要软件与数值设置 | 生效前检查 |
|---|---|---|
| cpu-hf-fp32 | Python3.13.7；torch2.9.1+cpu；Transformers4.57.3/tokenizers0.22.1/safetensors0.7.0；FP32，2计算线程，batch=1 | 新venv/实际版本、CPU指令可用、权重SHA；不启用device_map或依赖未安装accelerate |
| gpu-hf-fp32 | Linux Python3.12或Windows3.13；torch2.9.1+cu128，HF其余同上；FP32，batch=1 | 保存实际GPU/驱动/编译CUDA，检查可用；关闭TF32再记录实际设置 |
| gpu-hf-bf16 | 同上，明确BF16 | 检查该GPU/版本支持BF16；不支持记environment_unsupported，不静默换FP32 |
| gpu-vllm-fp16 | 独立Linux x86_64 Python3.12；vLLM0.29.0固定提交；FP16，单GPU | 按已核wheel依赖安装，实际resolver/import/启动通过后才执行 |

PyTorch官方cu128索引已定位2.9.1的Linux cp312与Windows cp313两个wheel及SHA，见research/manifests/application-delivery-torch-wheel-links.json；只查元数据，未下载/安装。硬件/驱动兼容必须在执行机器确认。[官方索引](https://download.pytorch.org/whl/cu128/torch/)。

vLLM环境不能套用HF的torch2.9.1。已核0.29.0发布元数据固定torch2.13.0、torchvision0.28.0、torchaudio2.11.0并要求Transformers>=5.10.4；旧CUDA安装文字与wheel依赖口径也不同，沿用1310 startup-notes的具体处理。torchaudio当时元数据未声明Requires-Dist，不能据版本号直接断言冲突，也不能推为ABI可用。独立安装前保存解析计划，成功后保存真实包清单；失败就保留失败，不用--no-deps假装依赖解决。

## 生成合同

HF模型eval/inference_mode，单条输入、no padding/truncation、local_files_only=true、trust_remote_code=false。关闭thinking、add_generation_prompt=true；不另加special tokens。8192操作窗口，新增上限512，输入最多7680；超限与无资料在生成前停止。

HF使用do_sample=false、num_beams=1、num_return_sequences=1、seed=0、EOS IDs [151645,151643]、pad151643。只取新增ID，EOS也计入预算；解码skip_special_tokens=true、clean_up_tokenization_spaces=false，不strip、补括号、裁掉围栏或重试。末个新增ID为EOS才记stop；达到512且未EOS为length，其他停止保留具体原因。JSON和引文沿用本应用检查，机械通过仍需人工逐条审核。

HTTP使用NETWORK及wire Schema的固定请求：n=1、stream=false、temperature=0、top_p=1、top_k=-1、min_p=0、seed=0、max_completion_tokens512、return_token_ids=true；无response_format约束后端、工具/LoRA/多模态。服务启动以原HF目录、别名llm0-qwen3-06b、host127.0.0.1、max-model-len8192、max-num-seqs1、dtype half、generation-config vllm为本实验设置；不是旧1310的2048/2设置。启动能力/显存不足须如实报告。

每profile最多900000ms完成环境加载/服务就绪，单请求包含检索/预检/生成的期限180000ms，全部问题总期限2700000ms；900秒不是预计加载时间。HF同步GPU计时边界，独立监督进程负责超时；返回未知时不补发。重复运行必须另起run_id，不挑一次好结果覆盖失败。

## CPU、单GPU、多GPU的比较

先逐profile按case_id顺序串行，每题一遍，seed=0。保存冷加载时间；不把第一次加载摊进某一题后与热请求直接比较。可选第二轮热状态重测必须所有题一同另编号，保留首轮，不能选择性挑题。

多GPU采用完整模型副本承接独立问题，每GPU一个进程或vLLM服务端口。实际设备数g固定后，排序后的case列表第i项派给i mod g；每条尝试从头到尾在同一GPU，不把一条上下文拆给不同设备。g可为2或4，若设备少/不支持该dtype就记环境不足。每个backend/dtype分别分配，不混合不同卡或精度后报成统一速度。

记录协调器从全部启动到最后收尾的真实墙钟，以及每卡/每题记录；并行子耗时之和不是总耗时。聚合质量按全部case逐项合并，不能平均不同大小分片的百分比。0.6B能否受益由实测决定，不许预写“多卡线性加速”。这里是多卡独立请求实验；模型/张量切分另见训练/推理系统章节，不把此设计称张量并行。

## 结果、资源和判读

每次保存：环境/权重/模板/程序身份，问题和当前资料，完整messages/IDs，输出IDs和原始文本或HTTP原体，终态，实际阶段/期限/取消，机械检查，逐claim人工支持判断与理由；笔记保存另做，不让模型声称“已保存”替代Receipt。

资源记录包含实际CPU/GPU、RAM/VRAM、dtype、线程、加载及请求耗时；HF用同步后的max_memory_allocated/max_memory_reserved，且说明只覆盖框架分配。CPU/整个服务的RSS用明确OS采样工具/版本/100ms间隔记录sampled_peak，未采样就为null而非0。模型权重字节可核，不据此推断总内存；没有测量就不填吞吐、TTFT、显存或费用。

质量至少分：应执行/未执行及原因、严格JSON/Schema、引文可定位、语义supported/partial/unsupported/unknown、成功/失败/超时/未知。普通问题、无资料控制、资料攻击和版本变化分组；保留失败分母。作者判读要点给语义准则，不要求模型逐字复述；未独立人工审核的输出保留unreviewed。

本轮没有加载权重、分词、生成或测试GPU；model-design.json的32个profile-case记录都是计划，其中无资料控制按条件不发模型请求。不得将这些计划数写成已完成run数。
