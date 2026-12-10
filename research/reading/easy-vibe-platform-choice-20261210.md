# 能找到教程入口，为什么还会跳错小节

固定选型稿的末尾有八张后续教程卡片，开头另有两个页内跳转。英语和另外八个语言目录中，每张卡片的目标都能在同一版本的文件清单里找到，共 72 个路径。页内跳转还需与标题的实际 ID 对照。[固定选型教程](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/en/stage-3/cross-platform/choose-platform/index.md)

本次用上游锁定且本地已安装的 VitePress 2.0.0-alpha.16，以默认配置渲染每篇第 6、160、461 行，取出开头的两条链接及对应两个标题的 ID，比较解码后的片段。18 个目标中 11 个相符。法语与繁中共四个跳转仍用英文标题；越语两处有拼写差别，阿语第二节少了一个词尾变音符号。德、英、西、日、韩两个目标都吻合。这个结果覆盖选段，没有启动上游站点或修改其文件。[逐项渲染结果](easy-vibe-platform-choice-20261210-anchors.json) · [复查脚本](easy-vibe-platform-choice-20261210.mjs)

这篇选型课中，电子记账、持续跑步记录、课程交付和电脑协作需要的操作各不相同。教材若让读者比较两个实现，先写清“课件缓存可否再次打开”“回答是否需要在线服务”“有多少源文件真正共享”等可观察条件。文中三分之一开发成本和约 80% 代码复用，没有给出可复算的项目账。[已核的离线读取对照](easy-vibe-browser-editions-20261210.md)

## 点击数、动画和安装包

Android 英文课里，一次点击创建一个独立的上浮文字。设两次连续点击使累计次数从 0 变为 2，两个动画都在显示。第一个动画结束时，仍应读到累计次数 2，显示中的动画余 1。简中稿还要求关闭后重开，检查取消重置能否保住原来的数。这是观察状态的例题，本次没有制作手机应用。[Android 英文原文](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/en/stage-3/cross-platform/android-app/index.md) · [对应简中稿](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/zh-cn/stage-3/cross-platform/android-app/index.md)

对照 Android 官方构建说明，minSdk 表示运行所需的最低 API 级别。单凭它无法推出用户覆盖比例；用较新系统模拟器上手，也没有检查最低系统的实际运行结果。调试构建同样有签名，默认使用调试证书。测试、正式签名、商店分发和在实体设备上体验震动各有对应的证据。[构建配置](https://developer.android.com/build) · [调试证书和正式签名](https://developer.android.com/studio/publish/app-signing)

两篇英文异版共 1,214 行，全篇包含文内例题与配置。16 份译本逐份核对五个非空行，以及全文件标题层级和围栏标签。外部账号、付费、安装与上架步骤均只作阅读。源文留在固定快照，各条记录指向已有简中笔记或相应英文稿。[逐篇台账](easy-vibe-platform-choice-20261210.jsonl)
