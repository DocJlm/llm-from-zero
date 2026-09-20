# 1306原创正文与Lab77作者检查

2026-09-21，root。1306候选已有完整正文12节、一个延伸推导和六题详解。当前只是候选内容与实验检查，接入后的最终身份及网站验收另记；不能推定1307或整编已完成。

## 内容与来源

文章从0.4落到等距刻度开始，五数affine编码、裁剪、含零校准、全零/非零常量、具体对称规则，接同一2×4权重的per-tensor/per-row，再解释Ex、XXᵀ、编码类型与W/A/KV对象，最后打包/尾组/字节和完整运行步骤。不是easy-vibe课程内容的改写。

PyTorch固定版本来源由quantization_affine_source局部通读；root全文读其12892B笔记与manifest，另亲读observer.py344–422及AffineQuantizerBase.cpp102–192，核采用函数。未把公开API所有设备分派或整个后端标成已审。

原码范围−7..7、absmax/7是教学约定；不声称等于PyTorch默认INT8127.5分母。整数零点round顺序、eps与常数组、float-qparams例外保留；NF4/双量化直接链接1005与旧Lab53，无旧机制重跑。

root浏览Python官方3.12 Fraction页（完整可见正文）与builtins入口，采用Fraction构造和__round__中点取偶说明；没有通读builtins全部内容。实验以整数/分数字符串构造，不用二进制float作为原始数学值。

独立正文审稿全文592行及全部练习通过。唯一C1收紧已采纳：XXᵀ=cI是充分条件，c≥0，固定E偶然相等不反推该条件。另把开场改成直接提问式陈述，不改变定义或结果。独立审稿身份对应修订前版本，保留原记录，不重写过去hash。

## 一次固定实验

执行前建立 `research/inference-quantization-lab-plan.md`，程序与fixture先AST/JSON解析，无机制运行。随后唯一命令：

```text
.venv/Scripts/python.exe -B -X utf8 labs/77-affine-quantization/affine_quantization.py --output labs/77-affine-quantization/outputs/rational-report.json
```

首次即exit0，Python3.12.10，纯标准库Fraction。实际为一个权重矩阵、两条输入、两种量化路径、16个权重编码、含基线6次小matvec、五标量加一个裁剪值、一次半字节打包回读。没有模型/优化器/训练/性能测量，没有重跑旧Lab。

代码SHA `797bb4cd71ae9a558a36f7f760cf9f2203da37eb271383c7a20a5d8731722d2b`，fixture SHA `0136a8c92046d0383f3f6aa245fbdc4f5db1be52d00656c20b4041fa8bf33d6e`，原始报告SHA `5a84aea824e19b8c21d15858e372522824602563cf347faf5b4e1478ddea674e`。报告中的源身份与实际文件一致。后续README措辞修正不改变代码/输入/结果。

per-tensor权重MSE383/3136，per-row195/3136；两样本逐项输出和码表均与独立审稿预先手算一致。矩阵非裁剪半格界、中点正负号、z奇数先后顺序、`01 46 f4`回读明确检查通过。这是精确小数组机制结果，不是某模型量化质量或速度证据。

拒绝覆盖路径在main入口静态可见，open使用x模式；没有额外调用脚本来制造覆盖错误，不把静态检查描述成已执行该失败路径。未用-O运行，所有assert有效。

独立Lab审查单独读取已保存产物与源文件，不导入执行。其README建议把“第二个输出”改成“对第二条输入，这一行的输出”，已采纳，避免混同第二个输出分量。

## 阶段检查

最初候选静态检查在C1修订后通过：101条公式严格KaTeX及实际Markdown渲染、6个答案、4个正文内链、全部先修无环。随后仅开场文案修订，最终正式版本仍需独立保存身份及构建/浏览器读数。Python片段只做AST解析，不另运行一遍与Lab相同的机制。

LLM.int8 v2、SmoothQuant v7由两个代理完成一手全文/图表阅读，供下一章1307；root已全文读两篇中文笔记，首次合并工具输出中段截断后按缺失范围补读。root没有把代理全文阅读算作自己亲读原PDF。前一篇20页文字、15页实际PNG覆盖全部图表；后一篇13页文字+PNG全部，具体范围与来源身份以两包台账为准。两篇历史方法的性能数不放进本章当新实验。

后续GPTQ/AWQ仍由明确有限任务补读。持续私有push保存各批成果，整书未完成、未公开。
