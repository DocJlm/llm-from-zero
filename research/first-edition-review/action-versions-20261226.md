# 发布前核对 GitHub 上的版本和本地工作流

2026-12-26。此处把工作流的上游版本、仓库的实际状态和本机演练分开。GitHub API 的配置记录在本次修改前取自私有主分支 `e06c4a5e8`。取得记录前后都确认主分支未移动。仓库可写，只有 main 分支，Pages 没有开启，手动工作流在列表中为 active，运行、标签和 Release 均为零。未提交运行请求，未创建标签或变更可见性。以上状态可能随时间变化。

## 四个实际运行的组件

读取[手动工作流](../../.github/workflows/pages.yml)的三项直接引用，再从上传步骤的组合动作里读出传输组件。对照上游仓库的标签指向和固定提交中的 action.yml。完整标识、定义文件摘要、检查输入和状态见[版本记录](action-versions-20261226.json)与[复核程序](action-versions-20261226.py)。

| 调用位置 | 本次对照的标签 | 实际变化 |
| --- | --- | --- |
| 检出核验代码 | [checkout v7.0.1](https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/action.yml) | 保留已固定的提交 |
| 上传网页 | [upload-pages-artifact v5.0.1](https://github.com/actions/upload-pages-artifact/blob/184611a949513b20f61dfa428290541c8711cfdf/action.yml) | 从 v5.0.0 更新一行 |
| 组合动作内部的文件传输 | [upload-artifact v7.0.1](https://github.com/actions/upload-artifact/releases/tag/v7.0.1) | 随上传网页的步骤从 v7.0.0 更新 |
| 上线已验证网页 | [deploy-pages v5.0.1](https://github.com/actions/deploy-pages/blob/368f82528645a54fb793d4d04e342629a3f51346/action.yml) | 保留已固定的提交 |

对比上传网页组件的[新旧两版](https://github.com/actions/upload-pages-artifact/compare/v5.0.0...v5.0.1)。四个变化文件中三个属于上游自己的工作流。第四个是 action.yml。逐字节确认只要把内层上传组件的提交标识和版本注释替换掉，两份定义就相同。根据[内层组件的修订说明](https://github.com/actions/upload-artifact/pull/797)，这次依赖更新改进了通过代理建立 HTTPS 连接时对请求头的处理。因此采用修订版。没有证据表明本项目发生过请求头泄漏。

本书工作流继续只接受手动事件，核对公开仓库和正式标签，沿用原有权限、四个稀疏检出文件、网页包摘要和公开下载核验。根据 [GitHub 的手动触发条件](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)，还要确保工作流在正式仓库的默认分支上。本次修改由 actionlint 1.7.12 检查，发布目录的 19 项测试通过。没有运行托管的 Actions。固定的标签指向与最新版本是本次读取时的结果。

## 分清网站、附件和版本历史

- [Pages 限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)区分了源仓库的建议体积和发布网页的上限。以十进制 1 GB 对照，这次预演中供还原的 6260 份网页文件共 803772674 字节。还要考虑实际部署时间和公开站点月度流量。
- [Release 附件限制](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)按附件数和单件大小检查。预演准备了一份 297968788 字节的网页压缩包和 29 份独立实验附件。正式标签会改变网页中的地址，届时要重新核对每个文件。
- [仓库限制](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits)还列出了磁盘体积建议和单次推送限制。[本地两个 Git 包](edition-two-packs-20261226.md)共 11154493633 字节，超过 10 GB 的仓库建议值。它们用来检查候选对象能否单独还原。压缩方式和服务器存储可不同，不能把两包之和当成远端实际占用。首包单独也远大于 2 GB，不能一次推送。[早前的增量试验](edition-local-packs-20261226.md)只覆盖其指定提交，最终源版本需重新确定各批和实际可达范围。

本轮本地网页预演输入 `56e5c9063` 使用更新前的工作流。新工作流只做了定义和本地测试层面的复核。正式分发须使用纳入补丁的版本，重新预演、复核来源及实际下载。
