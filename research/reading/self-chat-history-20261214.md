# 刚才传过两张图，追问时模型还看得到吗？

先看[双图演示](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Kimi-VL)。图 479 的对话框里有两张图，左边是猫，右边是兔子。图 480 展示回答，比较了主体、服饰和环境。画面里都显示“最大对话记忆轮数 10”。要是现在问“右边那件外套有几颗扣子”，模型能重新数一遍吗？

判断前，先分开看浏览器发送的消息、服务端保存的消息、这一次模板和处理器真正收到的输入。下面用的是 self-llm 的 e0fe14a 版本，讨论范围限于这两份演示应用。

## 先沿着一次成功的图文请求追踪

1. [浏览器端](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Kimi-VL/01-Kimi-VL-对话助手/app/templates/index.html#L793)先把当前问题加进本地记录，再截取最近两倍轮数的消息，序列化到表单。客户端请求里可能还有上一轮的图片。
2. [服务端](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Kimi-VL/01-Kimi-VL-对话助手/app/app.py#L192)读取表单中的历史，取末尾这一条 user。逐项处理其中的图片，另存到列表。留在服务端历史中的图像字段变成 image_0 等占位名称。
3. [有新图时](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Kimi-VL/01-Kimi-VL-对话助手/app/app.py#L244)，模板列表里只有这一条 user，处理器直接拿到的图片来自本次提问。请求带着更多旧消息，也不代表模板会逐条消费它们。
4. [只有文字时](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Kimi-VL/01-Kimi-VL-对话助手/app/app.py#L308)，代码把文字追加到服务端记录，切出末尾消息交给 tokenizer。这里没有重新提供原图像素给图像处理器。即便上次回答已说出主体，也无法单靠那段文字核实上次没提到的细节。不同 tokenizer 对混合格式历史的兼容性还需实测。

把上限调到 2。用 U 表示用户、A 表示回答，编号表示第几轮。假设前面的请求均成功，图文轮都写了非空问题。[独立演算](self-chat-history-20261214-cpu.py)只用代号模拟这些分支。表中“图”只数本轮直接传给图像处理器的图像对象，未测最终视觉词元。

|本轮|浏览器表单带的历史|构建模板时给的消息|直接给图像处理器|
|---|---|---|---|
|U1，带两张图|欢迎语、U1|U1|红、蓝两张占位图|
|U2，纯文字追问|欢迎语、U1、A1、U2|U1、A1、U2|无|
|U3，带一张新图|A1、U2、A2、U3|U3|绿图|
|U4，纯文字追问|A2、U3、A3、U4|A2、U3、A3、U4|无|

第四行从 A2 开头，配套的 U2 已被窗口截掉。原因是先追加当前问题，再按消息条数向前截。若“2 轮”约定包含当前问题，可以留最近一对完整问答，再加当前问题。若约定是两对历史加当前问题，应该留五条。遇到工具消息或多段内容时还要按完整轮次分组，检查实际输入预算。

[Llama 4 演示](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Llama4/01-Llama4-对话助手/app/templates/index.html#L348)的普通请求只传当前文字、会话标识及设置，历史在[服务端](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Llama4/01-Llama4-对话助手/app/app.py#L90)拼接。图 518 里能复述刚才提到的小狗。这个问题只涉及最近的一次来回，不足以验证重开后能否找回、最长能放几轮或能否看图。两份示例的文字分支都采用末尾条数截取。对 2–20 的 19 个上限分别填满完整问答再追加一问，按这个规则演算，开头均成为没有配对问题的回答。

## 再试只传图片，不填文字

浏览器允许带图留空。它把空字符串作为 user_input 发送，有图片的内容列表并不空。[取值处](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Kimi-VL/01-Kimi-VL-对话助手/app/app.py#L175)先取表单文字，空字符串会让 or 继续求右侧的 request.json。表单里有一项存着 JSON 格式的历史，整个请求的类型仍是 multipart/form-data。根据 [Flask 请求文档](https://flask.palletsprojects.com/en/stable/api/#flask.Request.json)，把这种请求当作 JSON 读取可能引发 415。原例的外层捕获把异常转换为 500。

用 Python 3.13.7、Flask 3.1.0、Werkzeug 3.1.3 的内存测试客户端验证这个取值差异。独立路由只取字段，图片项仅放占位字符串，不解码图片。先测上述表达式，再测先由 request.is_json 选择取值来源的写法。

|请求|表单取空再读 JSON|先按类型取值|
|---|---|---|
|表单，只有图片|框架异常 415，模拟外层返回 500|200，识别到图片项|
|表单，图片加文字|200|200|
|JSON，只有文字|200|200|

本例只验证取值及历史列表的构造。200 表示测试路由成功读完字段。没有运行上游网页、Flask 应用、图片解码或模型。两次独立试验的结构化结果字节一致。

## 还有一层容易混淆的“就绪”

图 481、519 仍显示加载提示与会话模板占位文字，欢迎语已出现。两份前端都给生成入口发空文字，用 503 判断是否等待。对成功收到的其他 HTTP 响应会走到启用控件的分支。检查页面状态时，还要分清服务未加载、已能拒绝空输入、实际能成功完成有效请求三种情况。

回到[多模态证据助手](../../docs/zh-cn/course/16-multimodal/multimodal-evidence-assistant.md)，可以设计一个更有区分力的对照。首问只让模型说主体，不说纽扣数。第二问保持文字历史完全相同，一次明确重传右图，一次不传。记录进入处理器的图片摘要、顺序、答案和证据位置。再用纽扣数量不同的第二张测试图，排除模型仅凭上轮文字猜中的可能。

[逐图笔记](self-chat-history-20261214.jsonl)、[源码定位核查](self-chat-history-20261214.py)和[结果清单](../manifests/self-chat-history-20261214.json)沿用固定文本台账，交叉核对两份教程的 Markdown、README、后端、模板和依赖，共十处文件。self-llm 报告 Apache-2.0，第三方图片和模型权利另计。先从根目录运行 `python -B research/reading/self-chat-history-20261214-cpu.py`，再在固定快照与 Pillow 可用时运行 `python -B research/reading/self-chat-history-20261214.py`。
