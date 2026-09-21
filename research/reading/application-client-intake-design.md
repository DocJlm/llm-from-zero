# 1501 接续设计：从模型服务到应用程序

2026-09-21。本文是课程接续与调用合同设计，不是正式章节、已实现适配器或服务验收。只在本文件写作；没有导入、执行 Lab80，没有发模型请求、安装依赖或新增测试。第一阶段曾先保存范围、教学结构与状态合同；本版已补齐完整例子、六题和来源队列，停止写入，等待根任务接收。

## 1. 这章从哪里接，新增什么

开场用同一位中文学习者的动作：他提交“请用一步梯度下降解释为什么不一定直接到最低点”，看到半句，随后点了停止。问题不再是模型怎样选下一枚 token，而是应用应该显示什么、保存什么、还要不要再发一次。

1501 要让读者看懂四个对象：界面接收人的意图；应用调用层管理这件任务及其尝试；适配器翻译一个明确服务协议；模型服务生成回答。课程卡和工具先只画为后续接口，本章没有工具执行。可用一张四列泳道图表示提交、返回文字、收到取消、保存终态，不能画成“模型自己决定重试或写文件”。

建议元数据：标题“从模型服务到应用程序”，order 1501，id `course-application-client`，拟正式路径 `/zh-cn/course/15-applications/application-client`。这组新 id/path 只是建议，尚未创建或作为现有链接使用；part 文案交由根任务与本编正式目录统一。

必要先修只用已经存在的页面：

| 现有 id | 页面 | 本章继承 |
|---|---|---|
| `course-inference-model-service` | `/zh-cn/course/13-inference-deployment/model-service` | HTTP、SSE、Lab80 文件和终态、断线与服务端清理的区别 |
| `course-inference-request-lifecycle` | `/zh-cn/course/13-inference-deployment/request-lifecycle` | 消息与模板、生成循环与显示、停止不等于回答正确 |
| `course-designing-task-evaluation` | `/zh-cn/course/14-evaluation-reliability/designing-task-evaluation` | 明示任务准则、原答与判分分开；作为相关阅读即可，不强迫重做题包 |

不重复：服务安装、Qwen 模板/采样全过程、UTF-8/SSE 解析实现、模型调度器队列、测速分位数、评测体系。本章新增的是任务与尝试的归属、整条任务的预算、适配器能力边界、未知结果与重试决策。schema 深入交给1503，工具副作用实现交给1504/1512，鉴权与不可信资料体系交给1513。后续章节尚未建立时只用文字承接，不填不存在的链接。

### 已有 Lab80 的准确地位

`labs/80-model-service/client.py` 是本机固定 Chat Completions 协议的 n=1、纯文本、非 thinking、无工具客户端。它每次命令只做一次尝试，没有自动重试、总 deadline、任务级状态机或通用供应商适配层。不能把本设计字段声称为它已有的输出。

其 `run` 在186–283行：先校验输入、排他创建目录，再发送一次请求；每次生成新请求 ID；保存响应头、实际收到体、文本和终态。已读普通错误/中断路径会保留部分文本与关闭连接。这个范围不等于断电、磁盘写失败、任意 finally 异常也已具备事务持久化保证。已有七项离线测试属于原维护记录，本轮不重跑，也不把其耗时当服务性能。

两个实际边界值得成为新章中的排错例：

- `client_error` 合并 OSError、HTTPException、ValueError。只读这一字段，不能推出“没有提交到服务器”；完整响应解析失败也能落到这个状态。要安全区分提交前/提交后，未来适配器必须新增可观察阶段，不能从错误字符串猜。
- `client_elapsed_seconds` 在关闭 response/connection 后、写 `answer.txt` 和 `result.json` 前取值。它不是包含最终记录持久化的应用总时间，也不能凭改字段名变成总 deadline。

## 2. 七节正文结构

