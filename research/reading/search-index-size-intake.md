# 全文搜索索引体积：只读接续诊断

状态：只读诊断完成，保留修前索引与源码身份。此文件不是构建、网络基准或浏览器验收结果。root随后已另行修复混排分词并通知回归通过；本审阅者没有执行该修复或回归，不再读取被重建替换的新dist。

root交接的观察是：1401首次加载 `@localSearchIndexroot.NmfLVuZ0.js` 的资源duration为16,659.1 ms，加载后搜索和点击正常。本轮没有重开浏览器或计时，不能凭该duration判定瓶颈属于网络、CPU、磁盘、调试环境或哪一端；它也不是从按下搜索到得到可操作结果的完整用户耗时。

## 已读与已经确定的事实

- 全文读 `docs/.vitepress/search-tokenizer.mjs` 与 `config.mjs`。当前local全文检索索引title、父级titles和text；自定义tokenizer对连续汉字在建索引时产生单字和重叠双字。多字查询则只产生双字，单字查询保留单字；不是建索引与查询使用相同的词列表。
- 安装包 `node_modules/vitepress/package.json` 为2.0.0-alpha.16，依赖声明MiniSearch `^7.2.0`，本地MiniSearch包版本7.2.0。
- 完整读VitePress安装产物 `dist/node/chunk-CCYAX98b.js` 41338–41535行，即localSearchPlugin及默认section/text提取函数。每个有标题的章节段落是一条检索文档；fields为title/titles/text，storeFields已经只有title/titles，**并未把原始完整text重复存入storedFields**。
- 默认提取只去HTML标签，不识别“哪部分是正文、公式的不同表示、代码或重复界面文字”。索引对象最后整体JSON序列化，再成为一个locale动态导入JS模块内的字符串。当前全部中文页面属于root索引，没有按章节自动分成可独立加载的小块。
- 已读 `VPLocalSearchBox.vue` 1–300行，包括完整索引加载、搜索watcher和fetchExcerpt；完整读 `VPNavBarSearch.vue`。搜索框组件由用户打开动作触发加载，随后动态导入本locale整份索引并同步 `MiniSearch.loadJSON`。结果最多显示16条，**这不意味着只下载或只解析16条索引记录**。
- 详细摘要不储存在原索引text字段中；启用详情时组件另加载结果页组件、挂载并提取段落，再缓存最多16个页面。关闭详细显示可影响后续摘要工作，不能解释成把首次15 MB索引缩小。
- 原索引文件字节身份已只读核实：15,443,814 B，SHA-256 `e2358459e63f18db6e7f4640d1286af496b2fcdfb6b75e6d2592c98e67a3778c`。文件开头声明documentCount=3678、nextId=3678；这是按标题切分的检索文档数，不是3678个Markdown页面。

目前可排除两种容易误修的方向：删掉storeFields里的全文（当前本就没存），或仅把显示结果数改小（不能减少整份locale索引传输/恢复）。仍要保留text字段，否则会从全文搜索退化成标题检索。

本轮只读取安装代码和现有静态产物，不修改tokenizer/config、不import索引JS或MiniSearch、不构建、不下载依赖，也不重跑查询或性能测量。下面的数据来自该份已保存旧索引的静态解析。

## 1. 15 MB主要装的是什么

只读拆开文件的固定 `const e='…';export{e as default};` 包装，以Python `ast.literal_eval`解码**字符串字面量**，再用JSON解析器读取内部对象；未执行JS模块、MiniSearch或tokenizer。各字段字节数是将已有字段值按紧凑JSON重新编码的UTF-8长度，便于比较组成，不是网络传输字节、浏览器堆内存或压缩后大小。

|既有字段|条目数或值|字段值紧凑JSON字节|
|---|---:|---:|
|documentCount / nextId|各3678|各4|
|documentIds：段落ID到页面/锚点|3678|407271|
|fieldIds：title=0、titles=1、text=2|3|31|
|fieldLength：各段落的字段长度|3678|67635|
|averageFieldLength|3|57|
|storedFields：标题与父标题|3678|521599|
|index：词项→字段→段落ID与词频|125389词项|14447012|
|dirtCount / serializationVersion|0 / 2|各1|

3678个documentIds对应206个不含锚点的页面路径。默认每个标题段落单独入索引；父级标题又参与每个后代段落的检索与存储。不能用全文字符数或页面数单独预测这个倒排表大小。

MiniSearch的 `add` 对三个字段分别分词；词项重复会增加同一词/字段/段落的频次，不是每个出现位置都另存一份完整字符串。`toJSON`把这些Map转成JSON的嵌套对象。因此在中文正文中，很多单字和双字分别出现在很多段落，便产生大量“词项—字段—段落”关联。

对**旧索引已有词项**作一次字符类别分组，得到：

|分类|词项数|各完整词项条目的字节和|关联数|
|---|---:|---:|---:|
|单个基本汉字U+4E00–U+9FFF|1496|4908713|560352|
|两个基本汉字|94908|7765098|686812|
|其他词项|28985|1647811|99957|

