# 1607：Lab103请求投影、有限评分与完整分母接收记录

2026-10-16，承接0a49f87468cc3d7b0e535eefe88825cb7d73a85d。上一轮是实质进展：HallusionBench来源闭合、31图/90任务冻结、候选1—5节与私有推送；本轮推进请求与评分，不重造材料、不重跑旧探针。

## 事前决定

先保存evaluation-spec-v1.json与evaluation-cases-v1.json；bda973核SHA分别为bc7c92c934146b66dfb502432d7ff2d30ba0b3d283f755667b4fadbc7f865a3c、c107706a22ca83f2d9303a06f2e6cdc9ccf7859ab53dac2abe5d486201972688。之后才实现evidence_eval.py、authored_fixtures.py、prepare_requests.py、score_predictions.py、verify_evaluation.py。规格保留declared_before_implementation历史状态，当前完成范围由本记录和结果接续。

有限解析只做ASCII六种首尾空白/大小写，整数0或1—9开头至多9位，拒前导零/全角/负数/浮点/包装/解释。v1每题attempt1，重试另建run_id；运行头绑定材料/协议/注册表和执行来源。已知boolean金标38行，混淆矩阵仅合法yes/no子集，覆盖和排除状态另列；F1用计数直接算，零分母null。

完整注册90、组18、边72。仅关系保持不等于两端正确；unknown==unknown可满足保持诊断，却不能令已知base成功。分片按冻结记录位置取模，运行头完全相同、全部分片索引恰好一次、只接所属ID；片内缺题生成missing，整片缺失拒绝。按完整集连接后一次汇总，不平均分片分数。

## 实际执行

ad6bdd五Python文件AST通过。6a94b6终态exit0，一轮69/69：24解析、11投影、8聚合/分片、24非法输入、2组CLI保护（每组分别执行准备器/评分器，共4个拒绝子进程exit2）。报告results/cpu-contract-v1/report.json53305B/SHA0e2e27670152accd544aba0013f0d18c7b57d9b69e1521347ce5be5bddd1eeb3。

全oracle90/90、18/18、72/72；全yes27/90、0/18、17/72；全no11/90、0/18、3/72；全unknown26/90、0/18、0/72但32关系匹配；空预测0/90、90missing。混合反例85/90、13/18、61/72，二分类覆盖37/38、TP27/FP1/TN9/FN0、F1=54/55。五个失败分别错答、length、作者error、前导零invalid和missing；这不是模型或服务故障实测。

93a326准备器一次实际exit0，90请求全部保存读回，18无图、81图像occurrence、22份唯一像素传输PNG。原允许图23份中的S01-base/bytes像素相同，因此共存一份PNG；每个请求的顺序和重复仍保留。模型输入只有text/images，重新由RGB字节创建PIL对象，filename/info不传入。请求回执仍含外部ID/hash，文档明确不能整个作为提示发送。报告6866B/SHA2ec718221c130883c1fe11c18ef5bd8403507a1b73e737716fb5503f6e179c8d。

66b4da独立score_predictions CLI以A08三片2/0/1顺序读取并完成，exit0；scores.json59538B/SHA2c0de7acf3713c3a8290258f2c02648c65a5554b41df539b1c2b109365b8c902。fbc6b3读完69结果摘要、四CLI拒绝输出、五失败完整预测，并逐值比对独立CLI与A06的summary/90行/18组/72边一致。CLI从一次读取的原始字节解析并复制输入，避免二次读取不同字节混入结果。

## 采用与边界

README/CONTRACT更新当前实现，EVALUATION.md给命令、schema、请求隔离、分母、反例和真实范围。运行输出含作者来源说明；外部model_predictions标签只是提交者声明，评分器不认证真实模型来源。当前未载tokenizer/processor/权重、未做forward/generate/API/GPU/多卡通信。CPU合并作者文件不是分布式推理。

候选由1—5扩为1—7节，46386B/SHA3a07890fd6ed7bffb1779c9f9d838bbba762b72f5d06b97a769fb73fa1ee93d2。第6节拆短答/解释/区域证据、裁判看到的信息、校准与分歧；第7节采用实际请求隔离、输入/运行身份、结束状态、混合反例、恢复与重试合同。仍partial_unintegrated，第8—9、六完整解答、交互、全章接入验收未完。正文没有伪造模型概率或性能，例子与真实离线检查分开标明。

下一步读取本项目已有固定Qwen2-VL输入协议与可用本地环境，针对Lab103新增真实processor的无图/单图/多图/重复图检查和可选模型运行协议；不为此重跑Lab102旧实验或默认下载权重。随后完成剩余正文/练习与交互。新Datawhale唯一全文为0，原来源不复读；网站231+7未变，无构建浏览器或公开站点。当前完整Goal继续active，15编审阅已完成，16编无新的子代理范围。