| 节 | 从具体问题开始 | 必须交付的讲解对象 | 到哪里停止 |
|---|---|---|---|
| 1 一次点击，为什么会留下不止一个编号 | 用户点“再试一次”，旧请求还算不算同一件事 | 四层职责；task / attempt / client request / server response ID 对照 | 不引入分布式链路平台 |
| 2 先写清要交付什么，再组装一次请求 | 收到半句时界面能否显示“完成” | 完整应用请求、固定消息、适配器能力清单；传输状态与内容检查分开 | 不展开通用 JSON Schema 或工具格式 |
| 3 把收到的东西变成有证据的结果 | 200、stop、length、EOF、错误对象各能说明什么 | 沿用 Lab80 原状态，外加应用决策；部分文本、usage 未知、错误归因 | 不重写 SSE 分帧教程 |
| 4 等待预算要覆盖哪一段 | 每次 socket 都没超时，为什么还等得太久 | 单调时钟、总 deadline、剩余预算、取消与迟到结果；一张手工时间线 | 不承诺硬实时中断或服务端清理已确认 |
| 5 再发一次之前，先问上一条可能做了什么 | 超时后重发会不会重复计算或收费 | 最多两次尝试、只在一个层重试、提交证据、重复成本与副作用 | 不开发支付/幂等服务，不给通用429重试口诀 |
| 6 换服务时，哪些东西必须显式翻译 | 都叫 Chat 接口，为何参数悄悄失效 | 请求字段映射、能力拒绝、协议/适配器/任务错误；密钥与业务记录分离 | 不做所有厂商接口矩阵 |
| 7 顺着一份任务记录，把问题找回来 | 最后一行报错能否说明模型答错了 | 读现有 Lab80 文件、对照本章人工记录、完整六练习与详解 | 不新增成绩、服务测试或通用运行框架 |

## 3. 最小应用合同：保留哪些不同事实

### 3.1 标识与不可静默更改的输入

| 字段 | 定义与规则 |
|---|---|
| `task_id` | 一次被接纳的学习任务。相同题文不自动成为同一 task；用户明确新建就是新 task。 |
| `task_revision` | 同一任务所依据的消息、准则和预算版本。本文只用版本1，不在一次重试中偷偷修改问题或准则；改提示作为新修订另留记录。 |
| `attempt_id` | 应用对该修订的一次执行尝试，按1、2编号。连上服务之前失败也算尝试，所以尝试数不等于发出的 HTTP 数。 |
| `client_request_id` | 每次尝试预先分配的新关联 ID，发 HTTP 时映射为已核协议的 `X-Request-Id`。没有发送时只存在本地。 |
| `response_header_request_id` / `response_id` | 实际收到时原样留存，否则 null；不伪造，也不强令它们与客户端 ID 逐字相等。 |

`task_id` 表示业务归属，`client_request_id` 表示一次尝试的关联，都不提供服务端去重。本章不发送幂等键，也不假定任何未知服务支持幂等。以后若加入“把答案写入作业记录”等动作，该写操作要另有业务操作 ID 和执行证据；不能重放整个应用任务来代替处理不明的写入结果。

### 3.2 三层状态，不用一个 success 盖住全部事实

1. **服务协议观察**沿用 Lab80：`completed_stop`、`completed_length`、`incomplete`、`server_error`、`http_error`、`client_stopped`、`client_interrupted`、`client_error`。新增“尚未调用”只作为应用适配字段 `protocol_status=null`，不能冒充 Lab80 的新枚举。
2. **内容检查**：`not_checked / pass / fail / cannot_judge`。依据预先冻结的任务准则单列，不能把 `stop` 映射成 pass；尚未检查与已经检查但证据不足不是同一种状态。
3. **本次任务对界面的决策**：`pending / running / delivered / failed / cancelled / deadline_exceeded`。`delivered` 仅表示应用在预算内取得允许交付的完整协议结果并通过本任务准则；不是对模型整体能力的证明。其余终态带具体原因，失败记录不能删除。

本文采取保守而可解释的交付规则：只有 `completed_stop`、内容检查 pass、没有先行取消且检查完成时尚未到 deadline，才把回答标为 delivered。`completed_length` 即使文字偶然完整，也保留“已到长度预算、需另行检查”的非正常交付结果；这是本教学应用选择的政策，不是断言所有 length 答案都错。完整拒答也是合法文本响应；是否满足任务要看题目，不能仅凭“拒答”制造 HTTP 或解析错误。

状态合同还需要四个小字段：

