# 1509完整消息分词探查

2026-10-06。输入先提交3335909并push，再执行九条固定探查。01af12启动session70546，762ace确认exit0；没有模型权重、前向、采样或服务请求。结果603095B，SHAf52b2ae48effc2160a5ba053bdea7ea19fdd2700b3b0f59fbf176668b921895c。脚本elapsed1.248秒从导入后开始，含tokenizer构造与探查，不是完整进程时间或生成性能。

## 实际输入长度

| 输入 | 完整模板token | 单独两条content合计 | 差值 |
|---|---:|---:|---:|
| Q01原三条资料 | 360 | 343 | 17 |
| 同资料逆序 | 360 | 343 | 17 |
| 同JSON值、紧凑序列化 | 304 | 287 | 17 |
| 相同消息、thinking=true | 356 | 343 | 13 |
| 相同消息、无生成前缀 | 353 | 343 | 10 |
| 空资料列表 | 193 | 176 | 17 |
| 长首条加短第二条 | 4286 | 4269 | 17 |
| 字面模板符号 | 243 | 226 | 17 |
| 组合重音与预组合字符 | 247 | 230 | 17 |

这些数只对应已冻结的完整system/user消息、Qwen3-0.6B固定模板与当前分词版本。不能把17写成任何聊天输入的固定开销，也不能从逆序同token数推论模型行为相同。紧凑序列化改变模型收到的字串，即使JSON解析值相同；它不代表回答质量等价。

每条都实际核apply_chat_template直接返回的IDs与“渲染后add_special_tokens=false编码”的IDs完全一致。主配方add_generation_prompt=true、enable_thinking=false，实际输入结尾包含assistant头及空think块；这段是输入，不是模型产生的思考。dd192e限定读当前tokenization_utils_base.py1642–1693，看到模板渲染后确实用add_special_tokens=false调用分词器，未扩成全文件阅读。

## NFC不是原文复印

5a9231核tokenizer.json normalizer为NFC；九例中只有组合重音例decode与渲染原文不相同。dd192e只对保存的IDs做底层decode，没有重跑模板或encode，确认其余八例原样恢复，全部九例decode等于NFC(rendered)。

唯一差别是rendered码点[557,559)的e加组合重音，变为decoded[557,558)的é。原件字符、渲染字符、模型编号、解码文字需要分别保留；不能把decode结果覆盖来源，或据此给引文伪造原字节位置。

Lab91采用严格原文quote匹配。预组合Café若在只有分解Cafe+重音的原文里找不到，会在引用机械层拒绝；这只表示不符合逐字引用合同，不等于两者语义不同。若以后采用规范化匹配，需要另建可回溯位置映射和消歧规则，不能静默改现有计次与范围。

## 资料里的字面特殊符号

字面资料中的im_start被识别为ID151644（listed_special=true），位于user_content；think也得到added-token ID151667，但listed_special=false。括号内的“special”配置与是否有独立token ID不相同。

主实验因此明确拒绝原问题/资料中的三种角色边界字面：im_start、im_end、endoftext，保留原输入与拒绝理由，不删字符后继续冒称原输入。该限定旨在避免本教学协议的结构边界混淆，不是对任意提示注入的安全证明；其他资料文字也不能授予应用权限。

## 回读检查和下一步

dd192e回读九条完整输入、全部6702 token的offset范围、attention mask、added token原字串与模板身份，另核四文件SHA和已存Lab90主请求SHA。native offset合法不代表可直接作为完整引用的语义定位；最终仍以原件/文本字段和明确引用计次规则为准。

Lab91冻结22请求、51人工响应、16异常输入，读取8个既有Lab90来源并另有10条作者材料；尚未实施打包和响应检查，也没有模型结果。2361f5生成成功；第一次9b48a9发现rejected原请求没有history，28be43核实际键后保留null，不捏造历史状态。生成前无Lab91目录，失败没有留下半批输入。generation-design只给CPU/单卡/多卡具体参数与保存项，未执行。
