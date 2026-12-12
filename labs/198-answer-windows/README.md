# Lab198　滑窗、答案端点与位置捷径

一张卡有五个柜名，各有一个由两个词元组成的码。训练时若总把正确柜名摆在第三行，怎样区分模型学会了查柜名，还是总圈第三行？数据、最终检查点选择和比较条件写在 [plan.json](plan.json)。

在读者包解压后能看到 `labs` 和 `observed` 的目录打开终端。以下只需要 Python 3.10 或更新版本的标准库。

~~~text
python -X utf8 labs/198-answer-windows/span_windows.py
python -X utf8 labs/198-answer-windows/span_windows.py --stride 5
python -X utf8 labs/198-answer-windows/check_cards.py
~~~

窗口与标注采用从零计的半开区间，取件卡模型的预测用包含终点的一对位置。`check_cards.py --json` 输出窗口枚举检查数、逐行分母、合法端点对及五问全部答对的卡数。完整训练记录保存在包内 `observed` 目录。六组各更新 400 步，留出 100 张卡，每张卡按两种协议各问五次。两种协议的结果各自计分。

自行训练时，程序会先给初始权重做字节摘要。这里用到 NumPy。下列命令适用于 64 位 Python 3.13 的独立 CPU 环境。只读保存的结果不需要安装。

~~~sh
python -m pip install numpy==2.3.5
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -c "import torch, numpy; print(torch.arange(3).numpy())"
~~~

最后一行应打印 `[0 1 2]`。训练时指定一个新目录。

~~~text
python -X utf8 labs/198-answer-windows/train_cards.py --seed 11 --layout center --out my-center-11
~~~

将布局换成 `rotate` 可以运行配对条件，另外两个预定种子为 29、47。整数输入、卡片、程序、分数和小模型状态均为本书原创。另附的 HW7 复核工具只在明确指定 `--fetch` 时获取课程原件及分词器文件。教学数据和第三方权重未打包。

25 张卡分成 13 张和 12 张后，还可以用 `python labs/198-answer-windows/check_batch_weights.py` 在 CPU 比较两种梯度合并方法。[分片、资源和恢复设计](RESOURCE_AND_RECOVERY.md)
