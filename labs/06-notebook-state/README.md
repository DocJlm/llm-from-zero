# 同一页代码，为什么算出两个结果

原创 Notebook 教学实验。沿用 lab04 的虚构数据和统计函数，不访问网络、不调用模型、不写入个人文件。安装依赖需要联网，安装后计算本身离线。

在本书仓库根目录，使用前面配置好的 Python 3.11+ 环境：

```shell
python -X utf8 -m pip install -r labs/06-notebook-state/requirements.txt
python -X utf8 -m jupyterlab
```

这里的 `python` 替换为你的虚拟环境解释器。浏览器中双击 `labs/06-notebook-state/practice-notebook.ipynb`。不把终端中的本地访问 token 发给他人。Notebook 使用随 JupyterLab 安装的 Python 内核；若环境有多个内核，先按教程核对 `sys.executable`。

文件中已经保存一次从新内核自上而下执行的输出，方便离线阅读。练习时先复制一份，选择菜单 `Kernel → Restart Kernel and Run All Cells…`（重启内核并运行所有单元）。最后应出现“检查通过：4条记录，28/40=0.7；改变门槛不改变答对比例”。

先观察 `correct=9` 不会自动重算此前的 `accuracy`；然后重跑添加列表元素的单元，观察长度从1变2。完成乱序实验后，再重启并运行全部。不要把乱序实验的输出当作干净运行结果提交。

配套脚本只依赖标准库，同样使用lab04读取与统计逻辑：

```shell
python -X utf8 labs/06-notebook-state/report_from_script.py
```

其summary应与Notebook的默认门槛报告逐字段一致。脚本从自身位置定位数据；Notebook支持从仓库根目录或它所在的 `labs/06-notebook-state` 目录启动内核。若把Notebook单独移到其他地方，需要同时调整数据与模块位置，文件不再自含整个项目。

维护者检查命令（会重新生成教学Notebook及其保存输出）：

```shell
python -X utf8 research/build-notebook-state.py
```

该脚本用nbformat构建/校验，nbclient在新内核完整执行，再比较标准库脚本结果，并检查故意乱序造成的NameError。HTML预览写到research目录用于展示检查，不属于学习者必须执行的步骤。它不代表所有操作系统、浏览器或任意改动后的Notebook都已经验证。
