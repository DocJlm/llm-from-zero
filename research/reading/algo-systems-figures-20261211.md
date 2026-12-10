# 图册写着占位，同一提交里有哪些图？

回到 llm-algo-leetcode 固定提交，分别核对原始 Markdown、网站镜像 Markdown 和实际文件树。通信并行的入口嵌入两张图，图册嵌入总图，同时写有六个“尚未生成”；同目录里实际有八个不同的 SVG。反向传播图册保留七个占位，网站资产目录却有七张图，注意力实现对比图还在另一个路径存有完全相同的 Git blob。算子优化入口嵌入四张，图册嵌入八张。按内容去重，共 23 张。逐文件校验 Git blob 后，在禁用外部请求的浏览器中按原始尺寸渲染并逐张查看。笔记把“页面嵌入”“文件存在”“实际看过”分别登记。[通信八图](algo-parallel-figures-20261211.json) · [其余十五图及路径映射](algo-operator-backprop-20261211.json)

**反传图中的箭头怎样读。** 注意力图把输入梯度从左往右排列。若输出为 $O=PV$ 且上游给出 $dO$，则 $dV=P^\top dO$ 与 $dP=dO\,V^\top$ 是两个分支。再从 $dP$ 走过 softmax，得到 $dS$ 后分别求 $dQ,dK$。用两个查询、三个可选来源和一个遮挡位置在 CPU 复算，分别核对 $Q,K,V$ 的 16 个坐标；两组输入的中心差分与自动微分最大绝对差都小于 $2\times10^{-11}$。把所有 $V$ 行换成同一个向量，$dQ$ 和 $dK$ 归零，而 $dV$ 与原来的非零数组逐项相同。这样能检验两条支路的意义。[程序](algo-attention-branches-20261211.py) · [逐数组结果](algo-attention-branches-20261211.json)

**算子图里什么才算证据。** 融合图把中间结果从全局内存写出、再被下游读取的两次访问标出，同时要求检查寄存器、共享内存和占用率。调优图又把编译、缓存、kernel 时间与 workload 分开。因此讲义中的“减少写回”可作为待测假设；以上 CPU 导数实验只核数学正确性。算子图中的 benchmark 流程没有提供 GPU 加速倍数，本站也未从图中估算。[算子优化图册原页](https://github.com/datawhalechina/llm-algo-leetcode/blob/518cc451c51a1e86d6e17f304147135d2a8cb379/topic_discussion/operator_optimization/07_visual_assets.md)

本批新增 23 个配图阅读记录，未新增教程全文路径。逐图记录包含具体观察、源地址、blob、字节数、渲染尺寸和散列；教程图与浏览器截图均留在忽略目录。程序可从固定 manifest 重新取回原 SVG，也可校验已下载的同一批输入。[取件和离线渲染程序](algo-figure-sources-20261211.py)
