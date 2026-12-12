# 九档投影的读者复查

网页输入 `d4bfe4f34`。普通版和本地分包各核 550 页、13,002 处本地正文链接。619 项测试通过，680 条搜索查询的命中集合一致，其中 680 条的前 16 名次序完全一致。 两版新带读的 28 处公式、实验的 4 处公式逐项对比了生成的 TeX 标注，未见 KaTeX 错误。体积较大的客户端分块仍有构建提示。[测试](latent-index-test.json) · [普通构建](latent-index-build.json) · [本地分包](latent-index-stage.json) · [搜索查询](latent-index-search.json)

## 从题名到程序

原论文第 396 页的计数由文档逐列录入。另按附录第 405 页逐行读表，逐项比对。用 CPU 上的双精度 SVD 保存完整因子与九档分数，再用词空间 Gram 矩阵的特征分解独立求轴，直接在投影回十二维的向量上重算余弦。81 个分数的最大绝对差为 3.28e-15。按 5、4 和 3、2、2、2 划分文档，逆序收集，在九档维数上均还原出相同分数。18 次均为 CPU 顺序计算，多设备通信与资源规划见[实验说明](../../labs/199-latent-index/README.md)。[原文与动画读表记录](../reading/lsa-example-20261212.md) · [原件身份与观察范围](../manifests/lsi-originals-20261212.json) · [原始因子](../../labs/199-latent-index/observed.json)

从两版本地预览的词法检索课进入带读，用回车展开附录核对，跳转至实验。在 320、390、1280 像素三档宽度分别操作九档维数，检查每个文档编号、重合词数、余弦显示、入选状态及误差。另将门槛从 0.90 改成 0.95，随后复位。通过 BGE 和向量课返回实验。六次浏览器下载逐字节相同。320 像素下另查看普通版截图，控件和九行分数在 272 像素内容区内显示。[操作脚本](latent-index-reader.js)

两版各取一次窄屏实存的 ZIP，在新目录解压。没有第三方包的 Python 3.12.16 用标准库核四个设置，再用 NumPy 1.26.4 从计数重算，得到与包内逐字节一致的因子 JSON。向同名目标再次写入时原件得到保留。复制后改变一项余弦，复算器检出错误。[打包](latent-index-pack.py) · [复算程序](latent-index-replay.py) · [实测与负例](latent-index-replay.json)

## 本轮交付范围

180 个课程起点经正文、先修或相关阅读可到达 103 个家族、147 篇带读、112 篇实验和一个资源页。四类共 542 页有手写折叠内容。核对 373 对页面与程序，对应 366 个源码文件。普通站下载 190 个 ZIP，包内核 809 处相对文件引用。分包保留 161 个现用 ZIP，另 29 件由本地服务接管预演附件请求，仍需实测正式发布后的匿名访问。[阅读路径](latent-index-routes.json) · [折叠内容](latent-index-entries.json) · [源码对应](latent-index-programs.json) · [下载清单](latent-index-downloads.json) · [附件](latent-index-release.json) · [资源](latent-index-assets.json) · [总表](latent-index-verified.json)

两套历史集合的扩展核查单独记录于[MED 与 CISI](../reading/lsi-collections-20261212.md)。原始集合只放在本地上游缓存。九篇题名的离线练习以表 2 的计数为输入。