| 字段 | 值与解释 |
|---|---|
| `submission_evidence` | `not_sent_proven / may_have_been_sent / response_received`。仅当控制流确认未执行发送才用第一项；发送调用开始后不能因异常回退到第一项；收到响应也不证明所有生成工作已经结束。 |
| `text_state` | `none / partial / protocol_complete`，表达所保存文字的协议完整性；不代表内容对错。 |
| `remote_outcome` | 本章默认 `unknown`，只有真实服务证据才细化。取消后不得自行写 `aborted`。 |
| `usage` / `billing` | 没有报告就 null；不以字符数估 token，不以尝试次数造费用。重复调用的费用风险要讲，实际收费是否发生仍未知。 |

应用状态的写入由一个逻辑协调点负责：先观察已收到的取消，再核单调时钟是否到 deadline，再考虑交付；已经写成终态的不被迟到块改回 running/delivered。取消和 deadline 的竞争按协调点实际处理顺序记录，不能用两个进程的墙钟时间臆造绝对先后。若回答已交付才收到取消，本次任务仍 delivered，另记取消到达过晚。

### 3.3 适配器只作明示翻译

适配器负责将本章请求映射到固定服务字段，并把响应翻译成上述可追踪记录。能力清单明确 n=1、纯文本、无工具、无自动续接。遇到未支持的 reasoning、工具、多候选或命名事件，应报告 `adapter_unsupported`，不能悄悄丢弃后宣布正常完成。模型名、模板变量和采样扩展各有版本；Chat 兼容的名称不提供跨供应商同义保证。

把“哪里发现问题”和“真正原因是什么”分开：例如 `observed_stage=read_body`、`error_class=timeout` 只说明在等响应体时超时，`root_cause=unknown` 仍可能是网络、排队或服务行为。本章不凭异常类认定模型坏了，不用解析失败覆盖已经保存的 HTTP 状态和原错误。

密钥只由运行环境中的独立配置提供，不进入 messages、教学请求、URL查询串或结果日志。记录使用字段白名单，不 dump 全环境、Authorization/Cookie 或原始带密钥异常。本文只规定这个接口，不实现广泛鉴权；记录正文仍可能包含学习者资料，原始响应与分享用副本应区分。需要脱敏时注明副本和删改项，不把脱敏后的字节声称为收到的原体。

## 4. 一份完整原创小例：请求、两次尝试与结果

下面都是 `authored_example`：作者给定消息、时间、返回文字和判断，未运行适配器、HTTP 或模型。编号中的 demo 表示纸面标识，不是截取真实服务日志。它们是新章讲解接口，不是 Lab80 可以直接接收的文件协议。

### 4.1 应用接到的任务

```json
{
  "origin": "authored_example",
  "executed": false,
  "task_id": "learn-demo-01",
  "task_revision": 1,
  "adapter_contract": "local-vllm-text-n1-design-v1",
  "messages": [
    {"role": "system", "content": "你是一名中文学习助手。请按题目给定条件解释，不省略题目要求的计算。"},
    {"role": "user", "content": "给定f(w)=w²，当前w=2，学习率为0.1。请写出当前位置梯度、一次普通梯度下降的更新算式和结果，并说明这一步是否到达最低点。"}
  ],
  "generation": {
    "model": "llm0-qwen3-06b",
    "n": 1,
    "max_completion_tokens": 128,
    "temperature": 0.7,
    "top_p": 0.8,
    "top_k": 20,
    "min_p": 0.0,
    "presence_penalty": 1.5,
    "repetition_penalty": 1.0,
    "chat_template_kwargs": {"enable_thinking": false},
    "stream": true,
    "stream_options": {"include_usage": true}
  },
  "control": {
    "deadline_seconds": 12,
    "socket_operation_timeout_seconds": 4,
    "max_attempts": 2,
    "retry_delay_seconds": 1,
    "retry_rule": "only_transient_failure_with_not_sent_proven"
  },
  "content_criteria": [
    "给出当前位置梯度4，或等价说明导数2w在w=2处为4",
    "给出2-0.1×4=1.6的更新过程，等价文字或算式均可",
    "说明最低点为0，本次更新还没有到达"
  ]
}
```

本例准则已经在题目中明示，未暗加必须使用某句话或输出 JSON 的要求。准则由应用和检查者持有，不再偷偷追加到模型提示中形成另一份输入。两个尝试提交相同 messages 和 generation；第二次并不是“把第一段回答接着写”。

