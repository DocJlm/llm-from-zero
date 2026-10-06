# 1514采用接口的原文核对

2026-10-06，root。上批36c1592已同步；本轮从干净工作区继续。以下阅读服务于Lab96安装、资源读取和真实生成接口，不代表应用实现或服务运行。逐文件身份/行范围见runtime-ledger.json。

## 包的构建与资源

- Setuptools 84.0.0的datafiles正文586行与pyproject正文473行全部读完，包括代码标签页、配置表、脚注文字；链接目标不因此算已读。采用src布局、project.scripts和显式package-data。包数据用正斜线模式；MANIFEST、package-data和exclude的规则不同。包内资源只读，运行数据另存。构建缓存可能留下已移除文件，验收必须看归档实际成员，不能只看目录配置。[数据文件](https://setuptools.pypa.io/en/stable/userguide/datafiles.html)、[配置](https://setuptools.pypa.io/en/stable/userguide/pyproject_config.html)。
- Python 3.13 importlib.resources正文247行全部读完。使用files(anchor)取得资源并显式UTF-8读取；资源不一定是普通磁盘文件。as_file产生的临时路径受上下文生命周期约束。它不替我们验证不可信路径，本应用只从清单中的资源名映射，不直接接客户端路径。[官方文档](https://docs.python.org/3.13/library/importlib.resources.html)。
- PyPA build首页66行、CLI205行、Basic Usage259行全部读完。选择build 1.6.1：默认先sdist再从sdist构建wheel，和同时传--sdist --wheel不同。使用位置srcdir、隔离构建与独立report路径；不采用Basic Usage中CLI概要未列出的--srcdir写法。本轮未执行命令，不断言其运行报错。两级构建不能证明所有运行资料齐备，还需归档成员和安装后闭环。隔离也不是位级一致性的充分证明。[CLI](https://build.pypa.io/en/stable/reference/cli.html)、[Basic Usage](https://build.pypa.io/en/stable/how-to/basic-usage.html)。
- 官方PyPI JSON分别确认setuptools84.0.0和build1.6.1要求Python>=3.10，wheel/sdist文件名、大小、SHA已记录；这不是已下载或已安装那些归档。当前.venv-dense仅元数据确认setuptools84.0.0，build尚未安装。

## 网页资产

Vite7生产构建正文631行全部读完，含两个library配置示例、包导出示例与实验性base说明。本文只采用普通HTML入口、固定base和同源静态资产；不采用library外置Vue或实验性CDN重写。源码里拼接URL需明确base，HTML过期可能引用旧哈希资产。产物随包交付，不依赖开发服务器。[Vite7构建](https://v7.vite.dev/guide/build)。

当前本地包元数据分别为Vite7.3.6、Vue3.5.29、plugin-vue6.0.9，Vite/plugin-vue要求Node ^20.19.0或>=22.12.0。只查声明，未做新的构建或浏览器测试。保留根LICENSE.md与THIRD_PARTY_NOTICES.md的实际来源说明，不把官方配置样例的BSD/MIT字段照搬成本项目许可。

## 固定vLLM文本接口

继续采用v0.29.0 / 98dff2a81d747d1dba01a47f939f48c3526d4206。原HTML文档路径通过web工具访问失败，改查已有固定源码和该提交下三个tokenize文件；失败记录保留，不冒称读了该网页。

三个tokenize文件101/190/195行全文实际读完，字节SHA和Git blob均核。另回读两个注册文件和engine/protocol全文；chat协议、chat生成、online_renderer按ledger限定范围阅读，不称vLLM整体审计。

- /tokenize的chat请求接messages，generation_prompt默认true，special_tokens默认false。它经同一online_renderer前处理返回count、tokens和max_model_len；自身TokenizeParams不以模型总窗口限制输入。应用必须独立检查预算。
- 固定chat请求可显式max_completion_tokens、n=1、stream=false、chat_template_kwargs及return_token_ids。回包可包含prompt_token_ids和每个choice的token_ids；所读full_generator从实际输出ID计算usage。Lab96只采用文本、无工具/多模态/LoRA、关闭thinking的有限配置。
- validate_chat_template只在相应信任开关关闭时拒绝请求自带模板或kwargs里的chat_template，并非拒绝全部kwargs。应用自身仍只允许enable_thinking=false，不开放任意模板。
- 预算预检与生成是两次请求。对回包再比对prompt_token_ids，可发现两次输入不一致；它不能撤销已经完成的计算，也不能独立证明服务真的加载了声明的权重修订。
- HTTP200、stop、usage一致只说明部分协议条件，不证明候选语义正确。服务返回错误、客户端提交后失联、length和未知终态分别保留；不自动修JSON或重试。

对应固定原文：[tokenize协议](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/serve/tokenize/protocol.py)、[tokenize执行入口](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/serve/tokenize/serving.py)、[chat协议](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/openai/chat_completion/protocol.py)、[非流式回包](https://github.com/vllm-project/vllm/blob/98dff2a81d747d1dba01a47f939f48c3526d4206/vllm/entrypoints/openai/chat_completion/serving.py)。

## 范围收口

Hatch搜索结果只用于选型定位，未通读或采用；不新增Hatch依赖。未查阅当前付费厂商API，不把vLLM特有字段称为通用OpenAI合同。未安装build、导入vLLM、启动HTTP服务、下载模型或运行新Lab。

完整助手仍要有真实新问题检索、CLI/Vue、状态/笔记、运行和安装闭环。当前只闭合这批外部接口；应用对象/HTTP前台接口/原始回归输入仍待冻结。详见runtime-contract.md与drafts下明确标识的协议Schema。
