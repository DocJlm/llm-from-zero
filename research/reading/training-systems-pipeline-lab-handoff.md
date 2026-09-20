# Lab75 静态实现交接

2026-09-21。状态：作者静态实现和语法/身份检查完成，等待独立审查与首次运行。**没有任何实验调用或结果。** 请先备份源与本次记录，后续由 root 按已固定范围执行。

实现目录：`labs/75-pipeline-schedules/`，八文件。作者检查：`research/reading/training-systems-pipeline-lab-author-check.md`。没有新增 Lab 之外的工具脚本，没有修改先前实验、正文、冻结资料、Git 或上游源。

## 交付文件身份

以下为当前稳定实现；README 是维护说明，其身份记在此处但不绑定生成包。五 Python 文件共 585 行；HTML 源模板 198 行。行数用于读取范围，不表示运行结果。

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `scheduler.py` | 5971 | `430a97e63f9e1ff442d7f988af5d163bd4627ae415c789c1c18b663009b03f6f` |
| `checker.py` | 10425 | `e2d8c465a899a42f09b80ca9517347b5d084a78f9c5cc42a997cafafcc4a7c56` |
| `protocol.py` | 6051 | `3223caaed25a0e25af673381c49b41e57f8037217cb23badacc80d8d3c5391be` |
| `run_lab.py` | 9186 | `e96fa2985e48ea9f71cb5bb928fa1a539f0e171477e10138de77e102b9ce4416` |
| `renderer.py` | 1061 | `bf784ba28425e16d14a053a5523845a64bfe803b532248cd5730c0306e4c5c97` |
| `viewer.html` | 17777 | `5405b961d401a92585a8576f270b7f7518140e388a12d8eb2438a36a6a8a6a25` |
| `config.json` | 2408 | `e5327cad6f86782bdcc1b2907344a21cc1f73cfd9b8f9234214979de88a10620` |
| `README.md` | 7651 | `ceede5ade2b33557d8b9e9bfd207c53312a929ff30d5da63316294f749e05a7d` |

`scheduler.py` 保留 root 草稿原字节。`config.json` 保留原设计 JSON 字节，含历史 proposed 字段，README 已说明。

## 固定研究合同与本次读取

生成包绑定以下三份合同，其当前 SHA 已实核：

| 路径（均在 research/reading） | SHA-256 |
| --- | --- |
| `training-systems-pipeline-design.md` | `596abfa1b4fb0ce31be2392ebb2a671975f54b9a06ba986bb57794be638be187` |
| `training-systems-pipeline-design.json` | `e5327cad6f86782bdcc1b2907344a21cc1f73cfd9b8f9234214979de88a10620` |
| `training-systems-pipeline-reading.md` | `60afb59f3800c0057e206dde3f2901ddc2efc276f16602f8da79f4b99cd98a99` |

另完整读了独立设计审查（SHA `f63dc7df8d8f5818ba7c900b848d97c0aa9c3db3b0edeca1abd2ea76e07b3be0`）及 root-intake（SHA `c443932f5841fc1c434421951a275900c77c16ddf39e9765ab1b85c3523a5f6c`），这两份是接收背景，不另增加生成源依赖。本次读取研究笔记，不重复声称全文重读原论文。

## 首次执行合同

唯一完整执行应含四案例：均衡/阶段 1 加倍 × 先填满后排空/同步 1F1B。每图 64 个事件全部 completed 才结束；共 4 次模拟、256 个事件、0 实际模型 F/B、0 优化器/通信/随机/sleep/故障注入/独立第二次调度。检查器独立字面队列 → 全 ID → 必需前驱 → 起点最大值，以及半开区间查询，不跑第二次模拟。

驱动内保存 24 组关系检查（每图六组）与九项包检查。渲染仅调用一次，把现有四图数组嵌入 HTML 源模板。负载不均的总时长没有预填；均衡纸面值和队列峰值沿用原固定设计，不是当前已测结果。

以下是尚未执行的入口示例，需独立静态审查后再执行。目录必须全新；实际参考目录由 root 选择。

```powershell
python -B labs/75-pipeline-schedules/run_lab.py run --output labs/75-pipeline-schedules/results/reference-v1
python -B labs/75-pipeline-schedules/run_lab.py verify --result labs/75-pipeline-schedules/results/reference-v1
```

执行在任何 cwd 均通过脚本定位源码与合同，结果路径仍按传入路径解析；异地 cwd 核验应传脚本及结果绝对路径。`verify` 只读字节和已保存声明，模拟/事件生成/模型/HTML 渲染都为 0，不执行结果目录代码。README 不绑定生成身份，正常运行后可更新其结果说明而不破坏原结果来源。

成功包为 input、report、progress、timeline.html 和 manifest 共五文件。异常保留已有事件与检查；失败保存是 best effort，不承诺硬终止或磁盘故障时恢复全部内存。manifest 失败也在 driver 异常处理内，failure 标记和失败 progress 阻止把半包当成功；详见 author-check。

## 实际检查与未完成

已通过：五源 AST、字面队列与合同核对、JSON 原字节和三个合同 SHA、HTML 静态 ID 引用/无外部依赖、JS 的 Node 语法解析。调度器、checker、renderer、CLI 均没有被 import 或调用；没有生成 results、时间线、HTML 成品或浏览器页面。没有跑模型。

本批源已停止修改，待 root/独立审查指出具体问题再有限修订。尚待首次运行、保存结果独立审读、只读 verify 实际执行及浏览器键盘/悬停/移动布局验收。源备份不等于这些检查已通过。