这里的 envelope 是应用内部对象，不能整个 POST。适配器唯一的请求组装规则是：取 `messages`，再取 `generation` 内的各项，在 HTTP JSON 顶层合并；不发送 `origin/executed/task_id/task_revision/adapter_contract/control/content_criteria`。这个合并不存在同名键冲突，得到的正文与1310采用字段一一对应。`X-Request-Id` 来自当前尝试的 ID；真实部署的 endpoint 和凭据配置不由模型文本决定。正文讲解可展示该有限映射，不把它宣称为新的通用 SDK 已实现。

### 4.2 给定时间线

全部秒数是相对同一单调时钟起点的假设值，不是实际计时。固定总预算12秒，最多两次尝试，重试前等1秒。

| 相对时刻 | 人工给定事件 | 应用应该记录什么 |
|---:|---|---|
| 0 | 接纳任务，开始尝试1 | task 进入 running，分配 a1/rq-demo-01；deadline 为12 |
| 2 | 连接阶段失败；本例另给明确证据：未执行发送请求字节的步骤 | a1 终止，`not_sent_proven`；不是从“连接错误”三个字推断 |
| 3 | 等待1秒结束，再核预算和取消，开始尝试2 | a2/rq-demo-02；同一 task、同一输入；重试次数已用完 |
| 5 | 返回HTTP200与响应头 | 原样保存实际响应头身份；还不是完成 |
| 7 | 解析到首段非空文字“导数为2w” | 保存为 partial，可在界面标“正在回答” |
| 9 | 已取得全部文字、stop及完整DONE，无服务/解析错误 | a2=`completed_stop`，文本为 protocol_complete；假设未收到usage，因此usage仍null |
| 9.5 | 对本题三条准则的检查完成，均通过，且未观察到取消 | 在12秒前写入 delivered 决策；不是生成本身替应用打分 |

在真实适配器中，证明未发送可能要求分开连接与发送阶段；现有 Lab80 的统一 `client_error` 没有给出这项证明。本例只设计该信息需求，没有用假设轨迹替它补一次真实运行。

### 4.3 应用结果的完整讲解样例

```json
{
  "origin": "authored_example",
  "executed": false,
  "task_id": "learn-demo-01",
  "task_revision": 1,
  "application_state": "delivered",
  "decision_elapsed_seconds": 9.5,
  "deadline_seconds": 12,
  "chosen_attempt_id": "learn-demo-01/a2",
  "content_check": {
    "status": "pass",
    "method": "authored_manual_demonstration",
    "criteria": [true, true, true]
  },
  "answer": "导数为2w，当前位置的梯度是4。一次更新是w'=2-0.1×4=1.6。最低点在w=0，所以这一步还没有到达最低点。",
  "attempts": [
    {
      "attempt_id": "learn-demo-01/a1",
      "client_request_id": "rq-demo-01",
      "start_elapsed_seconds": 0,
      "end_elapsed_seconds": 2,
      "submission_evidence": "not_sent_proven",
      "observed_stage": "connect_before_request_write",
      "protocol_status": "client_error",
      "error_class": "connection_failed",
      "root_cause": "unknown",
      "http_status": null,
      "response_header_request_id": null,
      "response_id": null,
      "text_state": "none",
      "text": "",
      "content_check_status": "not_checked",
      "remote_outcome": "not_submitted_in_this_authored_case",
      "usage": null,
      "billing": null
    },
    {
      "attempt_id": "learn-demo-01/a2",
      "client_request_id": "rq-demo-02",
      "start_elapsed_seconds": 3,
      "end_elapsed_seconds": 9,
      "submission_evidence": "response_received",
      "observed_stage": "protocol_complete",
      "protocol_status": "completed_stop",
      "error_class": null,
      "root_cause": null,
      "http_status": 200,
      "response_header_request_id": "rq-demo-02",
      "response_id": "chatcmpl-rq-demo-02",
      "text_state": "protocol_complete",
      "text": "导数为2w，当前位置的梯度是4。一次更新是w'=2-0.1×4=1.6。最低点在w=0，所以这一步还没有到达最低点。",
      "content_check_status": "pass",
      "remote_outcome": "protocol_end_observed_cleanup_unknown",
      "usage": null,
      "billing": null
    }
  ],
  "evidence": {
    "kind": "authored_record_only",
    "raw_response_path": null,
    "raw_response_sha256": null,
    "server_cleanup_observed": false
  }
}
```

