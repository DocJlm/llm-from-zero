# 1003 SFT 网站验收

2026-09-20，原作者稿 SHA `a462167d356a6ab36fce9b3d2576c0ab520127f3d5ff57a1182f448e4127329d`；正式页 SHA `2ac663dba9f8c443cc4c0b55532b1ad2fd4aa9b6f0f438746aa54fa2b341aa5d`。仅三条公式用 gathered/aligned 分行，作者冻结文件保持原样。

`integrate-small-sft.py` 实核 96 产物/31 继承来源后接入1003。静态 v1/v2 记录分别保留；39个公式严格 KaTeX 与实际 Markdown 渲染一致，6题折叠结构、先修 DAG、相关内容与3正文内部链接通过。全站目录157内容+7导航。

首次 `npm run build` 29.10秒；4232预览的390×844检查发现三条公式宽423/408/351px，分别超过所在342/304px容器。正式副本分行后关闭浏览器与预览，重新构建27.30秒，在新4233预览核最终结果：pageWidth=viewport=390，39公式，无wideMath/KaTeX错误/裸美元符/坏图/遮挡，实际summary点击打开6个解答。10表都限制在342px容器内，较宽内容保留水平滚动。没有为隐藏缺陷删公式或结果列。

实际点击搜索“同样240步”，唯一结果为本章练习4，点击到正确锚点并关闭搜索框。通过页尾按钮从SFT到LoRA、返回SFT、到对话模板、返回SFT，均正确。品牌链接回到 `/llm-from-zero/`。1440×1000实际点击深色开关，10表宽688，39公式与6答案检查通过；browser errors空。

root实际查看4张最终截图：手机开篇、全文搜索、深色桌面的内容/EOT分项及坏输出、深色手机的扩词表概率公式。首轮与最终JSON分别为 `small-sft-browser-pass1.json`、`small-sft-browser-final.json`，桌面为 `small-sft-browser-desktop.json`；截图在 `research/screenshots/`。浏览器与4233预览已关闭。未声称本章有新交互模型组件或完成全书验收。
