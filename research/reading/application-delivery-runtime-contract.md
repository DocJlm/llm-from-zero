# Lab96运行与分发合同草案

2026-10-06，runtime-v0，未冻结。依据runtime-notes/ledger中实际采用的文档与固定源码。以下是要实现和验证的合同，没有应用运行结果。

## 分发方式已经选定

Python构建后端setuptools84.0.0，前端build1.6.1。独立包的Python要求先定>=3.12；运行依赖为jsonschema4.26.0及其解析出的依赖，完整环境清单在首次安装时保存。默认摘录和HTTP客户端不安装模型引擎；可选生成服务由单独环境按模型实验设计启动。

包名拟llm-study-assistant，导入名llm_study_assistant，命令拟llm-study。这是本地分发命名，不申请PyPI名称或授权上传。CLI与HTTP应用共用Python运行层。配置、数据库和原始产物写到显式指定的用户工作目录，资源通过importlib.resources按包内清单读取。

源布局为src/llm_study_assistant；schemas、data、web和web/assets作为该包下资源目录。打包时逐目录列出数据模式和全部必要文件，入口/样式/JS/Schema/资料/许可缺一个都不能交付。默认sdist→wheel流程后，另外用实际归档清单核对，避免“不参与构建的资料漏掉但构建仍成功”。由干净构建暂存目录和新输出目录避免旧缓存污染。

前端使用现有Vue3.5.29、Vite7.3.6与plugin-vue6.0.9。课程站继续VitePress；学习助手Vue组件可在本站展示，配套本地界面编译为普通HTML入口并随Python包提供。独立源码分发须同时带自己的package.json/锁文件和构建配置，不偷用仓库根node_modules。普通读者装wheel不需要Node；从源码重建网页才需要相应Node环境。

助手本地界面固定挂在服务根/，base=/，相对同源调用/api/，哈希定位任务/运行，避免刷新嵌套路由时依赖任意SPA回退。该base与GitHub Pages书站前缀分别构建，不能复制一份带书站前缀的HTML就称包内网页可用。UI静态资源不外置Vue到CDN。服务只按发行清单提供静态文件，HTML不缓存旧引用，运行API不缓存；HTTP的Host/Origin、令牌与体积上限在完整应用合同中固定。

## 真实生成采用一个明确服务配置

vllm_chat_0_29是实际拟实现的HTTP适配器；目标只允许127.0.0.1和可信配置中的端口，不接受问题文本/浏览器提交的任意URL。采用vLLM0.29.0固定提交与Qwen/Qwen3-0.6B @ c1899de289a04d12100db370d81485cdf75e47ca，服务别名默认llm0-qwen3-06b。模型修订是操作者服务配置声明，需另按模型文件清单验证；/models的别名不构成权重哈希证明。

只处理n=1、非流式、两条纯文本system/user消息；无tools、LoRA、多模态、自定义Jinja或外部URL。关闭thinking，启用generation_prompt，不额外加special tokens，不启用隐式输入截断。响应返回原始字节、后端ID、输入/输出token IDs和usage；所有内容仍需本应用检查。

运行窗口8192、单次最多新增512是本实验操作限额，不是模型原生上下文声明。应用总期限按真实单调时间执行，socket一次阻塞超时不充当总期限；发送前与可能已发送后的失败必须区分。非流式仍需逐段读取和保存已收到的原体；响应体上限1MiB，tokenize体也受独立上限保护。完整期限数值与中断实现随应用Schema和原始故障输入冻结。

外部付费API不作为此适配器的别名。1514会说明迁移时必须重新核模型身份、计数、终态和取消合同，但未实现的供应商路线明确标为设计。CPU、单GPU、多GPU实验仍需完整资源设计：CPU默认摘录可实际运行，CPU真实模型路线另用固定Transformers模板/生成合同；GPU服务路线采用这里的vLLM合同。CPU路线不冒充已实现的第二个适配器，也不因此删除该资源档的实验要求。

## 预算预检与回包核对

1. 先按当前允许范围检索，形成完整两消息。保存消息身份与选入片段/修订/范围。UTF-8字节上限与token上限分别检查。
2. POST /tokenize：提交相同messages/model、add_generation_prompt=true、continue_final_message=false、add_special_tokens=false、chat_template_kwargs仅enable_thinking=false、return_token_strs=false。
3. 验证count等于tokens数组长度，token ID为非负整数；服务max_model_len为正。以min(8192,max_model_len)为实际可用窗口，完整输入count+512须不超限。超限时按固定打包策略减少低排名完整片段并重新预检，不能截掉半条消息或静默截断；最小包仍超限则停止。重新预检次数也在输入冻结时设上限。
4. POST /v1/chat/completions：相同messages/model/模板参数，max_completion_tokens=512、n=1、stream=false、temperature=0、top_p=1、top_k=-1、min_p=0、seed=0、return_token_ids=true。不发送response_format以避免新增模板/约束后端差异；候选JSON用自己的完整Schema事后校验。服务启动采样默认采用generation-config vllm，实际启动命令另与1310设计对照。
5. 接收原体后，先核状态/错误/严格JSON及wire形状。必须只有index=0的一个choice，model与可信别名一致；prompt_token_ids与本次预检数组逐项相同。usage.prompt_tokens等于输入ID数，completion_tokens等于输出ID数，total_tokens等于二者之和；实际生成数不超过512，总数不超过实际窗口。
6. 回包有refusal、非预期reasoning/tool内容、length、空终态或其他终态时明确分类，不自动进入正常JSON候选交付。stop只是允许继续候选解析、应用Schema和引文检查，最后仍是待审稿。

第3与第5步之间服务可能变化，因此预检不是原子承诺。第5步发现不一致时保留双方原件、标contract_mismatch，不把已耗费的生成抹掉，也不自动重发。无usage或无token IDs时为该固定合同不满足，不能用字符数或估算值补齐。

drafts/vllm-wire.schema.json规定有限请求/响应形状；跨字段数组相等、usage算术、期限、上下文总额与候选语义属于应用检查，不能谎称JSON Schema已经证明。其profile Schema只约束这条服务配置，不是完整应用Schema或权重验证。

## 安装与实际验收

完整代码和输入冻结后才开始实现。至少取得以下实际证据：

- 从独立源码暂存构建sdist，再由sdist构建wheel；保留frontend构建信息、归档清单、SHA、包元数据和实际依赖版本。
- 在不含源码、研究目录或旧Lab产物的工作目录安装wheel，默认extract提交一个临时新问题，实际检索/打包/显示来源，再保存、关闭并重新打开。
- 同一个运行/笔记操作在CLI和本地Vue页面中身份一致；页面阶段来自后台事件，保存提示来自已提交回执。
- 注入完整原始故障而非虚构模型实测；漏包数据、损坏记录、输入预算、预检与生成ID不一致、提交后断流和保存丢回执都有可追溯结果。
- vLLM适配器用本地协议替身核请求和状态，仅证明协议处理。真实模型结果若未执行，保留完整CPU/单GPU/多GPU设计并明确验证范围，不把替身当模型。

本轮没有构建/安装/HTTP往返或模型调用。runtime与wire草案接收后，接着补齐新请求、可信范围、原创资料、检索/包、尝试事件、笔记/审核的全套Schema和原始输入；这仍是整书制作中的一部分。