本例两次执行尝试，只有第二次假设发送了 HTTP；不能用两次尝试推成两次模型生成，更不能从两个 ID 算费用。示例没有原始网络体，所以路径和 SHA 都为 null。示例中的一致请求 ID 是给定的一种正常关联，不是规定所有服务必须这样回显。

真实运行的记录应另保存每次实际提交的请求、原响应头/体、已显示文本与状态；用路径和哈希关联，而不是为使示例漂亮写一个假哈希。部分失败也用各自排他目录留存。记录保存若失败，必须向用户报告证据保存失败，不能把内存里已有终态等同于已经持久化；本章不要求扩成事务数据库。

## 5. 时间、取消与重试的有限规则

### 5.1 总时间从哪起、在哪止

应用接纳任务时取单调时钟 $t_0$，总预算为 $B>0$ 秒，截止点 $D=t_0+B$。当前同一时钟读数为 $t$，剩余预算为 $R(t)=\max(0,D-t)$。读数用于差值，墙钟只用作人读的日期标签；不能把不同机器的单调时钟值直接相减，也不能把它持久化成跨进程通用时间戳。

本文 deadline 管从接纳任务开始到**应用作出交付决策**，包括本地排队、连接、接收、重试等待和内容检查。最终日志刷盘或远端清理可能随后结束，要另记，不能承诺整个进程与磁盘在12秒内必然停止。真实产品若还要求“屏幕在12秒内一定消失”等硬上限，需要相应界面和执行机制；纸面合同不提供操作系统实时保证。

在每次调度、发送、消费事件、检查内容以及交付前都检查取消与剩余预算。单次阻塞操作的目标上限可写为 $\min(\tau,R(t))$，其中 $\tau=4$ 秒为本例单次上限；但**仅把 socket timeout 设为这个数仍不是硬性总 deadline 的实现证明**。内部多次读取、解析或阻塞的内容检查可能跨过截止点。实现时要选可中断/可取消的控制机制并在返回边界复核，本文不提供未经验证的线程杀停伪码。

教学例：每3秒有一小段数据，单次4秒上限可能从不触发；若第12秒仍没完成，应用总预算已到。必须停止继续交付与重试，尝试取消下游，保留 partial 与 `deadline_exceeded`。即使随后第13秒收到完整答案，也只追加为迟到证据，不能复活已经终止的任务。

### 5.2 取消时留两个事实

用户在第8秒点击停止，协调点先处理到此动作：应用进入 cancelled，不安排下一尝试；已显示的文字仍保留并标未完成。调用层请求终止读取/关闭连接或使用已核服务的取消接口。`local_cancel_requested=true` 与 `remote_outcome=unknown` 可以同时成立；关闭客户端既不证明服务没算完，也不证明已经省下一笔费用。

正常完成、deadline 和取消都可能挨得很近。本章的单一协调点提供可复述的本地决策顺序，不声称重建服务器内部绝对事件顺序。没有收到取消请求的控制器不能凭用户后来一句“我早就点了”改写旧日志，可另记用户反馈。不要把取消当“生成了一份错误答案”。

### 5.3 最多两次，不把未知转换成安全重试

本例自动重试须同时满足：有 `not_sent_proven`；失败属于预先允许的临时连接类；输入合同有效；尚未取消；尝试次数少于2；等待1秒后还有时间开始下一次尝试。即便满足，也不保证剩余时间足以完成。重试前和等待后都检查预算。参数无效、能力不支持或任务内容 fail 不因“还有次数”而自动重发。

请求已可能发送但响应丢失时，保留 unknown，默认停止自动重发。即便是纯文本生成，重新发送也可能再计算、得到不同答案或增加费用。用户明确选择再次尝试时，另记新的尝试/任务版本决策，不能回写上一条为“没执行”。有写入副作用的流程更不能盲重放；稳定 task ID 也没有撤销或去重功能。

HTTP429/503、Retry-After、SDK自动重试和厂商幂等键可以作为后续适配器采用前的核查项，不能在尚无具体服务合同的时候作无条件规则。若底层库隐藏重试，顶层两次尝试可能实际发送更多请求；实施时必须关闭或显式计入下层重试。本例计划只由应用层决定，底层0自动重试。

