# TypeScript 译文中的一个类型问题

2026-12-10。核读范围见[九份逐篇笔记](easy-vibe-ts-20261210.jsonl)，固定在 [easy-vibe 原始版本](https://github.com/datawhalechina/easy-vibe/tree/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs)。[简中阅读记录](easy-vibe-root-22.jsonl)第 2 行是本次去重的依据。九份译文各有 637 行非空文字，合计 5,733 行，其中 3,033 行另读，2,700 行按顺序核对同文。英文逐行读，繁中对简中，其余七版对英文。只忽略空行和行首尾空白。[核验结果](easy-vibe-ts-20261210.json)中 `shared` 从本版行号指向对照版行号，未将译本增记为独立原创课。

## 先看声明，再检查注释

设想登记表原来要求填姓名。允许暂存草稿时可以不填，交回正式表时又要求填写。哪一步会让姓名变成数字？

九版这一段都将 `name` 声明为字符串，再对整个接口依次应用 `Partial` 和 `Required`。两次变化都针对键是否可省略。可对照 [TypeScript 手册的工具类型](https://www.typescriptlang.org/docs/handbook/utility-types.html#requiredtype)。逐版另建两个副本，各追加一次赋值。所有版本把字符串赋给 `RequiredUser["name"]` 都通过，改为数字 12 都在新增行收到 TS2322。原始代码块没有诊断，错误藏在编译器不检查的注释里。

| 注释中写的类型 | 译文与注释行号 |
|---|---|
| string | 英、德、法各 683 |
| number | 繁中、西、阿、越各 683，日 684，韩 682 |

简中第 683 行也写作 number。此处只补核简中对应文字，赋值检查覆盖上表九版。未改上游文件。

## 哪些诊断应分开读

九份译文共 225 个围栏。每版 21 个 TypeScript 围栏各自作为模块，另有两段提示词、一段命令、一段配置只作阅读。189 个模块中 81 个有诊断。每版均为 9 段、21 条。以英文版为例，诊断位置按首行围栏的下一行起算。

| 原文位置 | 复查方法 |
|---|---|
| 250 起 | 只读 id 被赋值是刻意设计的反例。分开检查同名 user 重声明以及接口合并带来的缺字段问题。 |
| 481 起 | 开启[下标访问检查](https://www.typescriptlang.org/tsconfig/noUncheckedIndexedAccess.html)后，507 行直接返回数组元素不能保证得到 T，需要明确越界约定。 |
| 562、576 起 | 独立模块看不到前文的 User。不能从这两段的 TS2304 推断原作者写错了属性名。 |
| 610、765 起 | 同一段保留两个函数体，适合先分出前后写法再理解其作用。 |

## 复跑

使用本项目清单对应的本地快照。以下命令将编译器放在忽略目录，不改站点依赖。脚本会核对文件 SHA-256、Git blob、章节和围栏结构、阅读笔记与行号映射，随后运行静态检查并写出 JSON。

```powershell
npm install --prefix .references/field-evidence/ts --ignore-scripts --no-save --no-package-lock --no-audit --no-fund --registry=https://registry.npmjs.org --fetch-retries=1 --fetch-timeout=25000 typescript@5.9.3
python -B -X utf8 research/reading/easy-vibe-ts-20261210.py
```

检查没有执行教程的代码或命令，没有展开演示组件源码，也未验证示例能否组成应用。诊断数受严格选项、模块分隔与刻意反例影响，不能用来排名译文。