这里使用“基本汉字区间”而非声称完整实现Unicode Script=Han分类；其他项包含拉丁字母、数字、混排或区间之外字符。条目字节和不含index最外层逗号/括号；关联数指字段/段落词频键，不能解释成页面数。

按字段，仅词频映射值的紧凑JSON字节为：title 704221、titles 1049062、text 10110247；对应关联数79131、119752、1148238。这些数不含词项文本及外层结构，不能与上表当作不同成本再相加。它们说明全文倒排数据是主要载荷；父标题重复有额外成本，但删掉正文不是符合任务的优化。

当前长度为L的连续汉字片段，建索引生成L个单字与L−1个双字；多字查询只用L−1个双字。单字索引并不多余：单字查询需要它，尤其一个字只处于双字词的末尾时，prefix查询不能自动补回该字的覆盖。双字索引也有作用：它比仅按单字AND更能保留中文相邻词片段信息。不能为了字节数直接删掉任一组，再声称搜索语义原样保留。

## 2. 已证实的功能缺口：英文分支吞掉后续汉字

修前 `search-tokenizer.mjs` 第4行的两个候选是：

```js
/\p{Script=Han}+|[\p{L}\p{N}_]+/gu
```

第二组的 `\p{L}` 本来就包括汉字。输入从拉丁字母开始时，第二分支会连续吞下后面的汉字和数字；后面的“是否全为Han”检查为false，于是整个混排片段被小写后当成一个词项。仅在中文片段本来位于匹配起点时，第一分支才优先奏效。

这不只是对正则表达式的猜想：旧索引实际存在词项

```text
pagedattention单个注意力kernel比fastertransformer多20
```

也存在以 `text今天…` 开头的长混排词项。用户只搜中间的中文片段时，得到的双字查询词不在这个单一混排词项内；prefix只匹配词项开头，不会变成任意子串搜索。词项在其他段落出现仍可能产生其他结果，因此这里只定位这一段文本的覆盖缺口，不宣称所有相同查询在全站必然为空。

**最小必要修改**是仅使第二分支排除Han，同时保留NFC、非Han字母/数字/下划线、原单字/双字行为、全文text字段以及AND/fuzzy/prefix设定：

```js
const pieces = String(text).normalize('NFC').match(
  /\p{Script=Han}+|(?:(?!\p{Script=Han})[\p{L}\p{N}_])+/gu
) || []
```

这仍是一个可被序列化到浏览器的自包含函数，不增加词典或依赖；必须用同一版本同时构建与查询，不能只替换浏览器函数却沿用旧索引。修复可能增加此前遗漏的中文关联，也可能减少某些混排整词；本轮没有重建，**不承诺索引变小，更不能把变小作为正确性条件**。

root最后通告：已用行为回归先复现“单个注意力”查询返回空，再按上述非Han分支修复，三项回归通过，覆盖混排/数字、单字与序列化恢复，正重建。以上是root执行结果的转述，不是本审阅者新做的检查；执行日志、修后源码与新索引身份由root自己的记录绑定。

## 3. 保留全文搜索的体积改进顺序

**先做混排修复并保留原覆盖，再观察新索引。** 这是目前明确、最小且值得实施的改变。修前数据已证明倒排关联的大头来自真实中文全文；没有证据支持靠一个配置开关无损地把它减成很小的文件。

若修复后仍需减载荷，建议下一项只处理**搜索专用文本的重复渲染表示**，使用本版已有、仅构建侧的 `search.options._render`入口，而不删除页面正文。当前默认clearHtmlTags只是正则去标签：在已保存1401 HTML中，一个公式同时包含MathML、`application/x-tex`注释和可视HTML；去标签会保留不止一种文字表示。代码高亮的语言标签也可与代码第一词连起来，HTML实体不会自动解码。旧index里确有 `frac`、`mathrm`、`amp`、`lt`等词项，但其中也可能有正文真正讲这些字符串，不能按词名全局删掉。

这个后续改进的合同应是：每个公式保留一次明确可搜索的表达，保留正文、代码原文、表格、练习答案及其锚点；去掉纯界面重复与同一内容的多重渲染副本；恢复块间分隔和HTML实体的文字意义。它不修改读者页面。具体KaTeX提取与嵌套标签处理需要实施时定点核清，不能用一个贪婪正则随意裁整段HTML。自定义 `_render` 会绕过本版默认的 `frontmatter.search === false` 判断，因此应明确保留该规则。此次只给边界和入口，未实现或估算它的降幅。

不建议本轮同时做这些变化：

- 删除单字、只索引标题、移除text、按字符数截断章节、排除全部代码/解答；它们会直接改变已经要求的全文覆盖。
- 改成仅单字AND或更换未锁定词典；会改变检索精度与建索引/浏览器一致性。
- 以关闭详细摘要、缩小16条显示上限、提前预加载来宣称缩小索引；前两者不改这份索引，预加载只是移动成本和增加提前下载。
- 把 `fields` 或 `storeFields` 当成本版公开MiniSearch配置直接改。虽然运行时有对象展开，安装类型只公开extractField/tokenize/processTerm及searchOptions；改字段还会影响父标题检索、恢复与排序，不能作为未说明的无损开关。
- 立即另造章节分片或外部搜索服务。按locale动态导入是本版已有机制，按中文章节自动分片并不存在；全站查询、跨分片排序与延迟策略都需要新的客户端设计，超出本次最小修复。