重试次数界 $A\le2$ 只约束已知尝试数量；既不证明每次按时返回，也不等于金额上限。模型输出预算128同样只约束已采用服务语义中的生成预算，不包括输入费用和未知的中间状态。这里不引入未经核查的价格，也不以“最终成功一次”删掉前一次成本。

## 6. 六题及完整解答方向

这些题供最终正文写成折叠详解，全部为纸面给定事件。无需运行概率、时钟或协议程序来得到答案。

### 题1：重试以后，哪些编号该变

同一份题文第一次未发送便连接失败，按本章规则重试；随后用户修改了题文再提交。列出三次尝试的归属，并判断重复使用同一个请求 ID 能否防止重复收费。

**解答：** 前两次属于同一 `task_id` 和 `task_revision=1`，`attempt_id` 分别a1/a2，每次分配不同 client request ID；第一次没有响应，两个服务响应身份为 null。修改题文后的输入必须另存修订，或作为新 task；不能把它叫相同请求的透明重试。正文可选“新 task”这一路保持初学者例子简单。请求 ID 只帮助关联，不是幂等或账单保证；重新使用同一个 ID 不提供去重证据。

### 题2：看到了 DONE，为何还不能宣布成功

四份人工状态：甲只有HTTP200与半句；乙stop与DONE齐全，但没有做内容检查；丙length与DONE齐全，答案少了更新过程；丁流中error之后还有DONE。按本章合同分别给协议、内容和应用交付结论。

**解答：** 甲若连接已结束且缺终止，是 incomplete，保留 partial；不能 delivered。乙 completed_stop，但内容 not_checked，暂不交付为任务成功。丙 completed_length，按明示要求内容 fail，本教学规则也不把 length 作正常交付。丁 server_error，DONE不抹掉错误；答案可以保留，不能 delivered。网络是否关闭不代替上述层次。乙若之后在deadline前检查通过且未取消，才可 delivered。

### 题3：4秒的 socket 限额能否保证12秒交付

从0秒开始，每3秒有一个小块，到15秒才完整结束；各次阻塞操作均小于4秒，总预算12秒。再看主例在2秒失败、等待1秒后重试，问重试起点剩余多少预算。

**解答：** 单次socket限额可能始终不触发；总deadline仍为12秒。第12秒后不得开始重试或把迟到答案改成正常交付，本地操作何时真正返回及服务何时清理另记。主例重试起点3秒，剩余为12−3=9秒；下一次操作的目标上限为min(4,9)=4秒，但不能据此证明整个任务只再耗4秒。全部是给定时间线的手算，不是服务性能。

### 题4：超时以后，最多再来一次就安全吗

甲有明确控制流证据未发送；乙已发送正文但没收到完整响应；丙返回参数错误。都只尝试过一次、还有时间。谁满足本章自动重试政策？若应用最多两次、底层每次却可能自行发三次，为什么“总共两次请求”不成立？

**解答：** 仅甲在失败类型也属允许的临时连接类、等待后预算仍正且无取消时可重试；乙服务执行结果未知，默认不自动重发；丙需修输入，原样重试无益。最多两次应用尝试，每次底层最多三个发送，则最多可能有2×3=6个发送，仍不等于六次已完成生成。应关闭下层自动重试或完整计入预算与记录。次数界不保证金额、deadline或业务幂等。

### 题5：点停止后又收到一句完整答案

协调点在8秒先处理用户取消，9秒又读到迟到的stop/DONE；另一个任务9秒先交付、10秒才处理取消。两份最终状态如何保留？

**解答：** 前者仍 cancelled，保留当时partial及后来可得的完整文字作为迟到证据，不悄悄改成 delivered；远端是否被abort仍未知。后者保持 delivered，记取消到达过晚。这里根据本地已观察处理顺序作决定，不用两台机器的墙钟伪造因果，也不保证点击时就同步停止GPU。取消动作不是内容fail评分。

### 题6：同样的 Chat 外壳，哪些错误不能归给模型

新服务不认识 `top_k`，响应含适配器未支持的工具字段；开发者又把 Authorization、SDK错误全文和模型文字一起写进日志，并因JSON解析失败显示“模型答错”。逐项改正。

