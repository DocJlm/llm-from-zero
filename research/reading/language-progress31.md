# 语言与训练资料：第31批交接

固定提交未变。仅研究目录写入；未运行上游教学脚本、GPU训练或发布。

- 31a：Assignment1_Basics.pdf，50页文字及50页图全部读完，记录分词、Attention维度、MFU单位、采样/数据边界和checkpoint条件。
- 31b：Systems英文PDF，37页文字及37页图全部读完，记录CUDA计时、Triton指针/shape、在线softmax、DDP与分片的实现边界。
- 31c：Systems中译PDF，37页文字及37页图全部对照读完；按英文译本duplicate记录。API被翻译、算法排版破损、同步次序倒置等均已核查原图。
- 31d：alignment README.pdf的85页可提取内容、229个单元已检查；9页渲染图核查。中文缺字，不能声称读到PDF丢失文字，完整中文以此前已读Notebook为准。229单元ASCII序列228相同，Cell190数据标签反转；按duplicate映射，差异单列。图片只显示HTML文本，不能补齐曲线图缺口。

累计唯一台账路径1557：909 full_text_read、377 duplicate、270 non_tutorial、1 partial。该数含早期清单之外历史路径；不要直接除以当前机械清单。当前DIY171项：136正文、14重复、21维护，无未登记PDF。

下一步：base-llm测试版PDF仍仅前4页，继续真实逐页阅读与已读Markdown比较。其余仓库的图像、图表、外链读取边界没有因为正文状态而自动关闭。全文记录用于教学观察和技术核查，本书目录独立按大模型知识依赖组织。
