# 安装与使用课程学习助手

默认模式会从包内课程材料中选出原文。它不需要API密钥、模型服务或GPU。选择“本地模型生成”需要另行配置本地服务；生成结果仍需要核对材料与语义。

## 用发行包开始

准备Python 3.12或更新版本。把取得的 `llm_study_assistant-0.1.0.dev1-py3-none-any.whl` 放到当前目录，在PowerShell运行：

```powershell
python -m venv .reader-env
.\.reader-env\Scripts\python.exe -m pip install .\llm_study_assistant-0.1.0.dev1-py3-none-any.whl
.\.reader-env\Scripts\llm-study.exe doctor --workspace .\my-study --json
.\.reader-env\Scripts\llm-study.exe init --workspace .\my-study
.\.reader-env\Scripts\llm-study.exe serve --workspace .\my-study
```

`doctor`检查程序、资料和工作库；它不会调用模型。新目录尚未初始化时可以显示程序ready、workspace_present=false。`init`创建工作库；已有工作库不要再执行它，否则会报告workspace_exists，不会覆盖旧资料。

打开启动终端给出的本地地址，把同一终端中的本次令牌粘贴到连接框。建立或选择任务，写问题，查看选入的原文，再填写标题和自己的注释保存。页面显示“已提交”后，可通过回执中的笔记ID重新打开。保存结果没有确认时保留原操作ID，查询原回执，不要更换ID自动重写。

刷新页面会清除页面中的连接令牌；重新启动服务还会生成新令牌。断开页面连接不会结束后台服务；在启动终端按Ctrl+C才会关闭它。另一终端可只读查看同一工作库；导入资料、修改权限或模型配置等写命令需要先关闭正在持写锁的服务。

## 用命令行完成一次摘录

已有工作库时，在服务关闭后运行：

```powershell
.\.reader-env\Scripts\llm-study.exe task create --workspace .\my-study --task-id first-reading --title '第一次课程阅读'
.\.reader-env\Scripts\llm-study.exe ask --workspace .\my-study --task first-reading --query '为什么保存提示丢失时先查询原回执？'
.\.reader-env\Scripts\llm-study.exe history --workspace .\my-study --task first-reading --json
```

这时得到的是草稿，尚未保存笔记。运行 `serve` 后可以在同一任务的历史中打开这次尝试并保存。`ask --generate`才会请求已配置的模型；普通问题不会到作者回归题包里查找预写答案。显式`replay`属于教学用固定响应重放。

## 从源码分发重建

解开sdist后进入含有pyproject.toml的目录。源码重建还需要Node/npm；本项目锁定的前端依赖在ui/package-lock.json。构建器会在新的暂存目录执行ui自己的npm ci/build，再从sdist生成wheel，并检查归档成员：

```powershell
python -m venv .build-env
.\.build-env\Scripts\python.exe -m pip install build==1.6.1
.\.build-env\Scripts\python.exe -X utf8 scripts\build_release.py --out results\local-build
```

输出目录必须是尚不存在的新目录，避免把旧结果覆盖成一次新的成功。随后将该目录中的wheel按前面的步骤安装到读者环境。普通wheel运行不需要Node。

## 遇到失败时看哪里

- `package_integrity`：包内文件缺失或与发行清单不符。保留现有工作库，重新安装完整包；程序不会回到源码目录补齐。
- 页面持续显示“学习区尚未就绪”：网页文件没有成功加载。查看启动终端，核对包是否完整，然后刷新；这个提示不表示已经接收问题或保存笔记。
- `workspace_busy`：另一个写者仍在运行。关闭自己启动的服务或写命令后再试，不删除锁文件来绕开互斥。
- “历史资料版本”或“内容已隐藏”：当前资料版本/权限发生变化。旧结果不能直接作为当前资料保存；按当前允许范围重新查询。
- 生成请求已提交后失败或取消：查看实际阶段、已有原件及终态。本地进程结束不能证明服务器计算已经结束。

完整 CLI 参数见 CLI.md，对象形状见包内 schemas/app.schema.json。历次产品检查见 PRODUCT-CHECKS.md，模型与 CPU 至多 GPU 的实验安排见 MODEL-DESIGN.md。

## 输入框为什么显示码点数

问句最多 1024 个 Unicode 码点，任务名和笔记标题各 160 个，注释、每条主张的审核理由或没有主张时的审核说明各 2000 个。任务名和标题沿用去除首尾空白后的值。一个 🙂 占一个码点，字母 e 加上组合重音占两个，即使看起来和 é 一样。这些数字不代表模型的 token 数。

超限时页面保留输入，显示超出的码点数。缩短到上限内再提交。以前的开发包可能在输入时提前截短部分 emoji，安装新版不能恢复当时未传给程序的文字。
