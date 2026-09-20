# easy-vibe Claude Code 基础篇：定点核查

核查日期：2026-09-19。上游固定提交 `130e9b75b28b524e8cc74e615fd9733a4e2b330d`，正文路径 `docs/zh-cn/stage-3/core-skills/basics/index.md`。本文是阅读审校记录，没有安装或调用 Claude Code。

- [Checkpointing](https://code.claude.com/docs/en/checkpointing)：已读工具返回的完整正文（27–148 行），未继续阅读链接页面。双 Esc 在空输入框打开选择菜单，可以恢复受跟踪的代码、对话或两者；并非直接撤销上一轮，也并非只能回退对话。Bash 修改、通常的子代理修改及外部修改有不同限制，不能替代 Git。
- [Memory](https://code.claude.com/docs/en/memory)：仅阅读返回的 65–247 行，后文未通读。规则按路径加载使用 `paths`，不是上游的 `globs`；没有找到支持其 `commands`、数值 `priority` 自动裁决冲突的依据。说明文档属于进入上下文的文字，不能当成强制权限配置。搜索本页未出现 `.claudeignore`；这一页的缺席不能单独证明所有版本都不支持它，故暂列未核实，不把它当作密钥保护机制。
- [Advanced setup](https://code.claude.com/docs/en/setup)：定点阅读 npm 安装段 462–470 行，未通读整页。当前文档写明 v2.1.198 起 npm 包要求 Node.js 22+，并安装原生二进制；其运行时本身不调用 Node。官方明确反对 `sudo npm install -g`。上游无版本的 Node 18 必需及权限错误加 sudo 建议不能沿用。
- [Permissions](https://code.claude.com/docs/en/permissions)：只阅读 63–85 行的权限类别、保存与信任说明，未通读全部规则语法。各工具、模式和版本存在区别，不能用一张静态表保证任何删除、脚本执行都会弹确认。

独立源码逻辑检查：先创建 WIP 提交，再执行 `git reset --hard HEAD~1`，会退到 WIP 之前，不是恢复刚保存的 WIP 状态。`git stash pop` 也不是无条件撤销后续工作。此处无需运行破坏性命令就能判断示例不成立。教程应先画清提交和工作区的位置，再讲恢复具体文件。

搜索还返回了第三方镜像与社区文章，未用作上述技术结论的依据。工具快捷键、订阅权益、免费额度、代理兼容性等其余说法仍需在编写对应章节时按固定宿主版本核实。
