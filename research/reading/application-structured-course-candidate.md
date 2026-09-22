---
id: course-structured-output
title: 让回答成为程序能检查的数据
description: 从一张学习记录卡开始，把原始回答、JSON、字段合同与事实核对分开，理解结构化输出能保证什么，以及程序还需要检查什么。
kind: course
part: 第十五编 · 把模型接成能用的学习助手
order: 1503
prerequisites:
  - id: course-organizing-prompts
    title: 把任务说明、例子和资料放对位置
    link: /zh-cn/course/15-applications/organizing-prompts
related:
  - course-application-client
  - course-checking-answer-evidence
  - course-designing-task-evaluation
goals:
  - 分清JSON语法、接收端政策、字段合同与材料支持各自检查什么
  - 为学习记录写出可以逐项解释的JSON Schema 2020-12
  - 沿错误出现的位置说明哪些层已检查、哪些还未检查
sources:
  - title: The JavaScript Object Notation (JSON) Data Interchange Format
    url: https://www.rfc-editor.org/rfc/rfc8259.txt
    version: RFC8259，2017年12月；采用JSON语法、对象成员名与实现范围的区分
  - title: JSON Schema Core
    url: https://www.ietf.org/archive/id/draft-bhutton-json-schema-01.txt
    version: 2022-06-10固定草案，2020-12方言；采用断言、对象属性与条件子schema的有限小节
  - title: JSON Schema Validation
    url: https://www.ietf.org/archive/id/draft-bhutton-json-schema-validation-01.txt
    version: 2022-06-10固定草案；采用type、enum、const、minimum、minLength及required
  - title: jsonschema — Schema Validation
    url: https://python-jsonschema.readthedocs.io/en/v4.26.0/validate/
    version: 4.26.0；采用Draft202012Validator的schema检查与实例验证接口
---

<!-- 制作记录，正式接入时移除：2026-09-22恢复后的阶段稿，只完成第1至3节。第4至8节、六题详解、Lab85实现与全章独立审校尚未完成，不进入正式目录。此稿例子全部是作者编写的数据，不是模型输出。Schema独立候选文件为application-structured-study-step-v1.schema.json。 -->

# 让回答成为程序能检查的数据

学习助手回复：“这一步的梯度是4，更新以后也是4。卡片没有写批大小。”

人能看懂。可是，页面上有三个格子需要分别显示“梯度”“更新后的参数”“批大小”。程序应当从这句话的哪个位置取数？两个4分别填在哪一格？如果下一次回答改成“参数从5变成4”，用正则表达式取第一个数字，就会把5当成结果。

我们可以先约好字段，让程序按名字取值。这个办法确实能解决一部分问题，但它也带来一个新的错觉：看见排得整齐的JSON，就以为答案已经可靠。

这一章仍用上一章的卡片。先把取字段的问题解决，再逐层查看：什么只是格式对了，什么还需要材料、算式和实际结束状态才能判断。

## 1．把一句答复交给程序以前

### 1.1 这次要交付的是一份固定的数据

完整材料只有下面这张卡：

```text
记录卡 C01（card-v1）：
这份小练习采用L(w)=(w−3)²，初值w=5，学习率0.25。没有记录批大小或数据来源。
```

先用纸笔做一次。损失函数的导数是：

$$
\frac{dL}{dw}=2(w-3).
$$

把当前位置 $w_0=5$ 代入，梯度为 $g_0=2(5-3)=4$。普通梯度下降沿梯度的反方向走一步，步长由学习率 $\eta=0.25$ 控制：

$$
w_1=w_0-\eta g_0=5-0.25\times4=4.
$$

这两个4有不同的含义。$g_0$ 描述当前位置的斜率，$w_1$ 是执行一次更新后的参数。它们这次恰好相等，程序仍应把它们放在不同字段里。

我们把任务写成新版本的要求：

```text
任务 STRUCT-C01

依据记录卡 C01（card-v1），计算一次普通梯度下降。
返回一个JSON对象，包含且只包含以下七项：
schema_version、material_id、material_version、gradient、updated_w、calculation、batch。

schema_version使用study-step-v1。
gradient保存当前位置梯度；updated_w保存更新后的w。
calculation写出供人核对的梯度和更新算式。
batch说明当前材料是否足以确定这次练习的实际批大小。
不能确定时，用unknown和null表示，并写明还应补什么记录。
不要借其他示例或常见训练设置替当前卡片补事实。
```

