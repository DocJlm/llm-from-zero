# 在末尾补一个零，为什么多占一个位置

2026-12-26。[Lab184](../../docs/zh-cn/labs/audio-frame-ledger.md)用两份程序生成的非语音样本做对照。读者可以在同一页补上最后一个点，再去掉它。即使不开扬声器，也能从八个格子看出最后一组装了几帧。两份信号使用相同的 96 段时间划分，便于逐条比较峰值。波形条只帮助找位置，完整帧数由采样点计算。

## 补进信号的零和批处理补齐的零

[生成器](../../labs/184-audio-frame-ledger/boundary.py)用固定整数序列构造三段衰减的短噪声。把 A 的所有采样值复制到 B 的开头，再给 B 添加一个零。文件头也随之改变，所以要从两个 PCM16 WAV 取出采样数据再比较。两份数据的前 15759 个采样值逐点相同，新增点的振幅为零。区间左闭右开。

| 16 kHz 单声道 | A | B |
| --- | ---: | ---: |
| 点数 | 15759 | 15760 |
| 最后完整帧覆盖 | [15200, 15600) | [15360, 15760) |
| 尾部未用点数 | 159 | 0 |
| 单独计算的特征形状 | 96 × 80 | 97 × 80 |
| 分词结果中编号 200011 的数量 | 12 | 13 |

