# 1511作者实现核查：外层尝试、内层步骤和完成条件

2026-10-06。静态逐行阅读选定源码和Notebook，没有导入上游模块、运行Notebook、启动环境、安装依赖或调用模型。原件仅存.references，采用文件的Git blob SHA-1和SHA-256都已核。代码快照是当前获取的固定提交，不宣称就是论文发表当天的实现。

## 来源身份与阅读范围

- [ReAct作者仓库](https://github.com/ysymyth/ReAct/tree/6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9)：固定6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9，提交日期2023-07-14；GitHub id565563619、非fork，MIT版权Shunyu Yao。03f5a7完整读README31行、LICENSE21行、hotpotqa.ipynb六单元全部Markdown/代码；所有执行计数为空、无保存输出，不能从Notebook说已重现实验。8579fd读wikienv.py168行、wrappers.py240行；prompts_naive.json仅完整读实际选用的webthink_simple6字符串5893字符和八个键名/长度，其余七值未读。
- [Reflexion作者仓库](https://github.com/noahshinn/reflexion/tree/218cf0ef1df84b05ce379dd4a8e47f17766733a0)：固定218cf0ef1df84b05ce379dd4a8e47f17766733a0，提交日期2025-01-14；GitHub id617325145、非fork，MIT版权Noah Shinn。论文旧noahshinn024/reflexion链接返回404；现README明确列论文名、作者、arXiv2303.11366与项目说明，足以采用为作者仓库，但未调查账号改名历史。README另链reflexion-draft不是本批采用对象。
- ed2b86读Reflexion README113行全部文字/链接语法、LICENSE21行、ReactQA.ipynb15单元及唯一stdout（策略枚举说明）。README两张外链图未在本批查看，外部依赖/示例集/原始运行日志也没有随Notebook自动算已读。其模型运行单元execution_count为空，没有保存题级结果。
- e7cdb9/58934f完整读agents.py393行；58934f另读environment.py101、llm.py29、util.py67行；95cd95读prompts.py142、programming_runs/reflexion.py101行；4e5f39/2ad53b读py_generate.py382行，含全部提示、few-shot、类和工具函数。
- 4e9482读alfworld main.py119、alfworld_trial.py161行；bd86a0读env_history.py52、generate_reflections.py47行。未读取其外部ALFWorld源码、全部配置/提示/日志、utils网络重试实现；不据此保证环境done的语义或总HTTP尝试数。

准备第一次API清单脚本f2a46a括号语法错误，解析阶段退出且未下载；修正后a24427取得两仓库metadata/完整tree，82e184启动下载、63610a完成20文件原blob验证。读取始终用read_text/json，不执行原件。

## ReAct问答路径：七步不等于七次请求

[hotpotqa.ipynb](https://github.com/ysymyth/ReAct/blob/6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9/hotpotqa.ipynb)的webthink循环range(1,8)，最多七个正常动作步骤；每步先一次llm同时取thought/action，格式切分失败时再发一次动作生成。n_calls显式把这次补发算入，n_badcalls另计。因此仅按此函数的正常返回路径，上限可到14次显式llm入口，而不是7次；供应商内部重试不在这里。max_tokens100是单个completion请求参数，不是整个任务输出预算。

若七步结束仍未done，控制器额外调用finish[]，这不是第八次模型决策，但仍是环境调用。空答案也会让WikiEnv.done=True，之后HotPotQAWrapper另算答案EM/reward。因此done与答对在原实现里已是两个不同对象，不能从Episode finished推成任务成功。

环境step包装最多捕获十次Timeout，但所读Notebook并没有导入requests到其全局命名空间；wikienv模块自身import不等于Notebook可直接引用。更重要的是search_step的requests.get未传timeout，且消歧可能递归再次search_step；单凭外层七步不能推出真实墙钟或所有HTTP次数受限。本批没有运行网络去触发该分支，只记录静态边界，本书控制器另立合同。

### 动作与观察绑定

WikiEnv保存当前page、lookup_keyword/list/cnt；Lookup同一个keyword会推进到下一条匹配。这是“相同动作可以产生新信息”的明确例子：不能仅比较动作字符串相同就判死循环。Search未找到精确页时只设置候选观察，旧page/lookup状态没有在这条分支清空；本书必须用明确的资料/版本/观察身份，不能把最近一条失败搜索后Lookup的结果擅自归给该失败实体。

Search实现返回解析文本前五句，Notebook提示简写为第一段，二者并非完全相同。get_page_obs和lookup按'. '切句，不是通用语义句子切分器。本书不复制这些接口为现代检索协议。

LoggingWrapper按顺序存动作和返回观察；完整提示里的Thought另由webthink.traj保存。历史记录和最终指标写入时点分开，不能只看某个列表以为所有来源/调用预算都有完整日志。wrappers里的EM用标准化字符串，F1是词元重叠，仍不足以核多条事实/引用；没有获取HotpotQA全数据重新评分。

webthink_simple6包含六个人工演示：查实体—查关键词—消歧—Finish等路径。保留其原始编码异常，没有静默修成作者原日志；示例领域事实没有逐条核为本书gold。README500题示例表与论文的主表/版本设置不能合并为同一基线；没有把README摘要算论文实验复现。

## Reflexion问答路径：AND继续、有限trial和可错反馈

[agents.py188行](https://github.com/noahshinn/reflexion/blob/218cf0ef1df84b05ce379dd4a8e47f17766733a0/hotpotqa_runs/agents.py#L188)使用not is_halted() AND not is_finished()。ReactQA Notebook外层range(n)、n=5，并且只对is_correct()==False的问题重跑。**所读固定实现没有照抄论文Algorithm1的OR继续条件**；只可把那个OR称作已确认的论文伪代码问题，不能宣称作者整个程序因此无限循环，也不能据当前提交反推何时改动。

默认max_steps6，step_n从1开始，is_halted在下一步前检查step_n>max_steps。每个step各调用一次Thought和Action，常规路径每trial最多12次显式动作模型入口；后续失败trial还可能先有一次反思调用。外层试验循环、内层环境步、模型调用、最大输出token、prompt阈值3896是不同计数。prompt检查在整步开始，Thought追加后到Action之间未再检查；使用text-davinci-003编码器估计gpt-3.5-turbo提示长度，不应当作任意模型真实token边界。

Finish设置finished，即使EM错误也终止该trial；下一trial会给反思模板失败信息。答案key存在代理对象，但当前所读组装模板没有直接把key插入模型提示；反馈CORRECT/INCORRECT来自EM。Notebook运行后打印key和util日志记录key与向模型公开答案是不同通道，不能把二元反馈实验包装成现实任务自动知道真值，也不能无证据宣称答案key原样泄漏到提示。

ReactReflectAgent的REFLEXION分支累积反思，LAST_ATTEMPT只留上次轨迹，组合分支只留当前一次反思并拼上上次轨迹。这些不是统一“永远只保留三条”；三条限制属于下面ALFWorld路径。反馈由format_step去掉换行，截短scratchpad替换最大观察字符串为占位符，不是原观察全文。

### 对实验设计有影响的实现边界

agents.py的parse_action失败返回None，调用处直接拆为两个值；不是所有格式错误都会进入Invalid Action观察分支。environment.py另一个parse_action返回(None,None)，且独立QAEnv在curr_step递增前算truncated；其边界和上面agents.py不相同。**ReactQA Notebook用agents.py，不使用QAEnv**，不能拿未接入对象的行为归给Notebook。

agents reset清空step_n/finished/scratchpad而不清answer。所读Notebook仅重试错题，不能笼统推广为任意set_qa复用时都不会受旧答案影响。truncate_scratchpad只从Observation列表取可替换项，若其耗尽仍超阈值会遇到边界；这不是一个对任何输入都必定成功的通用预算压缩器。这里静态记录与本章关联的边界，没有扩张成整个仓库修复。

prompts.py在动作提示中允许“任意必要步数”，而控制器实际上有步数上限；本书会把可用预算也写进模型可见状态。反思提示要求诊断“可能”的失败原因，而不是提供已证实因果；执行器仍应核对下一动作。

## Reflexion编程路径：内测、最终评价与多次采样

[programming_runs/reflexion.py](https://github.com/noahshinn/reflexion/blob/218cf0ef1df84b05ce379dd4a8e47f17766733a0/programming_runs/reflexion.py)的外层继续条件也是cur_pass<pass_at_k AND not is_solved；内部cur_iter从1起，先做初始生成，再在cur_iter<max_iters时反思改写。max_iters≥1时一次外层尝试最多max_iters份实现，改写至多max_iters−1；参数0仍会先初始生成，所以需要先定义合法配置范围。生成内部测试本身也有模型工作，不能把实现份数当所有调用数。

内测通过后另调exe.evaluate真实测试；改写最后一轮即使内测不通过也会做最终评价。初始实现若通过内测，无论最终评价成败，这条分支都会break外层循环，故不能凭pass_at_k名称断定所有未解题都尝试了k个候选。未读取executor/factory/网络模型底层，不宣称它提供本书需要的隔离或总预算，也不从driver中的timeout=10推广为整条链路超时。

py_generate.py的self-reflection常量明确要求几句话解释失败而非实现，PyGenerator.self_reflection把对应常量交给generic helper；这与论文附录C.3重复“改进函数体”的文字不同。调用链至helper的内部组装本批未读，不假装已核全部精确消息、所有版本或实际生成内容。

few-shot本身也可能有错：实际传入func_impl的ADD示例同时列add(1,2)==3和==4，改成加法不能满足两个冲突断言；self-reflection第二示例一开始就访问nums[right]，却把空列表标为Tests passing。正文不复制它们为通过测试，未执行这些示例。fullJustify的提示声明至少一个词，却用空数组作失败例，说明测试是否属于输入合同也要核。某些辅助缩进修复函数包含exec；本批只读文本，且本书不复用这种执行路径。

## Reflexion ALFWorld路径：重复动作启发式并非论文文字的逐字实现

main按trial_idx<num_trials循环，每轮run_trial跳过已经成功的环境，并累加num_successes。因此其总成功比例是历史累计 solved，不是每轮重新执行所有环境后的新成功率。use_memory为真时，最后一轮之后仍会update_memory，即使随后没有新trial；这次反馈生成也要计入成本。

alfworld_run此固定提交采用cur_step<49，与论文所述动作超过30的启发式不能直接画等号；每次llm内部为过短输出最多试6次并改变温度。这里最多49次环境step并不意味最多49次供应商调用。最近三条memory传入，每轮新环境记录自己的轨迹；没有推断尚未读的utils网络重试层。

EnvironmentHistory在相邻两次action文字相等时就置exhausted，不比较Observation或状态版本；alfworld_run先执行该重复动作、拿到观察，再检查exhausted。它与论文“同动作同响应超过3次”不是同一规则。本书自己的循环检查会包含可见进展与来源/观察版本，不能用动作相等无条件判死循环。

alfworld_run读取info['won']到reward，但返回成功的条件用done，不用reward；外部ALFWorld实现未读，因此这里只说当前函数如何判断，不声称环境done必然代表成功或必然有bug。任务终态要按实际工具合同定义，不能从名字猜测。

generate_reflections仅为失败且未skip的环境生成新计划，输入可以包含最近三条旧计划；输出新增到memory。没有梯度更新，也没有自动证明反思内容属实。反思few-shot原文件和完整历史日志未读取，已读driver不扩展为全部经验数据通读。

## 对Lab93的采用结论

本书控制器须有独立的决策次数、工具执行尝试、重试、原始响应/观察字节和逻辑时间字段；初次调用、格式失败、超时、额外反思与最终核验不能藏在“步”之外。停止记录保留原因，完成验证独立保存，未验证/未知不能默认为false或true。

重复读取只有在状态和观察身份都无进展时才成为循环信号；同参数的Lookup可推进游标，版本更新也可产生新材料。即使没有触发重复检测，硬上限仍能阻止正常返回路径无限取新动作。真实挂起/取消、跨进程恢复和不可信观察分别需要明确范围，不能把离线逻辑时间夹具声称成生产服务取消保证。

不照搬作者搜索/厨房/生成代码任务。用已存在的课程记录建立原创行动提议与观察，先冻结输入和预期，再编写控制器；默认只验证作者设计轨迹，不计模型Agent成功率。