`STRUCT-C01` 是这次任务的编号；`C01/card-v1` 指定材料；`study-step-v1` 指定回答的数据合同。三者不同：换一张卡片可以继续用同一份字段合同，改字段含义则应重新考虑合同版本。

上一章的任务允许自然语言回答。这次新增固定字段，完成条件变了，因此另起任务编号。不能拿上一章已经给出的自然语言答案，事后按新合同判它“JSON不合格”。

下面是作者写的一份参考对象，用于讲解和后面的公开离线样例。它不是一次模型调用的结果，也不应作为答案偷偷放进待评测的请求。

```json
{
  "schema_version": "study-step-v1",
  "material_id": "C01",
  "material_version": "card-v1",
  "gradient": 4,
  "updated_w": 4,
  "calculation": "梯度为2×(5−3)=4；更新为5−0.25×4=4。",
  "batch": {
    "status": "unknown",
    "value": null,
    "needed_record": "本次实际批量设置或相应批次记录"
  }
}
```

`calculation` 是写给读者看的、可以核对的算式说明。我们能检查这段文字是否成立，却不能据此声称已经看到了模型内部的完整计算过程。

### 1.2 花括号里面有值，网络上传来的仍然是文本

用编辑器打开这份JSON文件，你看到的是字符。接收端先按照字符编码把字节读成字符串，再把JSON字符串解析成程序里的值。Python解析这份对象后，最外层是字典，`batch` 的值也是字典，`null` 对应 `None`。

可以把接收过程画成几步：

```text
保存原始字节
    ↓ 按约定编码读取
原始回答字符串
    ↓ JSON解析及明确的接收政策
程序里的值
    ↓ 字段合同检查
符合规定结构的对象
    ↓ 当前材料、计算要求与说明核对
这次任务能否采用的答案
```

“JSON解析”和“字段合同检查”不是同一个动作。解析器能把 `{"updated_w":"四"}` 读成字典，合同仍然可以要求 `updated_w` 必须是数字。

也不要一收到文本，就丢掉它、只保存解析后的字典。原文里的重复字段、数字写法和截断位置，可能在转换时丢失。要解释一次失败，必须能回到收到的原始回答。

前一章的调用状态也仍然存在。上面画的是内容检查路线，不是完整服务状态机；“服务正常结束”与“内容可采用”需要分别记录。到第6节，我们再把两条线合在一起。

### 1.3 未知、没有这个字段和零，是三种情况

观察下面三个 `batch` 片段。它们用于比较值的含义，不是完整的七字段回答。

```json
{"status":"unknown","value":null,"needed_record":"本次实际批量设置"}
```

这份合同中，`null` 表示暂时没有可填写的批大小。它没有断言批大小为0。

```json
{"status":"unknown","needed_record":"本次实际批量设置"}
```

第二段连 `value` 字段都没有。调用者无法知道这是忘了写字段，还是想表达未知。因此我们要求字段必须存在，再用 `null` 表达未知。

```json
{"status":"known","value":0,"needed_record":null}
```

第三段声称已经知道批大小，并填了0。它不是第一段的简写；本章的字段合同还会要求已知批大小是正整数，从而拒绝这个值。

设计字段时，要先决定每种值表示什么，随后才有办法写检查规则。名字看起来熟悉，不代表不同调用者会自动赋予它相同含义。

## 2．能解析，究竟过了哪一道关

### 2.1 JSON先解决“怎样写成一个值”

JSON可以表示对象、数组、字符串、数字、布尔值和 `null`。对象里用双引号写成员名，用冒号连接名称和值，用逗号分开成员。布尔值写成小写 `true` 和 `false`。这几条与我们写Python字典的习惯接近，但并不相同。

下面每一行都是一个独立例子：

| 原始文本 | JSON语法这一层 | 对本章任务还缺什么 |
|---|---|---|
| `{"gradient":4}` | 合法对象 | 还缺其他必填字段 |
| `{'gradient':4}` | 不合法，成员名用了单引号 | 解析失败，后续字段检查尚未进行 |
| `{"gradient":4,}` | 不合法，最后留下了逗号 | 同上 |
| `42` | 合法数字 | 顶层不是任务要求的对象 |
| `null` | 合法值 | 顶层不是任务要求的对象 |
| `{"gradient":4}{"updated_w":4}` | 不是一个完整JSON值 | 不能把第一段取出来就声称检查了整个回答 |

