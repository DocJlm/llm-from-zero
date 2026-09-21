---
id: course-application-client
title: 从模型服务到应用程序
description: 从一条学习问题出发，分清任务、调用尝试与服务请求，保留部分响应和未知结果，再为交付、取消与有限重试写出可核查的约定。
kind: course
part: 第十五编 · 把模型接成能用的学习助手
order: 1501
prerequisites:
  - id: course-inference-model-service
    title: 让学习助手接住别的程序发来的问题
    link: /zh-cn/course/13-inference-deployment/model-service
  - id: course-inference-request-lifecycle
    title: 发出一个问题以后，模型程序依次做什么
    link: /zh-cn/course/13-inference-deployment/request-lifecycle
related:
  - course-designing-task-evaluation
  - course-inference-benchmark
  - course-checking-model-judges
goals:
  - 区分界面、应用调用层、协议适配器与模型服务的职责
  - 用不同编号关联一次任务、每次尝试和实际服务响应
  - 将应用内部记录与发送给服务的请求字段分开
  - 分别记录协议完成、内容检查与应用交付状态
  - 为部分回答、取消和结果未知保留可追溯证据
code: labs/80-model-service/client.py
sources:
  - title: vLLM固定版本的请求关联与Chat协议
    url: https://github.com/vllm-project/vllm/tree/98dff2a81d747d1dba01a47f939f48c3526d4206
    version: v0.29.0；继承第十三编已核的n=1纯文本、请求ID与终态范围，不视为所有兼容服务的共同保证
  - title: Timeouts, retries, and backoff with jitter
    url: https://d1.awsstatic.com/builderslibrary/pdfs/timeouts-retries-and-backoff-with-jitter.pdf
    version: Marc Brooker，2019版权官方PDF；采用超时、重复执行与重试层数的工程边界，不继承未核SDK默认行为
  - title: RFC9110 HTTP Semantics
    url: https://www.rfc-editor.org/rfc/rfc9110.html
    version: 2022-06；采用安全、幂等、POST、Retry-After与503相关小节及必要定义，不作整份RFC或具体服务实现保证
---

<!-- 维护状态：1501候选分批撰写，目前metadata、引言与§1–3完成；后4节与六题尚未写。本人全文读固定intake-design与curriculum-applications，全文只读Lab80 README/client.py及既有client-design，定点读protocol-notes §4；AWS接读root的完整中文primary笔记，5页PDF/PNG原读归root。RFC接读已接收中文primary与完整ledger，原RFC采用节阅读归kl，不算本人原文通读。以下任务、时间与返回记录均为authored_example的纸面设计，不是现有Lab80输入协议或已实现SDK；0客户端/网络/模型/测试/统计/构建执行。 -->

# 从模型服务到应用程序

学习者提交了这样一道题：

> 给定$f(w)=w^2$，当前$w=2$，学习率为0.1。请写出当前位置梯度、一次普通梯度下降的更新算式和结果，并说明这一步是否到达最低点。

界面开始显示“导数为$2w$……”，随后连接中断，或者学习者点了停止。

这时，模型还能不能继续计算，与应用应该显示什么，是两个问题。应用不能因为已经看到半句，就把这次任务记成“完成”；也不能因为没有收到结尾，就认定服务器一定没有做过工作，然后悄悄再发一次。

前面我们已经把一个模型变成了能接收HTTP请求的服务，也用Lab80保存一次请求从开始到结束的记录。现在要把它接进学习助手：谁知道这次问题属于哪位学习者的哪件事，谁判断答案够不够交付，谁记录失败，谁决定是否还要等？

这些职责需要由应用程序明确承担。模型服务能返回文字与协议状态，但“这个学习任务已经交付”的决定，不能靠模型在结尾写一句“回答完毕”代替。

下面使用同一道梯度题，逐步设计外面的调用层。示例消息、编号和返回都是作者给定的讲解材料；涉及运行记录的JSON会写明`origin: authored_example`与`executed: false`。它们用于说明字段怎样对应事实，不是截取的模型实测输出。

