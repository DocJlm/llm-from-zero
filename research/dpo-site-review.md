# 1007 DPO 网站验收

2026-09-20，正式页 `docs/zh-cn/course/10-finetuning/direct-preference-optimization.md`，SHA `5f2b570345ccae1d02eb57be09dd447a079083ed14dc1dc4465ee73196f598c3`。作者修订稿SHA 4dbed198…保持不变。

整合核验8修订项、原38项及编辑4产物18输入后接入。静态v1/v2均保留：113处数学严格KaTeX与实际Markdown渲染数量相同，六题details配对、正文1条内部链接及frontmatter三条先修链接、related与先修DAG通过。作者的“三代码四内链”统计包含先修，静态helper的localLinks只计正文，两者口径已分清。

全站158内容+7导航。首次构建27.57秒；4234预览390×844实际发现5条长公式，内容宽372/347/365/399/376，容器342或答案内304。保留五处内容，用aligned/gathered分行，关闭浏览器与旧预览后重构27.15秒。4235最终手机pageWidth=390，113数学，无wideMath、KaTeX错误、裸美元符、坏图、overlay。真实summary点击打开6个答案。5表容器342，前三表401内容保留水平滚动。

实际搜索“三对加一对”返回唯一练习5，点击到该章锚点；搜索窗口关闭。页尾从DPO到偏好奖励模型、返回DPO、到模型专题，品牌链接回到仓库base首页，均正确。未来1008并站后pager会随目录改变，本次只验证目前已有的目标。

1440×1000实际点击深色开关，页宽1440、113数学、6答案、5表688宽、无溢出；browser errors为空。root查看4张最终截图：手机开篇、手机搜索、深色桌面Gibbs/BT→DPO推导、深色手机标量代码。宽度变更保持滚动像素位置，所以手机深色截图为上一节代码，未冒称它截到了DPO公式。JSON在dpo-browser-pass1/final/desktop；截图在research/screenshots。浏览器与4235预览均已关闭。

未把本章声称为新交互组件或整站全面最终验收；未公开仓库或启用Pages。