**解答：** 先核该服务支持字段，未支持的请求能力在提交前显式拒绝或由用户明确选择另一配置，不能静默丢键。工具响应属于当前n=1纯文本适配器范围外，要保存可安全保留的原证据并报 adapter_unsupported，不能装作普通文本完成。凭据独立注入，日志只列允许字段；已泄漏真实密钥需按实际事件处理，但本题不设置真实密钥或开发安全平台。解析失败定位在协议/适配层，内容判断 not_checked/cannot_judge，不能自动判模型知识错误。原HTTP状态、阶段与部分输出仍需保留，根因未知就写unknown。

## 7. 实验与采用资料：只补必要的下一步

### 7.1 这次不增加 Lab

可直接让读者阅读 Lab80 README、request/result 文件合同与本章人工例子，不要求重跑旧七项测试，也不假定仓库已有某次真实模型请求产物。教学练习预算为本设计一条完整两尝试时间线和六道手工作答；没有调度器、时钟仿真、网络、模型、随机响应或数值脚本。已有解析能力不重写，不预占实验编号。

若后续根任务决定把“应用协调器”实现成原创实验，新增机制只应是 task/attempt 状态、deadline/取消与有限重试决策；复用已核解析合同，采用注入的人工事件和假时钟，禁止隐藏真实网络。实施前再固定至多四条轨迹：主例未发送后重试成功；已发送后断流不自动重发；不断来块但deadline到；取消后迟到完成。各最多两次尝试，另列实际事件/比较/持久化预算后再授权实现。本设计未创建或执行这些 fixture，不能说已通过。是否实现取决于这四条新机制是否需要代码支撑，不能为补齐新Lab数量而做。

### 7.2 已有固定证据如何继承

- Lab80解析/终态直接取其现行303行源码与69行README；原七测试仅据作者记录确认历史范围，本轮没有读取测试源全文或重跑。`client.py` 是自己的教学实现，不能代替原CPython、SSE或vLLM全库已审。
- `inference-service-client-design.md` 与五行 `...-reading.jsonl` 给出 WHATWG 9.2.5/9.2.6、CPython v3.12.10的HTTP/socket必要函数与文档范围。本轮完整读这两份维护资料，未重读上游原件；继承阻塞操作timeout、事件结束与响应/连接关闭边界。
- 1310 formal §§5–11及protocol notes §4继承 vLLM v0.29.0 / `98dff2a81d747d1dba01a47f939f48c3526d4206` 的请求字段、ID与条件化abort。不能据此承诺任何反向代理、兼容API或SDK都相同。
- 1301所选段落继承 Transformers4.57.6 / `753d61104116eefc8ffc977327b441ee0c8d599f` 与PyTorch2.8固定语义。1501不改依赖，不再审tokenizer/生成库；队列、线程异常和取消需要外层处理这一条足够衔接。

Datawhale大规模既有阅读按总规划继承为教学观察，不因本章“应用”二字重新审核上游产品。此次仅检索既有台账定位潜在重复，没有把检索命中或未完整输出的记录算成本人全文重读。

### 7.3 两份确需新增的直接资料队列

精确 URL/题名检索 `research/reading` 与 `research/manifests` 未发现下列两份的独立采用台账；这只是本次限定检索结果，不等于证明全仓库所有别名中绝无引用。早期过宽词项检索命中哈希/大记录且输出截断，已弃作结论依据，改用完整URL/题名定位。2026-09-21只浏览核入口，没有在本设计中完成采用小节的原文阅读。

| 新资料 | 官方入口与待读的精确范围 | 为何现有材料不够 | 当前状态 |
|---|---|---|---|
| RFC9110，HTTP Semantics，2022-06 | <https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2>；待完整读§9.2.2（含关联§9.2.1必要定义）、§10.2.3 Retry-After，必要时§9.3.3 POST相关语义 | Lab80证明自己的0重试，不足以作为一般HTTP方法/幂等与自动重试规则的规范依据；采用有限原节即可 | 官方页题名/日期/目录入口已核；未完成采用小节，不称RFC全文。后续固定缓存/SHA与小节范围；不展开整份标准。 |
| AWS Builders' Library，Timeouts, retries, and backoff with jitter | <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/>；当前官方重定向 <https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter>。待读超时覆盖、重试与副作用、重试层数、退避/抖动相应完整小节 | 需要直接工程来源支撑“局部timeout≠总预算、重试可能放大负载与副作用、单层有限重试”的讲解，不能仅靠模型SDK默认行为猜 | 已确认官方重定向；工具未提取正文（0行），所以正文/图示均未读。后续若无法取得则如实留缺口，不把入口当全文。 |

