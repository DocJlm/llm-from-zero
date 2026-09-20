# Lab76 专家派发静态实现交接

2026-09-21。作者静态实现完成；**0 次 Lab import、CLI、Torch、派发、矩阵或梯度执行，没有 results。** 本批停止修改，待 root 核身份与备份后再首次运行。源码接收不等同数值验收。

## 稳定文件

目录 `labs/76-expert-dispatch/`，七文件。README 不作为结果的生成源，其当前身份只在交接留存。五 Python 共725行。

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `candidate.py` | 10220 | `d5e8bf8df933eda5a135ceb6a6d0ae3367dcd8fd4d1d2e17f4010b03dae12e49` |
| `reference.py` | 2514 | `b6a9b0e636f82a8db80b381158ca559fde5a601bf0243cfedf9a0575234e37c9` |
| `checks.py` | 16053 | `8f349a05afebe9746da4a492da4f5a48daf296fa724d9931fc5f045f86bd700c` |
| `protocol.py` | 4869 | `ecd26aefae30f1b0c46fe3566c777202022cd6addbed1c193020d84088032436` |
| `run_lab.py` | 7132 | `46d362a1049678d0e7dd092c6719aeb0d591f35e0982d1bc2631997c59f66496` |
| `config.json` | 3578 | `13c3ea5ff15e4c84a02504758a8a54edbd75db4e106ffba89aa850f903678ca1` |
| `README.md` | 8860 | `9b03a3cc437b02ce578df053c0fee1ab24a16c0510d70659a2f544afcc17534c` |

作者检查在 `research/reading/training-systems-expert-parallel-lab-author-check.md`。没有额外 fixture、故障脚本、工具安装、上游改动、docs/labs旧文件变更或 Git 操作。

## 固定来源与本次读取范围

完整读取本项目以下六文件，不重新声称原论文或上游源码通读。前三文件是生成身份的三份合同，其余仅作阅读背景。

| 文件（research/reading 下同 training-systems-expert-parallel 前缀） | SHA-256 |
| --- | --- |
| `-design.md` | `edae936781b8561cab3a5fe3066f00da9080f609ed2a484a6c24d70f6609ca81` |
| `-design.json` | `13c3ea5ff15e4c84a02504758a8a54edbd75db4e106ffba89aa850f903678ca1` |
| `-notes.md` | `5fef79cb9b66779a29c666a94fc3d013df5cc5f911b7d4bcea02a6022aeb1048` |
| `-reading.md` | `7a6b8fa9bf091d628317094c2d1436c66b6f194eedec0bd626aa41a970078cd0` |
| `-design-independent-review.md` | `ab534966fc08d5a248b12edef1b4dbd7c978806fa5f0863c426803a32e21ce7f` |
| `-root-intake.md` | `6e7872926023a434cef88bf989bc126c6375e2b42107859c753a6fcaf3bfbaea` |

config 保留设计 JSON 原字节与历史 design_only 状态；README 交代实际实现阶段。固定 PyTorch 2.8.0 接口（允许包版本的构建后缀），参照张量全部显式 CPU float64；未来执行时保存完整 Python、Torch、平台与线程数信息，本文不预填环境实测。

## 方法和运行合同

唯一4token/4expert/2owner/top2输入不变，16参数、8路径，专家3空而owner1非空。候选实际两层行缓冲排列、真实inverse切块返回、token多对一SUM，B使用保存门权并保留每路径贡献。独立参照用另写P_LITERAL和完整16行输出，1次autograd；不调用候选寻址或矩阵helper。

计划仅一次参照F/B、一次候选F/B，共2F2B，1autograd、1解析B、0更新。完整33对Y8/L1/dX8/dW16，无预填结果。四方向各8条逻辑消息，remote发送按记录求和；360B只包括320B向量与一次40B门权，真实网络0。B计数与autograd/解析计数是同一反向的不同视角，不能相加。

七个检查组、shared progress的attempted/completed、-O普通guard、新目录拒覆盖、普通异常失败阶段/计数记录、源码/config+3合同身份均已实现。清单写失败也进入失败处理；不承诺硬终止或磁盘故障完全恢复，不注入新故障。只读核验不导Torch或候选/参照，不重算派发、矩阵、Y或梯度，只核保存形状/身份/复制关系/33差值与记录值。

以下入口尚未执行，须 root 源码审查和备份后使用全新目录：

```powershell
python -B labs/76-expert-dispatch/run_lab.py run --output labs/76-expert-dispatch/results/reference-v1
python -B labs/76-expert-dispatch/run_lab.py verify --result labs/76-expert-dispatch/results/reference-v1
```

异地cwd时使用脚本与结果绝对路径；代码从自身位置找配置/三合同，不从报告目录import任何源码。成功包为input/report/progress/manifest四文件，report与最终progress同字节。README可单独更新实际结果状态而不改生成身份。

## 已做与未做

已做：全五源 AST、独立P与字面布局/组名对JSON、配置原字节、三合同SHA、所有源码字节身份与静态导入边界核对。未做：任何Lab函数/CLI执行、Torch import、派发、Y/L/梯度计算、故障注入、真实通信或性能测试。无 results/pycache。

尚待首次固定执行与保存结果独立审读、异地cwd只读验证。若静态检查后仍有运行错误，保留首包和已发生预算，不能覆盖失败、改seed/输入或多做一次计算来伪装首次成功。
