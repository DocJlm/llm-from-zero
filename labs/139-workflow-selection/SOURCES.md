# 来源与原创改编

[M2.1发布文](https://www.minimax.io/news/minimax-m21)、[M2.5发布文](https://www.minimax.io/news/minimax-m25)、[M2.7发布文](https://www.minimax.io/news/minimax-m27-en)是问题起点：上下文保留、重试条件、效率分母、代理框架改进及选择预算。固定原文、模型卡、源码差异和媒体阅读记录见完整项目research/reading/minimax-m2-followups-v1.md。本实验不冒充它们的内部框架，不复制它们的训练数据或评测分数。

`probability.py`改编本书research/minimax-m2-followups-v1/check-arithmetic.py，保留精确Fraction公式和64/1024世界参考，改为显式输出目录和紧凑终端信息。`tiny_model.py`改编本书Lab138原创普通注意力解码器，词表扩至512、上下文256，保留2层/128宽/4头/FFN512，改用常规因果批处理；没有复制MiniMax模型代码。

档案、任务、教师、格式故障、评分器、保留策略、工作流程恢复、数值与内存检查点检查均为本书原创。四种格式模板在世界级训练/开发/测试划分中复用，测试的是新世界，不是未知格式；32个缺失/冲突世界按比例分层。程序教师从可见记录推导答案，构造时答案表另存；程序控制结果绝不是LLM实测。

CPU诊断复用已安装的PyTorch2.9.1+cpu，没有新装依赖；读者可按requirements-cpu.txt与[官方历史安装说明](https://pytorch.org/get-started/previous-versions/)配置。诊断只有一个seed、一个世界八请求、最长两次更新；100步三seed训练、自由生成、选优后模型测试和GPU路线仍见training-design.md，不计已完成。脚本保存的控制层计时只是Python执行开销。

上游48模板案例与本包数据合同检查是两套证据，不能互相替代。原来源和本包文件分别保留SHA；便携包排除上游快照、依赖、模型检查点和训练环境。
