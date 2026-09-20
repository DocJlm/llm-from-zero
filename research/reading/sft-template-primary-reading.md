# 对话模板：版本化文档、源码与实际输入输出

2026-09-20，root。本记录不把下载或哈希校验算作阅读。源码版本为 Transformers 4.57.6 / `753d61104116eefc8ffc977327b441ee0c8d599f`，不是网站当前 main；本地安装的两个源码文件与固定提交字节一致。获取时 GitHub 未认证 API 403，随后用 git ls-remote 解析 annotated tag，raw 固定提交下载成功。未发送凭据、未下载模型权重、未执行文档中的发布命令。

## 实际阅读范围

|材料|实际范围|观察或限制|
|---|---|---|
|chat_templating.md|全文，包括两种 Mistral 衍生格式、生成前缀、续写与训练示例|训练样本需要完整回答而不是多加一个待生成头；render 与 tokenize 的 special-token 设置要一致。末尾转向普通 causal LM recipe 不代表已限定 assistant-only loss。|
|chat_templating_writing.md|全文，包括多模态、空白、工具定义/调用/返回和贡献段|模板由模型协议决定；Jinja 类型/空白会改变 token。三个示例存在语法错误，见下面实际编译，不直接照抄。|
|chat_templating_multimodal.md|全文，包含图片、视频路径/内存数据、帧数/FPS与帧列表|processor 还生成 pixel_values/image_grid_thw，文本模板不能替代图像处理。未运行模型/下载媒体。文档 FPS 文字“2 frames every 10 seconds”与上句 2fps×10s=20frames 矛盾；应按2帧每秒解释。video_object1 赋值末尾逗号得到 tuple，实际后端接受性未测，不能照抄当已运行。|
|tokenization_utils_base.py|1547–1832：apply_chat_template、encode_message_with_chat_template、get_chat_template 全部函数|assistant mask 依赖模板生成区间→字符到token映射；没有标签区间不能从 role 字段凭空推断。模板选择器优先显式名称、tools对应tool_use、default；单模板空缺报错。不是全文件通读。|
|utils/chat_template_utils.py|374–565：_render_with_assistant_indices、_compile_jinja_template、render_jinja_template 全部函数|generation区间按渲染字符累计；continue以内部tag定位截断。工具函数转schema细节不在这次阅读范围，未读237–373函数全文。|
|Qwen3-0.6B tokenizer_config.json|全文，包括完整嵌入模板|固定revision `c1899de289a04d12100db370d81485cdf75e47ca`，共26个added token条目；有些special=false。普通角色名字并非自动等于special token。没有generation标签。|
|Qwen3 tokenizer.json/config/generation_config|身份校验；tokenizer.json由库加载，没有全文阅读|分词词表/merges不是因为加载成功就算人工逐条读。模型没有实例化。|

以上三份 docs 正文及所有 fenced 示例已读；只运行本次 probe 明示部分。官网 main 当前 continue_final_message 新接口等不移植到本版本。基础文档将“Llama无需生成前缀”写得过宽；不能跨 Llama 代际泛用，模型具体模板优先。

## 本次可复核的计算

运行 `research/sft-template-primary-probe.py`，结果 `sft-template-primary-probe.json`。使用 Transformers4.57.6，WordLevel 原创10token小字表及已有Qwen真实分词器，全程CPU，无模型、训练或API。脚本首先校验全部9个来源文件身份。

原创模板两轮对话输入 `[BOS,USER,甲,EOT,ASSISTANT,乙,EOT,USER,丙,EOT,ASSISTANT,丁,EOT]`；只对两次回答内容和结束标记计分，4个目标。未移位标签的1在5、6、11、12位置，移位后预测位置4、5、10、11。模板内部已含BOS，再用默认postprocessor分词会变成两个BOS；显式add_special_tokens=False与直接tokenize=True一致。

右截断长度5/6/7/12/13分别保留0/1/2/3/4个监督目标；长度6、12丢掉当前回答的EOT，不能因为非空loss就说格式完整。合批让PAD与EOT共用ID5，按实际attention_mask和assistant_masks仍保存3个真实回答结束目标；按token==pad_id清标签会错误删除全部三个。

三个不兼容参数组合实际抛ValueError：generation+continue；要assistant mask却不return_dict；continue+assistant mask。这里的continue是bool签名，不能把新版本字段字符串行为混入。

真实Qwen模板给完整user/assistant样本添加空think区域，即便原消息没有推理内容；enable_thinking=False在generation前缀分支添加空think区域，与训练消息已有分支要分开读。真实模板可正常渲染/分词，但请求assistant mask只警告并返回全0：训练方必须检查，不能宣称原模型没有SFT或不支持SFT，更不能把全0的batch送去平均loss。没有改上游模板。

写模板文档共7个Jinja代码块，只做语法编译：第1块缺少字符串引号，第5块for被endif闭合，第6块多余endif，实际失败；其余4块编译成功。编译不证明所有输入语义正确。本书原创模板不复制这些错误。

## 教学处理

1002正文用十个token表讲清三类边界：角色/轮次；上下文可见域；loss计分位置。标签置-100只排除那一项loss，不把用户提示从计算图切掉。因果模型送完整回答进行teacher forcing不等于看未来，关键是位置i只能访问≤i，目标是i+1。

固定示例同时给完整序列未shift标签和手写decoder已经shift的targets；提醒框架内部若已shift，调用者不再shift第二次。具体框架forward另核，不能只凭labels参数名判断。打包需显式文档边界/可见性；EOS只是一枚token，不会自己重置注意力。

将真实Qwen现象放版本化例子；可运行小模板明确原创格式，不把改模板推荐成现成权重的默认使用法。多模态只建立processor与标记的区别，完整训练留第十六编。
