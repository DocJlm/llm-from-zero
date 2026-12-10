# 能打开一条链接以后，还要核对哪几个字段

小程序示例用贪吃蛇演示从四个按钮改成摇杆。中英文约定相同：松手后沿最后方向继续移动。上传界面显示版本号、备注和时间，能够确认平台收到了哪一版。体验成员是否能打开、是否已经通过审核、普通用户能否搜索到，则是后续的不同观察。中文稿另外提出两种手机尺寸及前后台切换，并说明截图中的教育类目不适合作为游戏申报依据。英文 470 行已完整阅读，考虑到任务、主要操作与验收对象相同，保留为版本映射。其他八份按选段核对。[英文原文](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/en/stage-3/cross-platform/wechat-miniprogram/index.md) · [对应简中稿](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/zh-cn/stage-3/cross-platform/wechat-miniprogram/index.md)

个人主页的九份对应稿各有 36 个标题，层级与简中原文相同。21 个围栏按顺序对应，无标签与 text 归一后标签相同。53 个图片引用的文件名与次序也相同。另逐份查看两张示例文献卡的题名、日期和链接。此处只核图片引用，未做图像内容对比，也没有把九份稿计为独立通读。[逐份台账](easy-vibe-publication-records-20261210.jsonl) · [结构比较与登记记录](easy-vibe-publication-records-20261210.json)

## 期刊页和示例卡片给出了不同日期

2019 年的示例卡给出简短英文题名，日期填为 10 月 16 日。沿链接查看期刊页的书目信息，正式标题还包含 *With Thousands of Channels*，收稿、接受和发表均有独立记录。接受是 10 月 14 日，发表是 10 月 31 日。Crossref 的在线发表日期与 Europe PMC 的首次发表日期也都是 10 月 31 日。模板若把 16 日作为站内排序日期，可以这样定义；若标为论文发表日期，就应使用出版记录。[教程示例](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/en/stage-3/personal-brand/personal-website-blog/index.md#L516-L524) · [期刊页](https://www.jmir.org/2019/10/e16194/) · [期刊引用导出](https://www.jmir.org/article/export/bib/jmir_v21i10e16194)

2017 年的另一条示例写到 6 月 1 日。所核 Crossref 印刷发表字段只有 2017 年 6 月。它能支持年月，本次材料不足以独立认定具体哪一天。做大模型论文带读时同理：首次预印本、作者新修订、会议收录、网页录入可以发生在不同日期。先约定读者面前显示的是哪件事，再填能核实的精度。[Crossref 记录](https://api.crossref.org/works/10.1089%2Fspace.2017.29009.emu)

实际核查只到书目元数据。两份 Crossref 原始记录和 Europe PMC 索引记录有[字节数及 SHA-256](../manifests/academic-page-metadata-20261210.json)，期刊页及引用导出通过在线页面对照。没有通读这两篇论文、注册平台账号、提交审核或发布站点。[离线复查](easy-vibe-publication-records-20261210.py)
