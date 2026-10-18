# 1616六份题解与六个机制交互

父提交`4970763538973de3ae9c05cbec13b70872233055`，79322b确认起始洁净，续接第1—8节与完整B/C/D设计。上轮及本轮均progress，Goal active。本批未新增论文/Datawhale通读、模型训练/GPU、子代理或公开发布。

## 交付范围与前置依据

候选第9节加入六份完整推导：四帧联合/边缘、噪声与媒体两时间、注意力/mask、原SAT压缩/patch/首块、Gaussian条件/续接、评价/梯度/内存分母。dec5a1完整读回题1—3，13af0c完整读回题4—6；核对p退化、4fps/8fps跨度、两张得分数组不等峰值、错误首块规则34帧、135/481与2160/13321、62位置、17/8梯度与96请求假设计数。没有把题中假定的60次成功写入C未运行计划。

[预先规格](multimodal-video-interactions-spec-v1.md)先于计算/浏览器执行。采用frontend-design与Playwright技能，沿用现有字体、绿/橙色、表格和原生控件；Vue3.5.29的computed/useId依据官方[Composition API](https://vuejs.org/api/composition-api-helpers)与[响应式核心](https://vuejs.org/api/reactivity-core.html)经Context7核对。框架文档查询不增加本书论文或Datawhale阅读信用。首次rg对Windows显式glob路径失败，40dd4d改为对目录用-g定位，不是工作阻塞。

交互实现：

- [VideoGenerationLab.vue](../../docs/.vitepress/theme/components/VideoGenerationLab.vue)：joint、clocks、cost、latent、condition、denominator六模式；useId关联label，原生slider/select/checkbox，复位、复制与手动回退、完整来源记录。
- [纯计算模块](../../docs/.vitepress/theme/utils/video-generation.mjs)：有限枚举/矩阵与形状算式，无网络、随机模型或媒体生成。
- [锚点与来源身份](../../docs/.vitepress/theme/data/video-generation-examples.json)：读取已存A/C4/E/B资料的身份，保留原实验边界；没有重跑原实验。

六组件分别插入1.3后、1.7后、2.6后、5.7后、6.11后、7.13后。condition明确是z=(0,0)的二维练习5，与正文5.6的三维R例参数不同，不冒充同一个结果。去掉六个组件插入标签后，父提交第1—8节146646正文bytes原样；原段落没有被交互替代。主站theme/index.js尚未注册组件，正式1616也未创建，留给全章审校后的正式接入。

## 计算、编译与题解静态

60a948的[七组计算/编译检查](../video-generation-interaction-calculations-v1.json)全部通过：p端点/边缘不变、两个噪声状态和时间、协方差、mask边界、潜形状/CFG、条件均值双推导、空分母/输入拒绝/JSON、Vue脚本及模板编译。对照A预先expected与独立恒等式，不把下载或执行既有报告计新实验证据。

题解与组件插入后91bad1静态v1通过；最终只更新候选的制作状态文案，0c6f25静态v2通过。当前候选173292B，SHA `90049a944e2b75935461a78eb054829b04fc812587c4fd222b3094bfdbdf3d2c`；第1—8节108小节+六题共114个三级标题，534公式/129显示公式、7表、43来源，六个details与六个组件标签。全章整合审校仍待续，不能把本批六题复读写成整章全文复读。

## 实际浏览器功能

本地fixture由[创建器](../create-video-generation-preview-v1.py)写入tmp/video-generation-preview，源文本与SHA存[本地页清单](../video-generation-local-preview-v1.json)。它只用于私有本地测试，不是正式页面或部署。f86424启动session40218，3fbfbf确认127.0.0.1:5184可用；e1964c开启隔离Playwright会话video-generation1616、PID33572。npx可用，沿用固定@playwright/cli0.1.22，不使用@playwright/test。

13043d保存实际快照后按已观察控件操作。[functional-v1](../../output/playwright/video-generation1616/functional-v1.json)在ffe86f通过：六默认记录、45个ID唯一且0无label输入、键盘端点、共享/独立轨迹、fps与噪声分开、mask0图片、I2V/CFG/错误34帧、负相关与detach、两种汇总、空颜色/空返回分母与依赖控件夹紧、实际clipboard复制、模拟拒绝写入后的手动回退。六题均实际展开，98个KaTeX表达式、0渲染错误；reload后的pageerror为0。

模拟拒绝clipboard仅是对本页navigator.clipboard.writeText的临时替代，测试后恢复，不是实际系统权限更改失败；正常复制路径真实写入并读回了本项目记录，没有读取用户先前剪贴板内容。

## 首轮视觉失败、截图方法与限定修正

[visual-v1](../../output/playwright/video-generation1616/visual-v1.json)在5772c1最终passed=false，原件保留。其前面的1440/390/320宽度、明暗主题五组布局结果均无页面/组件横溢出，button/select均至少44px；失败只在最后把程序化focus直接当作键盘focus-visible来断言。

78bf88的[keyboard-focus-recheck](../../output/playwright/video-generation1616/keyboard-focus-recheck-v1.json)按真实ArrowRight与Tab复核：之前active=true但focusVisible=false、outline none；键盘后focusVisible=true且2px solid，数值从.5到.55，Tab到复制按钮也有可见焦点。该失败属于检查方式，未修改组件焦点CSS，未重跑此前功能组。

初版长元素截图把固定导航画在截图中间。实际看过其中三张后改为[content-capture](../../output/playwright/video-generation1616/content-capture-v1.json)：将视口高度增大到组件高度+200，卡片置于导航下120px再截图，不隐藏导航或修改CSS。1440/390/320的真实短视口布局检查仍保留；这些长图用于查看全部组件内容，不能冒称一屏手机能容纳整张长图。

15张content长图已逐张实际查看：六桌面浅色、六手机浅色、桌面暗色condition、手机暗色latent、320暗色denominator。标题/数值/控件可读，手机宽表在自身滚动，不撑宽页面。初版18张原截图中没有全部通读图像信用，仅3张曾用于发现导航叠加。

随后仅作两行用户界面改动：复位无论数值是否变化都清除复制反馈；footer加“宽表可横向滚动”。[UI差异检查](../video-generation-ui-fix-v1.json)证明反向去掉这两处可逐字节重建60a948时的组件SHA；纯计算模块与数据完全未变，再编译新组件通过。

fd7c71的[ui-fix-recheck](../../output/playwright/video-generation1616/ui-fix-recheck-v1.json)仅验证受影响路径：默认值未变时复制→复位反馈清空；三宽度下六卡无溢出且有滚动提示；实际键盘ArrowRight使表格scrollLeft>0且保持焦点。新增final-mobile-light-cost和final-narrow-dark-denominator两图已实际查看，前者保留键盘横向滚动后的焦点/位置，不把截断的表格列当页面裁切。没有为两行改动重复跑旧模型或全部交互数值检查。

最终组件23584B/SHA `f3fe407a1781a9d27dabaa3f0d79c862d94ec9d06c9d012dc477bd8a1d50a7fe`；原组件23545B/SHA `7f5f401088258cefa4536ed0203ce51b376b1031d0bb137a86713485c67bbb01`仍由首轮报告绑定。

## 健康检查与清理

最终console返回Errors0/Warnings0。技能参考中的`network`命令在固定CLI0.1.22不存在，首次退出1已保存；327166读取已安装CLI帮助后改用`requests`，2becf3退出0。默认requests省略387个静态请求，因此此结果仅证明命令修正成功，不宣称所有静态资产HTTP状态已逐项审计。正式构建/全站浏览器验收在后续进行。

2becf3关闭隔离浏览器；d5269f对自建预览session40218发Ctrl-C，退出1是有意停止，非构建失败。2ea09c明确核验5184无监听、PID33572不存在，[清理记录](../../output/playwright/video-generation1616/cleanup-v1.json)已保存；无活会话待poll。

下一步全章作者整合审校，然后注册组件、建立正式1616与Lab112阅读入口/导航/课程来源，进行正式构建及搜索/书签/进度/移动端必要验收。当前正式仍240内容+7导航，无本批全站build或公开部署。统一理解生成、综合项目/收束、第17编、家族/原文/Datawhale与首版最终公开范围全部保持，Goal active。
