# easy-vibe Skills 篇定点核查

日期：2026-09-19。只核查固定上游 `130e9b75b28b524e8cc74e615fd9733a4e2b330d` 的技术说法，没有安装、激活或运行该页给出的技能和 Hook。

[Claude Code Skills 官方页](https://code.claude.com/docs/en/skills)定点阅读返回内容：119–224、384–407、429–437、505–580 行及查询命中的相关段，未读1101行全文。当前文档明确：自定义 commands 已合并到 skills；正文被调用后作为消息留在上下文，不是任务结束立即清除。参考文档需要时仍会读入；执行脚本与读取脚本不同。`allowed-tools` 预批准本轮工具使用，不是限制全部可用工具的白名单。具体字段存在标准与宿主扩展差别。

[Hooks 官方页](https://code.claude.com/docs/en/hooks)只读查询返回的配置示例、settings来源和PostToolUse段，未读3653行全文。示例使用字符串 matcher 与 hooks 数组；command 执行系统命令，不能把聊天里的 `/format-code` 自动当成 shell 可执行文件。项目配置示例位于 settings.json，插件另用 hooks/hooks.json。PostToolUse发生在对应工具成功之后，并不覆盖所有编辑器保存动作。

上游“80%以上节省”“每轮节省40000 token”“gray-matter解析实现”“指定隐藏消息结构”“源于Voyager/Options的学术谱系”等没有随文给出可核实代码或实验，保留为未证实，不据此写原理结论。安装量、漂亮页面和正常生成一次也不能证明通用可靠性、速度或无障碍质量。
