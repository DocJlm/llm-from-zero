# Lab94模型路线：输入、费用与中断结果怎样对应

这是完整实验设计，不是已实现适配器或模型测量。generation-design.json为权重/模板/token/资源配置及18个run清单；本文件补持久请求边界。作者52场景默认不创建requests.sqlite3、不调用模型；这张表不能被用来编造模型轨迹。

未来模型run仍保留应用state.sqlite3和教学tool.sqlite3，额外以model-ledger.sql创建requests.sqlite3。它只掌管生成请求/响应，连接与事务纪律同主合同。三个库不跨库原子提交；通过proposal_index和原始响应SHA核对衔接。应用的作者计数字段model_requests_started在默认路线为0；live报告必须单独从model_requests行数核实际预留请求数，不能从应用proposals_admitted推算。报告同时列application_counters与model_counters，不把它们的同名字段偷换。

每run只有一个模型生成写者。按以下顺序执行：

1. 先验证应用权威/当前task/权限。若已有待处理save意图或已准入final，先恢复它，不产生下一请求。应用终态通过重核后直接返回。
2. 用应用next_proposal_index查询请求表。该index已有response_saved时，先核消息/响应/token身份、原输入合同及当前范围，再把保存的原始响应送入准入一次。若应用已经准入，则核对应proposals.raw_sha相等并处理该意图，不能再次准入。
3. 该index已有reserved/unknown/error时停止，分别记model_execution_unknown或model_error；不能为了继续把行删除、把index换一个、免费重发。reserved可能在真正进入generate之前退出，因无法仅凭持久行证明没开始，保守保留未知并占预留额度。
4. 没有请求行才组装当前完整messages、渲染并tokenize。保存UTF8原字节/消息SHA、prompt字节、全部input IDs及输入身份。核输入≤7680，输出allowance=min(512,4096−sum已知generated_tokens−sum未决reserved_new_tokens)，并核输入+allowance≤8192；不截断。请求数上限8，app准入等其他预算维持主配置。超限明确停止。
5. 在单个请求库事务中再次核行不存在、行数/累计token额度，插reserved行并COMMIT；此后才调用generate。请求ID由run_id与index构成，模型请求前持久预留数增加一次。请求墙钟包含tokenizer后处理，不把跨worker重启清零。
6. 成功回包保留完整new token IDs（含EOS）、未经修补的raw decode、停止原因；在同一事务更新为response_saved，写这些原字节/摘要/实际generated_tokens。核实际长度≤reserved且IDs与decode互相对应；未知不补0。如果max_new_tokens耗尽且输出未完成，仍保存原回包，finish_reason=length，拒绝用于交付，不做JSON补完。
7. 响应落盘以后才送应用准入；请求库COMMIT与应用COMMIT间退出，步骤2补准入。应用提交后而父确认丢失，由应用日志及原raw_sha核对，不能重生成。

生成异常：仍持有完整原回包时保存原回包及真实finish_reason；没有完整输出时写error/unknown，generated_tokens=null，按reserved上限占预算。实际部分token若可得，放独立诊断，不能称完整响应，也不让未知从累计上限消失。取消仅作用于自己创建的本地进程；保存请求取消、实际退出/未知分别状态。调用方不支持取消时不宣称远程任务终止。本设计不使用远程API。

父驱动器始终维护全run单调时钟，最长1800000ms，包含首次和恢复的模型载入。单请求最长min(300000ms,剩余全run时间)。未来worker载入固定revision、本地文件、trust_remote_code=False，eval/inference_mode；seed0、贪心、batch1，重启重新建prompt和模型，不假设KV cache持久。父本身崩溃后的总墙钟恢复不在本次保证内。

中断条件after_tool_commit_once只在第一次有效save真正工具提交后触发，model response在这之前已持久保存。恢复查询到工具回执后，继续用下一index生成final；不中断条件也经过相同的持久请求/工具合同。若模型第一答格式错、先final、卡片引文错、根本没有save，保留失败/未到达中断，不用作者提议替代。两条件实际工作量可以不同，报告资源用量与各层评价，不只比“通过率”。

CPU使用FP32/threads2；单GPU记录硬件/驱动/PyTorch/Transformers/tokenizer版本，默认FP32，支持的BF16另建profile；GPU计时前后同步，区分载入/生成/主机恢复，显存记录真实peak allocated/reserved。多GPU按排序后18个run ID索引模实际GPU数分派，一个完整run（包括恢复）留在同设备与独立目录。每profile都保留18个结果或missing/failed，不把未运行的其他硬件profile记成0秒/0显存。

评价逐run保存：输入身份、请求预留/完成/未知、实际tokens与预留tokens、进程/应用/工具恢复、资料/记忆装配、机械引文与逐claim语义评审。TS01必须区分8和80，TS02保留未知，TS03不编切法。所有人工判读在run停止后进行，不回灌expected给模型。若资源不够，报告未执行与所需配置，不能用作者夹具生成速度或效果分数。
