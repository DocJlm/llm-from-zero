# 离线打开实验包时，从许可找到对应的来源说明

2026-12-28。修订前的作者提交为 `32a8ecf1d32a512f1b481bdb7eb2a81a713a0788`。对应[实验资源页](../../docs/zh-cn/resources/index.md#lab-package-notices)和[早期核查](zip-notices.md)。四份 ZIP 都属于 29 份独立附件。文件名不变，发布时以[新版摘要和大小](../../docs/.vitepress/notice-versions.json)为准。

## 哪些字节有变化

原来四份 `BOOK-LICENSE.txt` 引用了同一目录下的 `THIRD_PARTY_NOTICES.md`，后者只在资源页另供下载。[修订程序](package-companions-20261228.py)从原提交读取 ZIP，逐个复算成员的字节数和 SHA-256，向每份包添加全书的来源与修改说明，并在原清单登记一项。四份清单逐项覆盖除自身以外的文件。解压比较原有的 2,541 个内容文件，逐字节一致。合计增加 6,964 字节，包括清单和压缩开销的变化。

| 实验 | ZIP | 旧成员数 | 现成员数 | 来源说明所在目录 |
| --- | --- | ---: | ---: | --- |
| 154 | star-surface-workflow-v1.zip | 2,014 | 2,015 | 154-star-surface |
| 155 | doorway-assets-v1.zip | 80 | 81 | 根目录 |
| 155 | doorway-evaluation-v1.zip | 96 | 97 | 155-doorway-world |
| 156 | translation-source-v1.zip | 355 | 356 | 根目录 |

[来源索引](../../scripts/experiment-notices.py)检查 201 份现用包和 20 份另记的历史包。162 份现用包带有字节一致的全书许可。对应的 159 份说明与全书版一致，MiMo、神经网络、Seed-Code 三份说明写明实验自己的材料范围，保留原件并固定各自的摘要。其余 39 份现用包按原有的专门声明、文内声明或来源记录检查。索引登记文件位置和版本，第三方材料的使用条件仍要按原来源核查。未重写历史包。

## 实际从四份新版包运行了什么

[新记录](package-companions-20261228-runs.json)由[核验程序](package-companions-20261228-runs.py)和[星形曲面原有检查程序](reader-runs-20261227-star.py)取得。隔离目录里执行，OMP、MKL 与 OpenBLAS 线程数设为 1，禁用 CUDA。输入未改，运行副本用后移除。

- 星形曲面诊断配置训练 6 步，从第 3 步恢复并比对第 4 至 6 步，111 项张量和 1,464 项标量通过。评估从一个对象续到四个。中途改变分辨率被预期拒绝且未改写已有结果。四个对象均未产生表面，成功数 0。和[原实测](reader-runs-20261227-examples.json)中该项的 evidence 整体相等。
- 门洞推理资产按 ASSETS.txt 重渲染 M_dual1 一个场景，得到 29 个文件。原先四场景的 116 文件对照仍属旧记录。评估练习包用 M 的单图模式，先跑一个世界、接着执行剩余队列、再调用一次，三次均正常退出，共 77 个输出文件。仅据此确认命令可用。
- 预约翻译的 8 题手写对照有 6 条联合通过。量化推理分两次新增 4 和 12 条，16 条输出与[原实测](reader-156-157-check-20261215.json)摘要一致。11 条用完预算、5 条语法无法识别，联合通过率为 0。未做完整训练或多卡实测。

## 在本机复查

作者工作树的 VitePress 分发预演生成 560 个中文页面。6,261 个站点文件合计 769,371,708 字节，29 份独立附件合计 738,928,461 字节。[浏览器检查](package-companions-20261228-site.py)连同[实际交互](package-companions-20261228-site.js)对照每份文件的分发位置与摘要。[记录](package-companions-20261228-site.json)包含 320 与 1280 像素宽度下各 13 次查验。实际选择改名旧包、现用包和同名异内容文件。分别粘贴四对摘要、路径修订前的原摘要和一份专门说明包的摘要。两次下载的来源说明均与仓库原件一致。测试未发现页面异常、请求错误或向站外发送所选文件的请求。

在完整物化的作者工作树可运行下列检查。单独运行第一条也支持稀疏检出。生成时使用 Python 3.13.7。实跑用 PyTorch 2.9.1+cpu、NumPy 2.3.5 和 Pillow 12.3.0。

```powershell
python -B -X utf8 research/first-edition-review/package-companions-20261228.py
python -B -X utf8 scripts/experiment-notices.py
python -B -X utf8 scripts/index-tensor-files.py
python -B -X utf8 scripts/index-media-packs.py
node --test --test-concurrency=2 tests/*.test.mjs
python -B -X utf8 -m unittest discover -s publishing
```

886 项站点测试和 28 项发布工具测试通过。另复查 Lab106 的 118 成员无录音分发包和 Lab108 的样例来源。需要重跑时，在项目外新建临时目录，先用 `reader-runs-20261227-star.py`，两个位置参数都传该目录。依次用 `package-companions-20261228-runs.py`，第一个参数仍为该目录，第二个参数按顺序传 `translation`、`assets`、`evaluation`、`finish`。原始运行回执可能含临时路径引起的错误输出摘要差异，保留首次记录，勿覆盖。站点检查接收 `first-edition-rehearsal` 的构建输出目录及 Playwright CLI 脚本路径。

本次为私有作者版核查。下次独立读者版从 `b4374ed94` 接入时，应在读者自己的下载表上只更新四份 release 的长度和摘要，保留它的历史行。原表、原试验与新修订的关联见[版本回归测试](../../tests/reader-revisions.test.mjs)。接入后重验接收库和站点。未将本轮作者版发往公开站点。
