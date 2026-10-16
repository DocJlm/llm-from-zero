# 1610第9节/D：双工资源与完整设计材料

2026-10-17。48268b核父03354f6b603c381b8ad6a3a0be9e0c75f7a801e5=origin/main且洁净。上一批训练目标设计与部分CPU运行已落盘，Gloo失败保持；本批推进完整D材料与第9节。

## 取得与读取

0ecd4b取得Moshi当前HEAD e6a55d2722a65870ef52a6c9f6ecfc0e90f38362（2026-05-16）、树、模型API和选定文字/代码，全部终态成功，无权重下载。模型Moshiko BF16的revision2bfc9ae6e89079a5cc7ed2a68436010d91a3d289，三个选定二进制上游总15760697814B。代码版本声明0.2.13；不能把Git提交等同同版本PyPI包逐字一致。

新全文文字五文件：根README296行（63d08d加2ca6c6/9a9c1b补齐截断尾段）、pyproject、模型卡、server287行、包__init__。两份MIT许可在dac36e全文复读，37a639确认彼此及旧根MIT逐字相同，记重复而不新增唯一全文。loaders、LM和transformer只选读采用范围，具体区间见JSONL。当前Mimi/所有其他模块、依赖SDK和前端并未通读，不称完整新版本审核。

dac36e下载三份源码/许可后，CC-BY纯文本URL返回403，命令退出1；37a639保存已成功三文件身份与失败，未重试该txt URL。随后通过官方legalcode.en网页实际阅读许可正文八节及附带说明，来源URL和页面阅读范围单独记录；没有本地HTML/文本快照或SHA，不虚构下载成功。只采用许可归属/修改/链接保留等必要观察，不扩展法律判断。

## 采用发现

- 当前RingKVCache位置使用last_offset和delta<=0，和旧快照疑点不同；MHA按weights_per_step区分是否尊重执行掩码。仅检查实际采用的小范围，未声称全部缓存/异步batch正确。
- 当前服务器将host传给web.run_app；首输入声学帧明确忽略并reset Mimi，D10安排声明的初始化静音。warmup无条件CUDA同步，不把CLI的device字符串当CPU可用证明。
- LMGen每次只收一帧，max_delay1首步None，gather返回文字+自身8层；原关闭路径未见完整有限flush。kind0/1/2、整会话lock和缺少取消/generation消息决定作者控制/观测边界。
- 旧模型无config.json，from_hf_repo仍先查询配置；显式本地三个路径不自动消除该请求。设计以直接CheckpointInfo和固定默认配置加载，默认dist.tgz另下载不可混进身份固定条件。
- 根README同时列PyTorch q8 experimental与旧“不支持量化”说法，记录不一致，本路线只固定BF16，不推广其他后端。模型卡声明英语，U06中文只作范围诊断；“200ms”或24GB提示不作本项目实测。

## 作者设计和实际检查

0a2ea1冻结duplex-cache-inputs-v1.json；0db4c7全文读并执行88行原创probe，两个源类的3组14步CPU检查通过，结果保留在duplex-cache-v1。它不是Gloo恢复、更不是Moshi模型推理；A1/A2/B/C/前端/训练首跑均未重跑。

2a9e02写全部原创材料及计划，74f48a澄清源PCM尾部与编码后尾部不同、每项预热后重置/设种子；cc4159冻结D_SPEC_V1.md及两个JSON与双工资产表。61文字（20TTS/2参考/25训练/6验证/8测试）、6对话脚本，583主计划及120评价项；D07等一项有多请求，不能把703项叫推理次数。计划中的1260个TTS输出槽均无实际结果。

4df5f0写第9节十二小节及五个限定范围来源条目；f64da2严格KaTeX/Markdown与链接检查通过：九节88小节、334公式/84显示、10代码块/46表/63正文外链、16来源条目。前八节读者内容保持，正式1610仍不存在，当前241正式页面未变；这不是整章语义审校、六答案、浏览器或公开站点验收。

完整D方案已经给出材料/条件/资源/流程/计时/失败合同；真实适配与执行状态分开，未下载权重、生成声音、做听者评价或启动服务。后续六份答案、全章审校/交互/正式接入及全书范围继续。

16e864的设计/CLI检查session86449经2b613e确认终态成功，336项通过，收据speech-generation-d-design-check-v1.json为44034B/SHA998245662e7d806e583fb394abbbc8962513755d0ae0132ced46bcc148f63ffa。7a0b80对三处正文叙述澄清后得静态v9，候选138136B/SHAbe7adbf05ad10d00880e0bd03ea4626222e777564e3940b708e48b8d3f0c8530，结构/公式数不变；人工采用复核见d-chapter-check-v1.md。