第二份仅取应用控制相关论证，不把AWS经验参数当本书已测最佳值，也不引入AWS产品依赖。第一份区分标准规则与本章保守教学政策；不宣称“一切POST永远不能重试”，也不以标准概念替某服务创造幂等键。

本章先沿本地已核协议完成自然教学，不急于给付费API可复制调用命令。未来确实采用一家托管服务时，应另核那一家选定版本的请求/终态/超时重试/收费与幂等合同，不能借这两份通用来源伪装其完整接入；这个工作不进入本次两源队列与实现范围。

## 8. 本轮实际阅读与交接边界

以下SHA均为磁盘字节身份，不是将渲染后的内存字符串当原文件。读取阶段曾有两次合并输出截断；必要全文已拆开补读：client.py末段260–303、client design全文、author note全文。没有把未展示的大范围检索结果当阅读。

| 文件 | 本人实际范围 | 字节 / SHA-256 |
|---|---|---|
| `research/curriculum-applications.md` | 全文1–76行 | 12375 / `e99b106bdd962f12b1d184a227cd39aa5c7a816b4e63d0fe720e94143155862e` |
| `docs/zh-cn/course/13-inference-deployment/model-service.md` | metadata1–45；§§5–11，即252–481行。未重读安装/探针、§12六题 | 35112 / `2dd0cb15646871e07d4a6490a618788b8c681498b7fde91f2c112870606e364b` |
| `docs/zh-cn/course/13-inference-deployment/request-lifecycle.md` | 1–49、78–121、212–230、260–318、410–472；消息/外层控制/停止/streamer与排错。未重读其余章或运行Lab23查看器 | 41293 / `adaa4d06b3c8bec3d60dfc0fb4fb0d270792aea0a2517eb92765dc0176072ec3` |
| `labs/80-model-service/README.md` | 全文1–69 | 5414 / `ea7c9d8a55e27af6a5e521305927a0bcbe0f022d2119f86e0312fcfd8f82fdd7` |
| `labs/80-model-service/client.py` | 全文1–303，逐段含SSE、ChatStream、nonstream_result、run、main；只读未导入 | 13122 / `dfd38d34eb6473bb0a9ce759c5032ba83617315ca00c96b32c95b8c540a8e45a` |
| `research/reading/inference-service-client-design.md` | 全文1–42，继承其中上游读取范围 | 5999 / `e1dd33e8b0cf64c1f1689e7cd8e7cba04e361aec86896363d95f8b36f4cf7495` |
| `research/reading/inference-service-client-reading.jsonl` | 全部5条，只是读台账，非再次读5份原件 | 3043 / `1b20c7081a5d5cf88f0c65597125d86da10a20734033eec3bdc6d3849885f82b` |
| `research/reading/inference-service-client-author-note.md` | 全文1–41；采用历史执行与局限，不核验/重算旧结果 | 4240 / `31cfd21019eaa46c9183fdbf0ee92fd75a0c1805a17b3cf1b694bf45bcc2195a` |
| `research/reading/inference-service-protocol-notes.md` | §4全部62–72；另扫标题定位，未读其余正文为新来源 | 21487 / `82c5223e9daf37ab061715bf84d40baea5f7ae4e7559ededf5505294500645d6` |

另外只核1401正式页前12行的id/title/order及实际路径，未计该页全文；现有研究关键词检索和两官方入口均不冒称全文。没有建立新原件缓存、安装依赖、运行新测试、执行客户端/旧Lab、发送模型API/本地服务请求或修改Git/正式页。网页获取仅为上述两份官方资料入口，不是模型请求。

本设计已给七节正文、一个完整原创任务/结果与时间线、六题完整答案方向、现有合同的明确继承，以及仅两份新来源的小节队列。尚未完成的是两份新源采用范围的实际阅读、最终正文与任何应用协调器实现/测试；这些不是已通过项目。正式写作可从现有本地协议与纸面合同开始，但涉及通用HTTP重试规范或工程经验的引用，要在对应小节真实读完后再定稿。没有需要先运行模型才能解决的设计问题。
