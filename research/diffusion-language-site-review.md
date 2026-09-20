# 911 扩散语言模型：正式页面验收

2026-09-20，root。前置全文/源码审读和新条件机制检查见 reading/diffusion-language-root-review.md。第九编911已接入，网站现151篇内容页+7导航；不代表整书完成。

两次构建30.77秒、29.77秒通过。最终139处数学，严格KaTeX和实际Markdown渲染数量一致；元数据、相关id、先修关系图通过。没有修改前端逻辑，构建仍有既有大chunk提示。

首轮4225预览390×844有8条宽公式，正式页分行并为注意力mask定义M。关闭浏览器/4225后重建，再开4226。最终手机pageWidth390，无wideMath、数学错误、裸美元符号、overlay或坏图；一张501px宽的表在342px容器里横向滚动，没有挤宽整页。6个答案通过真实summary.click打开，数目和目标一致。

实际点击搜索、输入“正确边缘”、点击唯一结果进入911的“5. 正确边缘离正确联合还差什么”锚点，搜索关闭；点上一节到910，再点下一节回911；点品牌回首页。1440×1000切换深色，139处数学无宽公式、表格/侧栏可读、pageWidth1440。浏览器errors为空。

实际查看最终手机首页、搜索落点、双向预测一节和深色桌面四张截图。没有将未查看的初始截图计作视觉审读。截图在 screenshots/review-course-09-modern-architectures-diffusion-language-models-final-mobile.png、review-diffusion-search-mobile.png、review-diffusion-formula-mobile.png、review-diffusion-desktop-dark.png。

最终正式页SHA `0bbb254817516746fb26d5a50a014b0c03b6ab73ab9ba1ebc73cbb3d1511887d`，静态记录reading/diffusion-language-static-v2.json；手机/桌面记录diffusion-language-browser-{final,desktop}.json。浏览器及4225/4226预览均关闭，端口无监听。完整新版与已审1002候选继续私有push备份；未启用Pages或公开半成品。