[实际前处理](sample-boundary-20261226-processor.py)先核[本地固定快照](../manifests/microsoft-phi-input-processors-20261114.json)，再执行 [Phi-4-multimodal-instruct 的处理器](https://huggingface.co/microsoft/Phi-4-multimodal-instruct/blob/93f923e1a7727d1c4f446756212d9d3e8fcc5d81/processing_phi4mm.py)与分词器。从读者包读取两份 PCM，分别处理。两组特征与[独立计算](../phi-vision-pages-v1/check-input-processors.py)的最大绝对差都小于 0.000013。A 与 B 的前 96 帧逐元素比较，最大绝对差为 0。B 的第 97 帧里 80 个数都非零。末点虽为零，这一窗还读入了前面的 399 个点。

再把 A、B 合成一批并交换顺序复测。批内每条都分到 97 行特征，A 在最后补一行，掩码只保留前 96 行。B 的最后一行有效。文字提示相同，含音频占位的有效长度分别为 14 和 15。按各自掩码取回的特征和文字编号都对得上单独处理的结果。[两种顺序及数值](sample-boundary-20261226-processor.json)只覆盖 CPU 前处理，没有加载语言模型权重或生成文字。

## 哪些读者需要声音

[声学帧包](../../docs/public/labs/audio-frame-ledger/audio-frame-ledger.zip)含两份无语音 PCM、代码、说明和来源。[构建与复查](sample-boundary-20261226-pack.py)解包重造，逐字节检查峰值表和 WAV，再跑 48 组长度、两种声道、短输入与末点实验。原有许可文件和第三方说明未改动。首次分包在读取许可索引时发现旧摘要，已同步[下载清单](../../docs/public/labs/archive-checksums.txt)与[包内声明索引](../../docs/public/notices/experiment-packages.txt)。复查脚本同时核对两处。原包 720539 字节，新包 38525 字节。

[Lab114 的逐字核对](../../docs/zh-cn/labs/multimodal-evidence-assistant.md)使用另一份[九文件练习包](../../docs/public/labs/evidence-transcripts/evidence-transcripts.zip)。在只解开这九个文件的目录中，运行默认检查和三条引文查询。原讲解搜索“6除以9”命中字符 [23, 27)，上下文却有“6除以90億”。更正中搜索“6改為七”无匹配，“6改為期”才匹配 [3, 7)。保留原有整段采样区间和空的词时间。这里复核的是已有转写，未重新识别原声。

[范围核对](sample-boundary-20261226-audio.json)绑定 a3ddeb527。两段原音频在当前 Git 树中仍各有四份散文件，均在 Lab114 的原实验或导入结果里。按内容去重后，500 条归档路径对应 401 个顶层对象，连同嵌套项检查 402 个 ZIP 或 wheel 容器和 13 个 tar 容器。没有找到这两份完整原件，没有因大小或层数跳过候选。该方法不识别重编码、截取、数据库内嵌或其它未查格式。旧版的[听核与分发记录](huihui-distribution.md)和[历史提交](history-recovery-20261226.md)仍然有效。只移除了旧网页和下载包内的讲解，不改动原仓库历史，也没有采用候选配音。

## 滑块上的 12 从哪里来

在 ee7a52de7 的整站中，用键盘从 A 切到 B，表述和组内格子已经显示第 13 组，浏览器范围输入的值却仍为 12，新上限已为 13。这个现象只有读控件自身的值才能发现。[组件](../../docs/.vitepress/theme/components/PhiAudioFrames.vue)现在以总位置数作为滑块的 key，上限变化时按新范围挂载。在单页预览回放来回切换、Home 键、跳到末组及两种采样率的八种预设均正确。旧版传输核对遇到组件已修正而拒绝混用输入，最终对 a3ddeb527 重新构建和传输。

与 4fe16d2f7 的实体网站逐页比较，556 页中改动的是 Lab184、声音输入课、语音识别课、Phi 家族专题、Phi 语音带读以及实验总目录。单独用新简介替换旧简介后，总目录正文逐字节相同。移动端以 320 像素深色检查，桌面端以 1440 像素浅色检查。两种宽度都试了 17 和 22 像素字号。检查了两个样本、滑块读数、着色区、预留数、8 和 16 kHz 的八种长度选择、三个可展开问题与下载摘要。

四个组合都在 960 像素高的视口中操作，没有横向溢出。最窄屏用最大字号时，组件高于一屏。初次整块截图时固定目录栏压到截图中的波形。另逐个把下拉框、切换按钮、滑块、末组按钮和结果文字滚到屏幕中间，检查上下边界与中心点实际落到的元素。20 处读数均在视口内且中心可见。仅这一组合的整块示意截图把高度临时调到 1440 像素。其余操作使用 960 像素高。浏览器没有报告脚本异常、资源错误或水合不一致。

720 项 Node 测试均通过。556 个中文页面标题均在首位命中。758 个既有查询里有六个结果集合变化，分别是“单”“0”“p”“模型”“模型 模型”“的”，前十六项的次序均未变。92 个指定目标无丢失或排名变化，另核 30 个前批查询和三个新问题。新问题各自只指向预期的一节。两次构建均提示有超过 500 kB 的脚本分块，三个较大分块中最大的由 2666330 字节变为 2665914 字节，没有测量弱网速度。

19 项发布测试与工作流检查通过。分包生成 6254 个文件，应用预演的发布规则后回读 6252 个文件，合计 801998829 字节，目录摘要与预先生成的交付清单一致。网页包和 29 个独立附件通过本机回环传输，共 30 个响应、1036473864 字节。这里没有调用正式的 GitHub Actions、Release 或 Pages。

## 复查方法

在项目根目录使用 Python 3.13.7、Node.js 22.23.2、已锁定的前端依赖和原实验的本地预处理快照。脚本默认复查已提交的读者包，加 `--build` 才会重建。重建后同步下载清单与许可索引再运行检查。两次实际前处理均在 CPU 上完成，报告里保留本次用到的精确环境和脚本摘要。上游模块发出一条旧 image_processor_class 参数的 FutureWarning。

```powershell
$review = 'research/first-edition-review'
$stem = "$review/sample-boundary-20261226"
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
python -B -X utf8 "$stem-pack.py"
python -B -X utf8 "$stem-processor.py"
```

[原声检查](huihui-distribution.py)保留旧版默认入口。从该模块调用 `main('a3ddeb527ffbfb97f7c742b56e618b651c6d5239', expect_ledger=False)`，核对私有提交中的分发副本。以下命令从项目根目录生成[新表](sample-boundary-20261226-audio.json)，旧表保持不变。

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath $review).ProviderPath
@'
from importlib import import_module
from pathlib import Path
scan = import_module('huihui-distribution')
record = scan.main('a3ddeb527ffbfb97f7c742b56e618b651c6d5239', expect_ledger=False)
record['program'] = scan.digest(Path(scan.__file__))
scan.write(scan.HERE/'sample-boundary-20261226-audio.json', record)
'@ | python -B -X utf8 -
```

按[上一批整站检查](same-paper-20261226.md)的方法，保留同一份 4fe16d2f7 旧站目录 $old，另用 a3ddeb527 完整提交制作新目录 $dest。在[分包脚本](physical-stage-20261214.py)把模块的 REV 设为该提交，构建完成后用[本机传输脚本](../../publishing/README.md)生成 package 和 transport.json。以 `node --test --test-concurrency=2 tests/*.test.mjs` 在项目根目录运行，把完整输出存到 $dest/node.log。$cli 为本地 Playwright CLI 入口。其余检查如下。

```powershell
node "$review/compare-rehearsal-search.mjs" $old $dest "$old/rehearsal-search.json" '多出来的零放在哪里' '恰好是 399' '在终端重造这两个样本'
node "$review/catalog-title-check-20261215.mjs" $dest
python -B -X utf8 "$stem.py" browser $dest $cli
python -B -X utf8 "$stem.py" verify $old $dest
```

[浏览器步骤](sample-boundary-20261226.js)由[汇总程序](sample-boundary-20261226.py)调用。[结果](sample-boundary-20261226.json)对应最后一版。截图与分包均留在项目外，本批未运行公开发布流程。
