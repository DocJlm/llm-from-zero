# 本地文件写到了第三版，别人能取到哪一版

核对 easy-vibe 固定快照 `130e9b75b`。Git 与 GitHub 工作流的 255 行英文稿已读完，另八个译本对照忽略规则、HTTPS 凭据及末尾的拉取、提交与推送提示。各篇的 20 个标题层级一致，21 个图片文件名顺序相同。英文把 Homebrew 安装和几条 SSH 命令移入行内，四个代码围栏里单独列了查询配置的方法。简中有六个代码围栏。作业仍在同一个指定目录提交和推送，九个译本均映射到已有的简中笔记。[逐篇对照](easy-vibe-git-worktree-20261210.jsonl)

原教程用一条自然语言请求合在一起做提交、推送。为了看清两个动作之间的差别，创建一份临时工作副本和同一台机器上的空白远端。先提交 `previous.run` 的 v1 并推送。随后新增忽略规则 `*.run`，创建新文件 `new.run`，把已受跟踪的 `previous.run` 改成 v2，执行暂存，再把工作区文件改为 v3。

| 检查时机 | 实际看到的值 |
| --- | --- |
| 暂存后 | 清单含 `.gitignore` 和 `previous.run`。新建的 `new.run` 被忽略。 |
| 第二次本地提交后 | 提交中的文件为 v2，工作区为 v3，远端仍指向第一次提交。 |
| 第二次推送后 | 远端指向第二次提交，取出的文件仍是 v2。 |

这解释了为什么已经跟踪的实验输出即使后来写进忽略规则，也可能继续出现在新提交中。脚本只使用本地文件传输，未创建 GitHub 仓库、配置全局身份或生成密钥。英文和多份译本把账号密码列为 GitHub HTTPS 推送时可用的凭据。GitHub 明确说明账号密码认证已移除，受保护的 HTTPS 操作可用个人令牌或凭据管理器。此次对认证方式的核对限于文档。[本地脚本](easy-vibe-git-worktree-20261210.py) · [实际回执](easy-vibe-git-worktree-20261210.json) · [Git 忽略规则](https://git-scm.com/docs/gitignore) · [GitHub 远端认证说明](https://docs.github.com/en/get-started/git-basics/about-remote-repositories)
