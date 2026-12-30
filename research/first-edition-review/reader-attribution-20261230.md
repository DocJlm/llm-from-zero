# 原文件、改编说明与四个下载包能否对上

2026-12-30。以私有作者 `a5dd4eedb` 与临时读者 `314ca06e4` 为准。分别从两棵 Git 树取回 41 份输入，两边逐字节相同。读者输入来自[恢复的对象库](reader-object-view-20261230.py)，未复制完整网站。范围为[全书许可](../../LICENSE.md)和[来源说明](../../THIRD_PARTY_NOTICES.md)点名的材料及下列示例，没有对全部第三方权利作出法律判断。

## 同一个首页用了哪两个上游文件

逐项检查 [easy-vibe 清单](../easy-vibe-import.json)的九条来源、上游提交与 SHA-256。通过 GitHub 的文件接口重新核对九个原件和固定版本的 [README](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/README.md#-license) 与 [package.json](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/package.json)，都能与本地固定快照的 Git 文件对象号对应。原许可标为 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.zh-hans)。

| 目标文件 | 与上游的关系 |
| --- | --- |
| ChapterIntroduction.vue、useI18n.js、章节介绍的 index.js、upstream.css | 四份原字节相同，最后一份在导入时改了文件名 |
| Layout.vue、ReadingProgress.vue、readingBookmark.js | 三份各对一份上游文件，内容有改动 |
| LearningHome.vue | 引用 HomeFeatures.vue 和 home/HomeSection.css 的版式，两条导入记录合到一个文件 |

资源页可找到上游提交和来源说明。Lab96 界面另有[改编范围](../../labs/96-assistant-delivery/ui/SOURCES.md)。网站输入中的全书许可、来源说明、Triton MIT 许可分别与仓库文件相同。

## 八份名单能不能共用同一份许可文本

用 [Qwen3 配置来源](../../labs/24-qwen3/sources.json)与[许可来源](../../labs/24-qwen3/license-sources.json)逐型号匹配仓库和固定提交。重新读取 8 个 config.json、8 个 LICENSE 和 8 个 NOTICE 地址。16 份正文均返回 HTTP 200，八份配置各与复制件相同，许可都与[随包原文](../../labs/24-qwen3/LICENSE-Qwen3-configs.txt)逐字节相同，保留 Alibaba Cloud 版权行。8 个 NOTICE 入口均返回 404，只记录这些地址在本次的响应。另见 [Apache 2.0 第四节](https://www.apache.org/licenses/LICENSE-2.0#redistribution)。

## 软件文本和包内位置

- 对照 [Triton 许可证](https://github.com/triton-lang/triton/blob/c817b9b63d40ead1ed023b7663f5ea14f676f4bc/LICENSE)与仓库、站点的两份原文。第 1207 课有另列的代码改动说明。
- 对照 [Lab109](../../labs/109-latent-image-generation/C_SOURCES_V1.md) 的 LDM 与 taming 软件许可，另从固定摘要的 Albumentations 0.4.3 源码包按路径读出 LICENSE。对照 [Lab110](../../labs/110-diffusion-transformer/C_SOURCES_V1.md) 的 DiT、guided-diffusion 和 diffusers 三份软件许可。六份分别与各自的仓库文件相同。不能据此推出模型权重和训练数据的分发条件。
- 按[下载摘要表](../../docs/public/labs/archive-checksums.txt)读四个现用包。每个包核了根部的全书许可和来源说明。模型家族包另核八份配置、两份索引和一份许可。DiT 练习包另核三份软件声明。合计 22 处。训练系统包和学习助手工作簿这次只查根部这两个文件，不推断每个依赖均适用全书许可。

[输入记录](reader-attribution-20261230-inputs.json)只保存版本、响应状态、长度、对象号或摘要。脚本默认离线检查[回执](reader-attribution-20261230.json)、固定作者树和已有上游快照。执行 `python -B -X utf8 research/first-edition-review/reader-attribution-20261230.py`。初次采集另传已恢复且版本吻合的临时目录，比较读者树后才写回执。
