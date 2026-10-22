# 实际执行经过

- 准备脚本第一次在干净工作树保护处拒绝：脚本自身刚被新建，形成一个未跟踪文件。未建立批目录或改维护文件；改为只允许该脚本一项后通过，251缓存校验值不变。
- 环境探查确认原虚拟环境没有einops；安装einops 0.8.1单包至ignored的`.references/minimax01-code-v1/runtime-deps`，pip终态0。不改旧环境，不安装GPU包。
- 旧版AST核查第一次成功，legacy-check.json记录18数值场景、54线性入口及其他有界检查。Spy仅用于参数传递，不计算FlashAttention。
- 内置实现首跑在构造小配置时终态1：严格字段`router_jitter_noise`要求float，脚本传了整数0。实际发布配置已加载一次，未构造完整模型、未执行模型前向；改小配置为0.0后续跑。保留此失败，不能把它算成模型算法失败。

其他原样异常写入native-progress.jsonl及单独traceback；报告中的expected/diagnostic失败不伪装成所有部署功能验收通过。
