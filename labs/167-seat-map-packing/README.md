# Lab167　两张座位图怎样排进一段对话

![两行四列的 A 图](inputs/A.png)　![四行两列的 B 图](inputs/B.png)

黄色是空位，蓝色是已占。第一张图第一行有几个空位？把两张图的位置交换，再答一次。你刚才数过的两张图都占八个图块，写进对话时却分别需要十个和十二个位置。[原图逐格答案与手算](CONTRACT.md)

用 Python 3.10 或以上和 Pillow 运行。在这个文件所在目录运行以下命令。

~~~sh
python -B run.py
python -B run.py --order BA --first-error
python -B run.py --repaint-b
python -B run.py --window 31
python -B check.py
~~~

第一条会逐格读取两份 PNG，打印图块、换行、图像结束和文字位置。每一项在 `sequence` 中的位置，从零开始数，就是它在输入序列中的位置。找到最后一个 ID 13，检查后面还有几个文字位置。`reserved_output` 给回答预留四个位置，`required` 把它也算进窗口。将上限从 32 改成 31，仍会看到输入账本，后面的读数会被拒绝。

第二条把 B 放在前面，并故意让第一轮把一个空位多报成两个。`second_from_reference` 用正确历史再加 A 的四个空位，得到 5。`second_from_own` 用刚刚说出的 2 加 4，得到 6。这两个值来自明示的计数程序。替换语言模型时，必须保存它实际说出的第一轮，才能测到连续对话中的误差。

第三条只在内存里将 B 填成全蓝。`A` 的像素没有变。观察结果里的 `per_image_means` 和 `unmasked_means`，按 `owners` 找属于 A 的位置。分图平均仍是 0.5，全局平均变成 0.25。两张原图恰好有一样多的空位，少做这次干预就看不出跨图混合。

[固定结果](reference.json)列出两种顺序、三个窗口、两种 B 状态和两种历史注错条件，共 24 组。16 组可执行，8 组在窗口检查处拒绝。最后一条命令还逐位置比对图块标记、坐标、掩码读数和历史答案。[CPU 至多 GPU 的模型实验设计](DESIGN.md) · [来源和运行范围](SOURCES.md)