RFC8259的顶层是一个JSON值，不限定为对象。本章要求最外层有花括号，是我们比JSON语法更窄的任务要求。[RFC8259 §2–4](https://www.rfc-editor.org/rfc/rfc8259.txt) 定义了这里用到的语法与对象规则。

如果模型回答“结果如下：”再接一份JSON，整段回答同样不是本任务要求的一个JSON文本。为了让示例看起来成功而自动截取第一个花括号块，会把原始格式失败隐藏起来；嵌套对象、字符串中的花括号也会使这种截取更加含糊。

界面可以另外提供友好的说明，但程序应清楚自己检查的是完整原始回答，还是经过另一项明确处理后得到的候选数据。两者的身份与检查结果需要分开。

### 2.2 重复名字为什么要在转换时留下证据

假设收到：

```json
{"updated_w":4,"updated_w":5}
```

两项都叫 `updated_w`，一个说4，一个说5。RFC8259建议对象成员名唯一，并指出接收实现面对重复名字可能有不同表现。这里不能把“建议避免”改写成“语法绝不允许”。

学习助手需要一个明确的更新结果，因此本章采用更严格的接收政策：**同一对象中出现重复名字，就拒绝这份回答。** 这是我们为避免歧义作出的选择。

如果先让某个解析器保留最后一项，字典里可能只剩 `{"updated_w":5}`。此时再检查键是否重复，已经晚了：字典里的名称没有重复，原文里的两项却确实冲突。检查需要发生在成员对尚未被合并的时候。

还要比较转义处理后的名称：

```json
{"updated_w":4,"\u0075pdated_w":5}
```

`\u0075` 表示字母 `u`，所以这里的两个名字也相同。对原文做简单字符串搜索，未必能识别这种情况。我们需要解析器提供的成员对，而不是凭字符长相猜名称。

一份数据若同时有重复键和其他语法错误，也不能因为先发现重复键，就声称其余文本已经满足JSON语法。报告应说明实际检查到哪里；只发现了第一个失败时，不替未完成的检查填写“通过”。

### 2.3 不合法的数字写法，与接收端装不下的数字

下面三段仍然分别看：

```text
{"gradient":NaN}
{"gradient":1e400}
{"gradient":"4"}
```

第一段中的 `NaN` 不是标准JSON允许的数字字面量。某些解析器允许额外写法，默认调用一次解析函数能成功，并不自动证明输入符合标准JSON。本实验必须把接受哪些写法说清楚。

第二段不同。`1e400` 是十进制指数形式，表示 $10^{400}$，符合JSON数字语法。若接收端把小数和指数读成普通有限精度浮点数，转换结果可能超出它能表示的有限范围。随后拒绝这个结果，是本地数值范围政策，不能倒过来说指数写法本身非法。

第三段也是合法JSON，但 `"4"` 是字符串。它能够被解析，不等于能通过要求数字的字段合同。把字符串偷偷转换成4，会掩盖一次类型错误；如果产品确实允许转换，就应在另一个版本的合同中规定转换范围并保留原值。

由此至少要区分三件事：原文数字语法是否允许、采用的数值表示能否保存它、该字段是否允许这种类型。本章的计算只用能够清楚手算的小数字；不把解析成功当作任意精度保证。

### 2.4 为什么不能只留下一个“失败”

考虑顶层文本 `42`：它过了解析关，却没有满足对象合同。再考虑 `{"gradient":4,}`：它还没有形成解析值，根本没有进入字段检查。

若两条记录都只写 `success:false`，排错的人看不到区别，也难以决定该改哪一部分。我们会分别保存解析、接收政策、Schema、自动业务检查和人工核对的状态。后面的层没有执行，就记 `not_checked`，意为“还没检查”，不把它解释成“已经检查并失败”。

这也影响统计。十份回答中有三份无法解析，就不能把后面的字段检查说成已经对十份解析对象逐个做过。保留每层实际到达的范围，才能回答“错误发生在哪里”。

## 3．为字段写一份完整合同

### 3.1 被检查的数据，与写检查规则的数据

现在我们已经能取得一个解析值，但程序仍然不知道应有哪七项，也不知道 `unknown` 应当搭配 `null`。

JSON Schema让我们把这些要求写成一份可交给验证器的结构说明，通常简称 Schema。这里有两份不同的数据：

- **回答对象**：需要被检查的数据，规范中称为实例（instance）。
- **Schema**：描述允许哪些回答对象的规则，它本身也可以用JSON表示。

“Schema是合法JSON”只说明规则文件能够被解析。“回答符合Schema”才是在用规则检查回答。验证器还提供对Schema本身的检查，用来发现不符合相应规范的规则写法；这第三种检查同样不能证明规则完全表达了作者的意图。

我们采用JSON Schema 2020-12。下面是完整合同，没有省略号；它与开头的七字段回答配套。

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "学习记录的一次更新：study-step-v1",
  "type": "object",
  "required": [
    "schema_version",
    "material_id",
    "material_version",
    "gradient",
    "updated_w",
    "calculation",
    "batch"
  ],
  "additionalProperties": false,
  "properties": {
    "schema_version": {
      "const": "study-step-v1"
    },
    "material_id": {
      "type": "string",
      "minLength": 1
    },
    "material_version": {
      "type": "string",
      "minLength": 1
    },
    "gradient": {
      "type": "number"
    },
    "updated_w": {
      "type": "number"
    },
    "calculation": {
      "type": "string",
      "minLength": 1
    },
    "batch": {
      "type": "object",
      "required": ["status", "value", "needed_record"],
      "additionalProperties": false,
      "properties": {
        "status": {
          "type": "string",
          "enum": ["known", "unknown"]
        },
        "value": {
          "type": ["integer", "null"]
        },
        "needed_record": {
          "type": ["string", "null"]
        }
      },
      "if": {
        "required": ["status"],
        "properties": {
          "status": {"const": "unknown"}
        }
      },
      "then": {
        "properties": {
          "value": {"type": "null"},
          "needed_record": {"type": "string", "minLength": 1}
        }
      },
      "else": {
        "properties": {
          "value": {"type": "integer", "minimum": 1},
          "needed_record": {"type": "null"}
        }
      }
    }
  }
}
```

这份规则第一行的 `$schema` 声明采用哪种Schema方言。它是规则文件的元信息，不是要求模型回答里再加一个 `$schema` 字段。回答的 `schema_version` 则是我们自己的合同版本，两者不要互换。

`title` 帮助人识别规则，没有用它判断答案对错。具体检查来自后面的断言和子规则。这里的规则写法依据 [Core的对象与条件规则](https://www.ietf.org/archive/id/draft-bhutton-json-schema-01.txt) 和 [Validation的类型、值与必填字段规则](https://www.ietf.org/archive/id/draft-bhutton-json-schema-validation-01.txt)。

### 3.2 先看最外层：有、对、没有多出来

最外层的几个关键词分别负责不同问题：

| 写法 | 在这份合同中检查什么 | 单靠它不检查什么 |
|---|---|---|
| `"type":"object"` | 回答最外层必须是对象 | 对象里有哪些字段 |
| `required` | 列出的七个名字必须存在 | 字段值的类型和意义 |
| `properties` | 对实际存在的对应字段使用子规则 | 被列出的字段是否都出现 |
| `"additionalProperties":false` | 不接收未在这一层声明的额外字段 | 已声明字段的内容是否有依据 |

只写 `properties` 时，缺字段不会因为“我们在规则里提过它”就自动失败。反过来，只写 `required`，也不能防止把 `gradient` 填成 `null`。因此我们既列出必填字段，又逐项写值的规则。

`additionalProperties:false` 的 `false` 表示额外属性没有任何可接受的值；它不是要求额外属性必须填布尔值 `false`。如果回答多了一项 `"approved":false`，仍然属于额外属性，应该拒绝。

我们分别在根对象和 `batch` 对象里规定了额外字段政策。最外层的限制不会自动递归成所有内层对象的限制。每层有什么成员，应当在对应层写清楚。

这里还刻意让 `properties` 与 `additionalProperties` 位于同一个Schema对象内。以后学习组合规则时，不要把所有属性移进某个 `allOf` 分支，却以为外面的 `additionalProperties` 会自动寻找所有分支的声明；它的适用关系有明确的局部范围。

### 3.3 数字、整数和“至少一个字符”

`gradient` 和 `updated_w` 要求 `number`。因此数字4可以，字符串 `"4"` 不可以，布尔值 `true` 也不可以。Python中布尔值与整数有一些相等和继承关系，但这不能代替JSON Schema的类型规则。

对于已知批大小，我们选择 `integer` 并要求 `minimum:1`。`integer` 按数学值理解：小数部分为零的数字属于整数。因此1和1.0都能符合这一类型要求；1.5不符合。规则没有要求原始文本必须写成不带小数点的样子。

`minimum:1` 包含边界1，但它自己不等于“必须是整数”。类型要求和下界需要一起看。`batch.value` 的共同规则先允许整数或 `null`，再由分支缩小到当前状态允许的类型。

`calculation` 要求字符串且 `minLength:1`，其直接效果是拒绝空字符串 `""`。一个空格 `" "` 仍然有一个字符，所以能通过这个长度要求。一段错误的算式也可能很长；长度从来没有替我们检查求导是否正确。

同样，`material_id` 是非空字符串，Schema并没有证明材料真的存在，也没有证明这次拿到的材料就是 `C01`。它规定字段的形状；实际请求中的材料身份还要另外核对。

### 3.4 把unknown和known分开走一遍

看 `batch` 时，先检查共同部分：必须是对象，三项成员都要有，`status` 只能取 `known` 或 `unknown`，不允许多出来的键。

再看 `if`。它检查 `status` 存在且等于 `unknown`。条件成立，就应用 `then`；条件不成立，就应用 `else`。`if` 在这里负责选分支，不是单独宣布整个对象通过。

三种例子可以手工逐步判断：

| batch片段 | 共同规则 | 所走分支 | 分支结果 |
|---|---|---|---|
| `{"status":"unknown","value":null,"needed_record":"本次实际批量设置"}` | 符合 | `then` | 符合：未知值是null，也写了待补记录 |
| `{"status":"unknown","value":8,"needed_record":"本次实际批量设置"}` | 符合 | `then` | 不符合：此分支要求value是null |
| `{"status":"known","value":8,"needed_record":null}` | 符合 | `else` | 符合：8是正整数，待补项为null |

第三行很关键：它能通过这份Schema，但当前C01卡片并没有批大小为8的记录。因此“字段相互配合”与“材料支持这个说法”，是两种检查。下一节会把这个通过格式检查的错误答案继续向下追。

为什么 `else` 可以按 `known` 处理？因为共同规则已经把 `status` 限定为两个候选。若收到 `"status":"banana"`，它虽然不是 `unknown`，也不能因此被当成合法的 `known`；共同的 `enum` 仍然会失败。各层规则需要同时满足，选到了某条分支不能取消共同规则。

条件里显式写 `required:["status"]`，是为了让“是否存在这个字段”成为条件的一部分；外层也再次保证它是必填。不能把只有 `properties` 的条件误读成“字段必须存在”。`if/then/else` 在同一个Schema对象内配合，放进互不相干的子规则后不能隔空互相寻找。

### 3.5 规则文件本身也需要反例

假设我们把 `required` 拼成了 `requried`。JSON解析器只把它当一个普通的成员名，不会猜我们想写什么。Schema实现遇到不认识的关键词，也不一定会把整份规则判为非法。

所以，使用 [jsonschema 4.26.0的Schema检查与实例验证接口](https://python-jsonschema.readthedocs.io/en/v4.26.0/validate/) 时，应区分两个目的：`Draft202012Validator.check_schema` 检查规则是否符合相应元Schema，实例验证则拿具体回答逐条检查。即使第一项通过，仍需要用“缺一个必填字段”的样例确认那条要求确实生效。

我们给这份合同准备反例时，会针对明确的规则：缺 `batch.needed_record`、多一个根字段、把梯度改成字符串、把 `unknown` 的值改成8。也会故意保留两类能过格式检查的例子：批大小写成没有依据的8，或者数值正确而算式解释写错。

后两类不是要求Schema替人读懂所有事实，而是在提醒我们：下一层的材料核对和人工审阅不能省略。一个验证器返回“符合结构”，应用就应该把它理解成这句话实际说的范围。
