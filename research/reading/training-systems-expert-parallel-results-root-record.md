# Lab76 唯一固定执行与原结果

2026-09-21，root。七实现文件与独立源码接收、三份课程候选先私有push到 `8cd7fe8`，随后唯一执行：`.venv/Scripts/python.exe -B -X utf8 labs/76-expert-dispatch/run_lab.py run --output labs/76-expert-dispatch/results/reference-v1`，退出0。没有改输入、预期、容差或重跑。

UTC开始2026-09-20 17:42:02.032035，结束17:42:04.541324；本地为9月21日。时间戳仅记录制作执行，不是benchmark。CPU float64参照/标准库候选各1F1B，共2F2B，1次autograd、1次解析B，0更新/RNG/router/TopK/FD/特殊函数/真实通信/性能调用。参照16个token-expert行，候选8条路径；不是同等工作量速度比较。

7组检查明细为30、494、6、24、67、72、5，共698条。全部33对Y8/L1/dX8/dW16通过原容差，已存最大绝对差0。原报告保留所有中间数组与逐对值，没有只留最大误差。

保存Y为 `[[1.25,3.25],[0,4.5],[0,-4],[0,2.5]]`，L=2；dX为 `[[-2.5,.25],[1.5,2],[-2.25,1.75],[1,4.5]]`。完整dW见原报告，expert3为真实参照tensor的2×2零梯度。这里只读取结果，不重新求导。32条四向逻辑消息记录得到远端向量320 B、首次门权40 B，总360 B；真实网络0，不含metadata/协议等排除项。

随后唯一从 `C:/Users/___________` 用解释器/脚本/结果绝对路径执行 `verify`，退出0。它核来源、已存shape/ID/复制关系及33差值，0新F/B/派发/矩阵/Torch、0写文件；未再执行模型。

| 原文件 | 字节 | SHA256 |
|---|---:|---|
| input.json | 3578 | 13c3ea5ff15e4c84a02504758a8a54edbd75db4e106ffba89aa850f903678ca1 |
| manifest.json | 1976 | f011430444c583aebbcdafb17df7f21a08cc70687c939385056eaf56f9c37e6f |
| report.json / progress.json（各） | 180512 | 5178c698caf7d6bfb9279b2ae94919b90fcd64ad0abdc823447dc4a08a574d9f |

原包只读保留。当前结论只覆盖固定线性专家/给定路由/两逻辑owner；不证明router、非线性专家、空owner/零split或实际EP后端。结果独立审读、正文整合与网站验收另记；全书goal保持进行中。