另外，本版VitePress预览 `serve` 已安装 `compression({brotli:true})` 中间件，不能未经观测就说当前服务“缺少压缩”。本轮没有读取那次实际响应头，不能确认该请求用了哪种编码/缓存，也不推断首次慢在压缩端。传输压缩能保留检索内容，但不能消除解码后的JSON解析和Map恢复成本。

## 4. 下一次有界验收建议（本轮未执行）

1. **覆盖回归优先。** 在小而明确的文本上检查纯中文、英文紧邻中文/数字、正文中的单字末尾、纯英文标识符与序列化恢复；加不相关文档作对照。不要只断言token数组，还要检查预期段落实际可检索。root已通告完成当前三项回归，其具体范围以该执行记录为准。
2. **一次正常构建后核身份与内容。** 记录新chunk实际字节与SHA、页面/锚点集合及词项结构；代码只改分词时，正文段落覆盖不应被删。新增正确关联导致体积增加并不算回归失败。保留旧15,443,814 B基准，不能覆写成修后测量。
3. **浏览器验收区分阶段。** 用实际新部署/预览确认混排、单字、普通中文和英文查询能到正确锚点。分别记录首次与已缓存再次打开的行为；资源的transferSize、encodedBodySize、decodedBodySize、Content-Encoding与缓存状态应分开，不拿磁盘文件大小当网络字节。
4. **时间口径写清。** 单资源duration只描述该资源时间线；另外观察从用户打开搜索、索引准备、输入查询，到结果可操作的完整过程。MiniSearch此版 `loadJSON`先同步JSON.parse，再loadJS恢复Map，说明存在加载后的工作，但本轮没有量出它花多久。不要由一次16.6591秒资源耗时推导CPU/网络瓶颈、稳定p95或上线容量。

不需要为这项小修增加模型请求、训练、批量压测或更换搜索平台。若仍慢，再根据真实阶段证据决定处理传输、文本冗余或恢复工作，不一次并入全部改造。

## 5. 真实读取范围与修前身份

以下身份均是本轮读取时点。root已另改tokenizer并重建，旧值保留为诊断来源，不冒称当前工作树仍相同。

|文件|实际阅读范围|修前SHA-256|
|---|---|---|
|docs/.vitepress/search-tokenizer.mjs|全文，718 B|a7f91b122a316183903275114ae4c793314d4d7ab71d88de37909244cd62d4bc|
|docs/.vitepress/config.mjs|全文，3226 B|29cada20b635f7a99ea71021db1e18a59a5ab1f0a560d5f1cd413f00e6550ded|
|node_modules/vitepress/package.json|全文，版本2.0.0-alpha.16|4149526732732e389f1d73783e1262761b55db542cfc4abf9a0af82cdf0fc12e|
|node_modules/vitepress/dist/node/chunk-CCYAX98b.js|41338–41535的完整local-search插件和section提取；52617–52650完整serve；临界输出顺带读到邻近少量行，不称整包全文|3819a181312a6180300375628da00ebaf4703b5d75b81b21c3f1d6b43abef3b9|
|node_modules/vitepress/dist/node/index.d.ts|35–100，采用_render与_splitIntoSections声明|e14337ed7ca03e3c9eefbff149929346890bc9857b16b961788db5cf184aa6bf|
|node_modules/vitepress/types/default-theme.d.ts|331–398，采用local search配置类型|af908d6cadfb4a4bd3c7bd760c0ba7d9b5859909a6e4bb15da705b7660e4b541|
|node_modules/vitepress/dist/client/theme-default/components/VPLocalSearchBox.vue|1–300；完整索引加载、搜索watcher、fetchExcerpt；未读后半模板/样式|b456f7c471dddd903eacffe6245476b1277b4e2a444a47a6d0e4786915a0e5af|
|node_modules/vitepress/dist/client/theme-default/components/VPNavBarSearch.vue|全文，采用local懒加载分支，不扩Algolia审计|c78f606a495664f28494472ec51cce3138cab60be8d9c78293529073e3609b1c|
|node_modules/minisearch/package.json|仅定位版本7.2.0及文件身份|500de8938f1b4652e408895b98001f236d714e3f3a599815a8506ca915a1389b|
|node_modules/minisearch/dist/es/index.js|add相关703–733；loadJSON 1425–1430；1455–1505；1535–1635含完整instantiate/executeQuery/executeQuerySpec；1681–1702完整toJSON；1795–1848存储辅助边界|0393b3ba253b809d5e55707c7b0875ef9b518a296a006c6739b28876e154edb3|

旧索引模块全文只作字面量/JSON数据读取和一次静态字段分解，没有执行模块或遍历检索算法。另定点看已保存1401 HTML的一个KaTeX结构与JSON代码块，未全文读HTML、未进行视觉验收。没有阅读整份VitePress构建器、整个MiniSearch库、浏览器引擎或压缩库；没有下载新的依赖或资料。本记录到此封版。
