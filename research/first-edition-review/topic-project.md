# 第四编结业项目与可解压的五实验包

[第 411 节](../../docs/zh-cn/course/04-neural-networks/checkpoints-and-resume.md#choose-and-resume)把九条训练、三条验证与六条留出请求接到不同命令。训练阶段不提供测试题文件也能跑完。种子、重排方式、步数、学习率、动量、模型表示、数据摘要和软件版本写入每个运行的 history.json。选择规则采用验证命中数，平分时保留最早一步。共有 59 个可训练参数。

[包内复跑](part04-project-replay.json)使用 CPython 3.12.16、NumPy 2.5.3、PyTorch 2.8.0+cpu。在临时目录解开 32 个成员，Lab12、13、15、16、17 的 23、27、27、19、19 项自检通过。三次训练分别跑 48 步、跑到 17 步、在新进程从 17 步恢复到 48 步。最终权重、动量、完整历史和保留的最佳权重相同。48 步更新的前后两条路线均选中第 11 步。另核了五种误用，含恢复时换验证标签与给评分命令传最近状态。

把选中权重、模型及特征代码、固定测试文件放到不含训练快照的另一目录，用单独的评分命令对六条请求逐条打分；再用 Python 标量算两层仿射、ReLU、交叉熵，复查每条输出。正确数为 5，多数类基线为 2。s2、s4 的关键词特征相同而标签不同，两条预测相同。[包内运行与标量复核程序](part04-project-replay.py)

[第 410 节](../../docs/zh-cn/course/04-neural-networks/validation-modes-and-regularization.md#change-neighbor)用相同的第一行配上两个不同同伴，逐行检验 BatchNorm、LayerNorm 和手工前馈残差。[第 413 节](../../docs/zh-cn/course/04-neural-networks/cpu-to-gpu.md#count-training-bytes)将同一个分类器的参数、梯度、矩状态与隐藏输出分别计字节。两种精度下的包内输出与[此前独立运行](part04-precision.json)完全相同。

普通生产输入 `17fe5bf02` 的 618 项站点测试通过。512 个目录页共 20,206 处公式，9,189 个搜索目标均可唯一定位。494 条查询的全量和按需结果相同，新增的四条都把目标排在首位。152 个现用包经本地 HTTP 取回并核摘要。[成品检查](topic-project-render.json)

宽 320 暗色、390 与 1280 亮色视口都从搜索进入滑杆练习，键盘下载实验包，并抵达第六编与第十二编相应课文。包均为 81,178 字节。三档字号下文档宽度与视口相符。390 宽逐键走过全部 48 步，对照每步批次、命中、交叉熵、累计入选步和下一批。已查看保存的第 17 步[窄屏暗色](../../output/playwright/fourth-network/topic-checkpoint-320.png)、[窄屏亮色](../../output/playwright/fourth-network/topic-checkpoint-390.png)和[桌面亮色](../../output/playwright/fourth-network/topic-checkpoint-1280.png)截图。[实走记录](topic-project-browser.json)
