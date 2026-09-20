# MiMo-7B 与第四编410–413局部验收

日期：2026-09-19。根代理负责。此记录覆盖七篇新正文、Lab16/17/18及一次阅读设置修复；全书和资料阅读仍未完成，没有公开发布。

## 内容与实际运行

410–413四章、24题解答、Lab16/17主代码、行为检查、README和NumPy验证器均由根代理全文审读。重新执行Lab16验证器：6个正文Python块、19组行为检查、连续6步及遗漏对照12步独立复算、6行CSV和实际磁盘恢复均通过。新增checkpoint-divergence.png/svg来自正式report的逐步最大参数差，脚本核对来源SHA与主程序SHA；无人工填曲线，不将参数差当成能力或损失。

Lab17审读发现MPS路径在计时后直接result.double()，其float64转换不适用MPS。作者修为计时区外先cpu再double，生成独立新CPU run，保留旧记录；根代理全文核读改动后，重新运行验证器，660次前向/解析梯度/SGD及CSV复算、19组行为检查、11个正文代码块和默认CLI无输出文件全部通过。新主代码SHA为2cb4af2542cf477a9b1c195a0a9d09c208b77c6df3f7374205ed45d8056d8504。CUDA/MPS均不可用，GPU部分只有静态接口审查，不宣称真机通过。正式目录为reading/torch-diagnostics-run-20260919-checksum-cpu。

MiMo-7B模型、论文、实验三篇由根代理撰写，另经两名协作者分工审校实验/原文证据和正文18题。Lab18标准库16项检查、四个独立正文Python块通过；35份来源SHA、五阶段451个参数索引键、组合统计/奖励/位置/KV分项均有独立核验。详细范围分别见reading/mimo-7b-primary.md、mimo-7b-independent-review.md、mimo-7b-docs-independent-review.md；不将协作者局部原文阅读冒充全论文阅读。根代理全文读两份审校记录，补嵌入与上下文表示的直白解释，以及Mermaid中文accTitle/accDescr。实际五权重推理没有执行。

## 构建与手机检查

三次生产构建分别15.69、15.68、15.65秒；每次60篇正文+7导航，ID/关联/先修图通过。最后一次包含阅读设置修复，20组JS检查通过。超过500kB的chunk提示仍在。预览使用4179、4180、4181；每次重建前停止旧预览，重新打开首页检查，最终手机首页749字、2张样式表、文档宽390、无错误覆盖层，截图实际查看。

首页→模型目录→MiMo模型→论文通过真实链接；410→411→412→413通过页尾真实跳转。七篇均在390×844下展开答案后检查：KaTeX错误为0，页面横向宽度为390。MiMo模型的KV公式最初387px/342px，拆成三行后超宽公式为0；论文/实验/410/411/412/413亦为0。各页KaTeX数20/18/6/60/8/31/9，模型7个details包含1个结构图源码，其余每篇6题。411参数差表改为六位小数显示，避免末位单独换行，完整精度仍在正式report。

MiMo结构图SVG实际渲染，中文标题和两路线说明存在；图宽856、容器340，键盘ArrowRight后scrollLeft=40。中途按End将整页移到底部，一张名字含diagram-final的截图实际为页尾，未据此声称看到结构图；重新定位后diagram-visible截图实际检查。资源表401px/342px，ArrowRight后scrollLeft=40，截图查看末列。图和表均有横滚范围，不把“页面不溢出”等同于内部内容无需横滚。

Ctrl+K搜索“恢复顺序也属于算法”，唯一结果真实点击进入411对应锚点。411新图打开Viewer，中文八个控制标签可用，点击放大后图宽386.09375，Escape关闭后容器宽0。PNG原图、网页图、Viewer均实际查看。手机深浅色、1280×850桌面深色均有截图；最终console/errors无输出。

## 阅读设置修复

手机工具栏换行后，原固定top:44px让弹层遮住切换按钮；它也没有Escape或点击外部收起行为。由实际操作失败和截图定位，修改Layout.vue：弹层在整个工具栏下方8px，增加外部pointerdown和Escape处理，卸载清理监听，Escape恢复按钮焦点。

最终浏览器实测：按钮底212px、弹层顶220px；同按钮再次点击能收起；Escape收起且焦点回“阅读设置”；Tab到字号滑块后ArrowRight将17改18，面板保持打开、CSS与localStorage同步；点击外部编名关闭；恢复默认再关闭。主题切换及跨页阅读不再留下意外弹层遮挡。没有用模拟DOM点击替代这些交互。

## 截图及状态

本批实际查看research/screenshots/中的mimo-and-checkpoints-home*、reading-preferences-home-final、reading-preferences-mobile-final；mimo-model-mobile、mimo-paper-mobile、mimo-lab-mobile、mimo-model-paths-mobile、mimo-model-kv-final、mimo-model-diagram-visible、mimo-model-dark-final、mimo-model-desktop-dark-final、mimo-model-table-final；torch-410/411/412/413-mobile、torch-411-search、torch-411-figure-mobile/final、torch-411-viewer、torch-411-desktop-dark-final等。

一次包含多条浏览器命令的shell超过首轮等待，最后截图尚未写出就尝试打开而失败；随后确认命令已完成，重新读取scrollLeft及截图，实际查看成功。未把缺失截图记为通过。阅读设置修复前的dark截图保留其遮挡现象，最终验收使用后缀final的对应截图。

浏览器已关闭，preview15362/14351/83457均已终止。前53篇加本批7篇，累计60篇完成逐批局部验收。这不代表整书、所有家族、所有资料或全站最终验收完成。后续V2-Flash与第五编仍独立推进。