## 1．一次点击，为什么会留下不止一个编号

### 1.1 从“发一条请求”变成“接住一件事”

先把程序里的职责分成四处。它们可以放在同一进程，也可以拆成不同模块；这里先按工作内容区分，不要求一开始就部署四个服务。

| 位置 | 在这道题中负责什么 |
|---|---|
| 界面 | 接收题目，显示正在回答或部分文字，让学习者发出取消动作 |
| 应用调用层 | 接纳任务，保存版本与尝试，管理预算，检查结果并决定最终交付状态 |
| 协议适配器 | 将应用请求翻译成一个具体服务支持的字段，读取返回并保留协议事实 |
| 模型服务 | 按收到的请求生成内容，返回文本、停止原因及可提供的计数或错误 |

“适配器”只是一个有边界的翻译模块。例如，本章采用的服务支持某个字段，适配器就明确怎样发送；不支持某种能力，就报告不能采用，而不是假装已经处理。它不需要神秘的新框架。

看一条用户取消的概念流程：

```mermaid
sequenceDiagram
    participant U as 界面
    participant A as 应用调用层
    participant P as 协议适配器
    participant M as 模型服务
    U->>A: 提交题目
    A->>A: 建立任务与尝试记录
    A->>P: 交给具体协议处理
    P->>M: 提交服务请求
    M-->>P: 返回部分文字
    P-->>A: 保存的文字与当前协议观察
    A-->>U: 显示正在回答
    U->>A: 请求取消
    A->>P: 请求停止本地读取或取消调用
    A-->>U: 标记已取消，保留部分文字
    Note over P,M: 远端是否已停止，需要另外的服务证据
```

这张图规定的是职责，不是一段已经运行的取消实现。尤其最后一步：应用处理了取消，不等于它已经知道GPU工作或服务缓存何时结束。

后面加入课程卡与工具时，它们也会有自己的执行边界。本章先不执行工具；不能因为模型输出了“已保存”，就画一根箭头当作文件真的已经写入。

### 1.2 任务相同，尝试可以不同

假设应用接纳梯度题，给它一个任务编号：

```text
task_id = learn-demo-01
task_revision = 1
```

`task_id`回答“我们在处理哪件事”。`task_revision`回答“这件事依据的是哪一版输入、准则和预算”。本章只使用版本1，先避免在重试中同时修改条件。

第一次连接失败后，若应用规则允许再试，可以保留同一个任务与修订，却建立新的尝试：

| 对象 | 第一次 | 第二次 |
|---|---|---|
| 任务 | `learn-demo-01` | `learn-demo-01` |
| 修订 | 1 | 1 |
| 尝试 | `learn-demo-01/a1` | `learn-demo-01/a2` |
| 预分配的客户端请求关联ID | `rq-demo-01` | `rq-demo-02` |

一次尝试可能在提交HTTP之前就失败，所以**尝试数量不等于已经发出的HTTP请求数量，更不等于已经完成的生成数量**。

这些短编号只是便于纸面核对。真实程序要使用适合其范围的唯一编号，避免不同任务混在一起。现有Lab80会为每次调用生成新的请求ID，但并没有上表里的任务级状态机；这张表是本章给外层应用设计的记录。

如果学习者把学习率从0.1改成0.2，再点击提交，就不能把它藏进版本1的“相同请求重试”。可以建立新修订，也可以建立一个新任务；本章采用较容易追踪的后一种做法，为修改后的问题建立新`task_id`。

反过来，两次题文逐字相同，也不自动成为同一个任务。学习者可能就是希望新问一次。文本相同只是输入事实，任务归属还要看应用实际接纳的动作。

### 1.3 服务返回的ID，不要替它编造

客户端请求ID是在本地分配的，可以在发送时放进HTTP头`X-Request-Id`。服务响应里还可能出现两个不同身份：

- 响应头中的请求关联ID。
- Chat响应正文中的`id`。

在第十三编固定的vLLM版本与配置中，传入的请求ID可以进入响应头，正文ID通常还带`chatcmpl-`前缀。因此，一种正常纸面例子是：

```text
发送 X-Request-Id: rq-demo-02
收到响应头 X-Request-Id: rq-demo-02
收到响应正文 id: chatcmpl-rq-demo-02
```

这是已有具体协议下可对应的一种关系，不是要求任何服务都逐字回显。未传请求头、未开启相应响应头功能或在不同阶段出错时，能收到的身份都可能不同。[固定版本的响应头处理](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/serve/middleware/x_request_id.py#L20)、[生成ID取值](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/serve/engine/serving.py#L116)、[Chat正文前缀](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/openai/chat_completion/serving.py#L281)

因此应用保存三处原值，而不是自己把它们统一改成一个看着整齐的字符串：

```json
{
  "origin": "authored_example",
  "executed": false,
  "client_request_id": "rq-demo-02",
  "response_header_request_id": "rq-demo-02",
  "response_id": "chatcmpl-rq-demo-02"
}
```

如果根本没有收到响应，后两项应为`null`。不能先按照习惯拼好`chatcmpl-...`，再把它当成服务器真的返回过的证据。

### 1.4 有编号，只能说明能关联，不代表不会重复执行

任务编号帮助我们把两次尝试放在一起，请求ID帮助我们对照一次服务调用。它们本身都没有提供服务端去重。

第二次发送时，即使故意重复第一次的ID，也不能据此认为服务器会接着旧回答继续写，更不能保证只计算一次或只计费一次。要实现去重，需要服务明确支持相应语义并提供相应证据；本章没有给未知服务创造一个这样的功能。

将来若学习助手还会“把答案写入作业记录”，那又是一项有副作用的业务操作。它需要自己的操作身份与执行证据。生成请求是否结束，与作业记录是否已经写入，不应该由同一个笼统的`success`字段代替。

先把这些编号分开，后面遇到失败时才有机会问清：是同一任务的哪次尝试，已经提交了什么，收到了哪一份响应，还有哪一步没有证据。

## 2．先写清要交付什么，再组装一次请求

### 2.1 一道完整题目，还需要明确的交付要求

回到开头的题目。它要求三件事：当前位置梯度、一步更新的过程与结果、是否已经到最低点。

对这份固定输入，可以事先写好检查准则：

| 题目明确要求 | 本题对应的检查 |
|---|---|
| 当前位置梯度 | 给出4，或说明导数$2w$在$w=2$处为4 |
| 一步更新算式和结果 | 给出$2-0.1\times4=1.6$，等价的文字过程也可 |
| 是否到最低点 | 说明最低点是$w=0$，本次更新还没有到达 |

回答只写“1.6”，有正确终值，却没有完成其余要求。回答流畅地说“已经到最低点”，也不能因为语气确定就通过。

这里的检查准则来自题目本身，不是临时增加的暗分。我们也没有要求必须使用某一句话、某种Markdown格式或JSON输出。对开放回答，可以接受含义等价的表述，同时保留实质矛盾。后面专讲结构化输出时，才会把格式约束单独引入。

准则由应用和检查者持有。是否把准则原文额外加入模型消息，会改变实际输入，必须另有明示决定；本例没有这样做。我们发送的就是下面保存的两条消息，不在评分时偷偷假定模型还见过其他说明。

### 2.2 应用内部的“信封”包含什么

应用要处理的不只有模型参数，还有任务归属、预算与交付准则。可以用一个内部对象把它们放在一起，称为**应用信封**（envelope）。

下面是本例完整的纸面信封。`adapter_contract`是我们为这份设计起的版本名，不代表仓库里已经有这个名称的SDK实现。

```json
{
  "origin": "authored_example",
  "executed": false,
  "task_id": "learn-demo-01",
  "task_revision": 1,
  "adapter_contract": "local-vllm-text-n1-design-v1",
  "messages": [
    {
      "role": "system",
      "content": "你是一名中文学习助手。请按题目给定条件解释，不省略题目要求的计算。"
    },
    {
      "role": "user",
      "content": "给定f(w)=w²，当前w=2，学习率为0.1。请写出当前位置梯度、一次普通梯度下降的更新算式和结果，并说明这一步是否到达最低点。"
    }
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

`generation`沿用前面固定本地服务的模型别名与生成设置：一次只取一份普通文字候选，关闭thinking，不使用工具。`n=1`是这次请求的候选数，不是说整个服务只能接一个用户。

`control`属于应用自己的约定。总预算12秒管的是从应用接纳任务到作出交付决策；单次socket等待目标上限是4秒；最多两次尝试，只有预定的、已证明未发送的临时失败才允许补试。后面会展开时间与重试条件，现在先看到：这些值不会因为写进一个JSON对象，就自动变成底层HTTP库或模型服务已经实现的能力。

尤其`max_completion_tokens=128`与`deadline_seconds=12`不是同一种预算。前者按采用服务的语义约束生成token数量，后者是外层任务的等待与决策边界。它们不能互相换算成一个未经测量的保证。

### 2.3 不要把整个信封POST给模型服务

模型服务需要收到消息和它支持的生成字段，不需要知道本地`task_id`，也不会替应用执行`control`里的重试规则。

本例适配器的组装规则只有两步：取出`messages`；将`generation`里的各项放到同一个HTTP JSON顶层。给定信封中没有同名键冲突，因此纸面组装后的完整请求体是：

```json
{
  "messages": [
    {
      "role": "system",
      "content": "你是一名中文学习助手。请按题目给定条件解释，不省略题目要求的计算。"
    },
    {
      "role": "user",
      "content": "给定f(w)=w²，当前w=2，学习率为0.1。请写出当前位置梯度、一次普通梯度下降的更新算式和结果，并说明这一步是否到达最低点。"
    }
  ],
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
}
```

这是刚才信封的请求体展示，并未发送。为了让请求体本身符合所采用的服务字段，没有将教学用的`origin`与`executed`塞进去；它们保留在外层讲解记录中。

下面这张表可以防止“看起来都是JSON”造成的误用：

| 内容 | 去哪里 |
|---|---|
| `messages`及采用的生成字段 | 按具体协议放进HTTP请求体 |
| 当前尝试的`client_request_id` | 按已核协议放进`X-Request-Id`请求头，同时本地保存 |
| 任务编号、修订、准则与等待预算 | 应用内部记录，不作为模型参数发送 |
| 地址、凭据等连接配置 | 由可信运行配置提供，不从模型输出里取得 |
| `origin`、`executed` | 当前教学材料的来源标记，不属于服务接口 |

Lab80接收的是服务请求体这一层，不是上面的应用信封。把整份信封交给它，不会自动获得任务状态、总预算与内容检查。

这里也没有SDK调用层的`extra_body`包装。`top_k`等扩展字段直接位于发送JSON的顶层，是我们采用的固定协议方式。换用另一个SDK或服务时，外层函数参数怎么写、真正网络正文怎样组装，要分别核对，不能只看它也用了“Chat”这个名字。

### 2.4 先说明适配器能处理什么

如果应用要求的能力超过适配器范围，最容易发生的错误是悄悄丢字段，再把收到的内容当作完整结果。

因此本例先列一份有限能力清单：一份候选、普通文本、非thinking、无工具、无自动续接。适配器应当在采用范围外明确报告`adapter_unsupported`，而不是把工具调用改写成普通答复，或者忽略第二份候选后说全部处理完了。

`adapter_unsupported`是本章设计给应用的原因标记，不是Lab80现有`status`里的一项。现有客户端在遇到它不能处理的响应结构时，会按自己的错误路径留下记录；外层程序要保留这个原始状态，再说明自己的能力判断，不能回写一份不存在的历史字段。

同样，消息里的`system`角色与`enable_thinking=false`也不能脱离模板和服务版本解释。我们已经在[服务章](/zh-cn/course/13-inference-deployment/model-service)固定过一条可说明的路径；本章沿用它，不借一份字段名清单保证所有厂商都接受、都采用相同含义。

第一次尝试与第二次尝试如果属于同一修订，消息和生成设置都保持原样。第二次是重新提交同一任务输入，不是自动续接第一次显示的半句话，也不是偷偷改提示让回答变容易。是否重发，要由应用根据上一条的证据决定。

## 3．把收到的东西变成有证据的结果

### 3.1 200、半句文字和结束标记，各能说明什么

假设服务已经返回HTTP200，界面显示出“导数为2w”。现在能够确认：客户端收到了响应头，并解析出了一段文字。

还不能确认的是：文字是否完整、协议是否正常结束、题目三个要求是否都已完成，以及应用是否仍允许交付。例如，用户可能已经点了取消。

Lab80保留的协议状态，正是为了区分这些情况。这里只读它现有的约定，不再重写SSE分帧算法：

| 保存的协议状态 | 在本客户端里表示什么 |
|---|---|
| `completed_stop` | 取得`stop`终止信息；流式还收到`[DONE]`，未观察到错误 |
| `completed_length` | 协议读取结束，但终止原因是达到生成长度预算 |
| `incomplete` | 没有取得所要求的完整终止信息，或终态超出采用范围 |
| `server_error` | 响应内容中取得服务端`error`，不能被随后`[DONE]`抹掉 |
| `http_error` | 按客户端路径读完了非200响应；实际HTTP状态与错误体另存 |
| `client_stopped` | 触发了客户端指定的本地停止条件 |
| `client_interrupted` | 客户端处理到用户中断，例如Ctrl+C |
| `client_error` | 客户端捕获超时、HTTP读取、解析等采用范围内的异常 |

这些是一次尝试的记录，不是模型能力标签。Lab80的退出码0覆盖前两项，也仍不证明答案正确。

收到第一段文字时，尝试可能还在进行，不能提前将它记成`incomplete`。若HTTP读取正常结束，却没有取得所需的生成结束信息，才落到相应的不完整状态；若读取过程本身抛出被捕获的异常，则可能保存为`client_error`。两条路径都能保留部分文字，却不是同一个协议事实。

同样，`[DONE]`只是采用流协议的结束标记。一个流先返回服务错误、再发出`[DONE]`，不会因为最后那行看起来正常就变成成功。终止块也可能带最后一段内容，不能为了先看停止原因而丢掉文字。[Lab80所属的服务与客户端约定](/zh-cn/course/13-inference-deployment/model-service)

非流式没有这条SSE结束标记，要按非流式响应对象检查。不能拿流式缺不缺`[DONE]`，去判断一份普通JSON回答是否完整。

### 3.2 内容检查与协议观察，分开保存

现在假定我们收到了完整的`completed_stop`。接下来才检查它有没有完成题目。

本章给内容检查设置四种状态：

| 内容状态 | 含义 |
|---|---|
| `not_checked` | 尚未做这次检查，不知道是否通过 |
| `pass` | 按本次任务明确的准则检查通过，没有与任务要求冲突的实质错误 |
| `fail` | 已检查，能够指出不满足的要求或实质矛盾 |
| `cannot_judge` | 已尝试检查，但当前证据或检查能力不足以作出通过/不通过判断 |

例如，一份完整回答写“梯度为4，一步到1.6，所以已经到达最低点”，协议可以正常结束，内容却不通过最后一条准则。

另一份回答有完整推导，但我们还没查看它，状态应是`not_checked`，不能因为看起来长就先填`pass`。如果检查器不能理解一种写法，也不能仅凭自己的解析失败就宣布数学错误；应保留检查失败或判断不足的原因。

下面这段是本题的一份**作者给定答案**，用来展示如何逐项检查：

> 导数为2w，当前位置的梯度是4。一次更新是w'=2-0.1×4=1.6。最低点在w=0，所以这一步还没有到达最低点。

三项都满足，于是纸面检查为：

```json
{
  "status": "pass",
  "method": "authored_manual_demonstration",
  "criteria": [true, true, true]
}
```

这个检查并不是模型为自己打分，也不代表本章已经实现了能判断任意中文回答的自动评分器。真实应用采用规则、人工或模型裁判时，需要另外保存它的输入、版本、判断与不足；我们在[任务评测](/zh-cn/course/14-evaluation-reliability/designing-task-evaluation)和[模型判卷](/zh-cn/course/14-evaluation-reliability/checking-model-judges)中已经区分过这些证据。

完整拒答同样是一段可能合法结束的文本。它是否满足任务取决于题目，不能因为出现拒答就制造一个HTTP错误，也不能因为它完整结束就判本题通过。

### 3.3 应用最终决定的，是这件任务能否交付

最后一层是应用状态。它回答“现在应该怎样向学习者呈现这件事”，不覆盖前两层的原记录。

本章设计使用：

- `pending`：任务已接纳，还没有开始处理。
- `running`：正在尝试、等待，或检查尚未完成。
- `delivered`：满足本例的交付规则，已经作出交付决定。
- `failed`：本次任务不能按规则交付，保存具体原因。
- `cancelled`：应用已经处理取消，不再为该任务安排后续尝试或正常交付。
- `deadline_exceeded`：任务交付预算已到，保留已有结果与时间边界。

为便于排错，我们先选一条保守规则：只有协议为`completed_stop`、内容检查为`pass`、没有先行取消，并且检查完成时仍在任务截止点之前，才标记为`delivered`。

`completed_length`在本教学应用里不作为正常交付，即使它的文字碰巧已经足够完整。原因是我们选择把“触及生成预算”单独显式处理；这是一条应用政策，不能反过来说所有`length`回答都错误。若某个产品决定允许经检查的长度终止回答交付，需要明确改政策，而不是静默把`length`改写成`stop`。

三层状态可以这样并列：

| 给定情况 | 协议观察 | 内容检查 | 应用判断 |
|---|---|---|---|
| 正常结束，尚未核对题目 | `completed_stop` | `not_checked` | 仍等待检查，不宣布交付 |
| 正常结束，声称1.6已是最低点 | `completed_stop` | `fail` | 不按成功任务交付，记录内容失败 |
| 达到长度上限，缺更新过程 | `completed_length` | `fail` | 记录长度终止及内容缺项 |
| 正常结束并通过，但取消已经先处理 | `completed_stop` | 可以保留后来的检查 | 仍是`cancelled`，不由迟到答案改回成功 |
| 正常结束、检查通过且仍在预算内 | `completed_stop` | `pass` | 才能是`delivered` |

只用一个`success=true`，会把这些事实压扁。协议完整、内容通过、应用允许交付，恰好都成立时才能汇成一次成功的应用决定；其中任意一项缺少证据，都应保留缺口。

### 3.4 `client_error`为什么不能证明“没有发出去”

一个容易写出的重试规则是：“遇到客户端错误，就再来一次。”问题在于，Lab80的这个错误类别没有告诉我们请求已经走到哪里。

现有源码在一次调用中，依次尝试提交请求、取得响应头、读取并解析响应。它将所捕获的`OSError`、`HTTPException`和`ValueError`统一记录为`client_error`。因此，连接阶段失败可能得到这个状态；已经完整接收响应、随后JSON解析失败，也可能得到同一个状态。

第二种情况显然不能被解释成“服务器没收到请求”。错误被谁捕获，与服务端已经做过什么，是不同的问题。

为了让外层应用作出更有依据的决定，本章另设计一个字段：

| `submission_evidence` | 使用条件 |
|---|---|
| `not_sent_proven` | 控制流程有明确证据，这次尝试没有执行发送请求的步骤 |
| `may_have_been_sent` | 发送可能已经开始，但尚无足够证据确认服务响应；不得因随后异常回退成“未发送” |
| `response_received` | 实际取得了服务响应证据；仍不等于完整生成或资源清理已结束 |

这不是从Lab80的错误字符串里就能恢复的字段。若适配器想提供更细的提交证据，必须明确区分并记录有关阶段。仅在现有`client_error`旁边猜填`not_sent_proven`，会制造它本来没有提供的信息。

例如，纸面主例另给出一项前提：第一次尝试在连接阶段失败，而且控制流程确认尚未进入请求发送步骤。于是这条**假设记录**可以写`not_sent_proven`。如果只有“连接错误”或“超时”四个字，却没有这项证据，就不能照抄这个结论。

工程上，超时也不提供远端未执行的证明；重复调用仍可能重复占用资源。AWS的这份工程文章强调了这种区别，但没有替任何模型服务给出收费或取消保证。[Timeouts, retries, and backoff with jitter](https://d1.awsstatic.com/builderslibrary/pdfs/timeouts-retries-and-backoff-with-jitter.pdf)

错误记录最好再分两栏：`observed_stage`写在哪里发现问题，`root_cause`写能够确认的原因。例如在读取响应体时超时，能记录读取阶段和超时类别；根因可能仍为`unknown`，不能直接写成模型算错、服务器过载或网络一定断了。

### 3.5 一份完整结果怎样同时保留两次尝试

现在给主例补上一组纸面事件：第一次有明确未发送证据而失败；第二次重新提交相同输入，取得前面那段完整正确答案。应用在接纳后的9.5秒完成内容检查，未观察到取消，总交付预算为12秒。

这些时刻是给定的例子，不是服务延迟测量；后面再解释等待预算怎样覆盖各阶段。此处先看结果怎么保存。下面的JSON是一份完整的应用层讲解记录，不是服务直接返回的格式，也不是Lab80现有`result.json`：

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

这份记录保留了第一次失败，而不是只留下第二次成功。`chosen_attempt_id`明确指出交付文本来自哪里；任务层与尝试层的答案应能对应，不能事后拼一段更好的答案替换原始输出。

本例有两次执行尝试，只有第二次被假设为实际发出HTTP。不能据此说发生了两次模型生成，也不能按ID数量填一笔费用。

第二次协议完成，却假定没有收到usage，因此`usage`仍是`null`。客户端没有账单证据，`billing`也为`null`。`null`表示没有这项报告，不是0 token或免费。即使拿到了服务token计数，它也不自动包含计费规则。

由于根本没有真实网络返回，本例的原始体路径与SHA同样为`null`，不会为了让记录完整而编一个哈希。`server_cleanup_observed=false`也保留了边界：看到了协议结束，仍没有实际观测服务资源清理。

### 3.6 部分文字、原始体与保存失败，不能互相替代

为了描述文本的当前证据，应用可以另用三个简单值：

- `none`：没有解析出的文字。
- `partial`：有文字，但没有取得允许称为协议完整的结果。
- `protocol_complete`：按采用协议取得完整结果，包括明确区分的`stop`或`length`；内容对错仍另查。

这样，`completed_length`可以同时配`text_state=protocol_complete`与内容`fail`：协议结束了，不代表题目写完了。字段名中的“完整”必须说明指哪一层。

真实调用还要保留接收到的原始材料。Lab80已经提供了一条有限路径：保存请求、响应头、HTTP库交出的响应体、已解析文字及结果状态。应用可以引用这些文件的路径与校验值，再在外层补任务归属和内容检查，而不用改写原文件来迎合最终判断。

`response.body`与`answer.txt`也不保证总停在完全相同的位置。一次底层读取可能带回后续多个事件，而客户端在解析某个内容事件后决定停止；保存的字节因此可能比最终展示文字更靠后。不能从文件长度差直接判定文本遗漏，先看停止与解析边界。

保存本身也可能失败。程序已经在内存里得出`cancelled`或`delivered`，不等于这个决定一定写到了磁盘。现有Lab80保存了它所处理的普通错误与中断路径，但不能由一个`finally`就推导出断电、磁盘写入失败或任意异常下都有事务保证。

因此应用需要分别记录任务决定与证据保存情况。记录未能保存时，要告诉使用者缺了什么，而不是宣称“已有完整记录”后悄悄丢失。原始文字还可能包含学习者资料；分享用的删改副本也应与原体分开，不能把脱敏后的字节继续称为未经修改的网络响应。

到这里，我们已经能够区分任务、一次尝试、协议观察、内容判断和应用决定。接下来设置等待与重试规则时，要依靠这些分开的事实，而不是只盯着最后一行报错。
