# DPO 原文与固定代码：root 回核记录

2026-09-20。本记录在合作阅读包冻结前开始，最终包身份接收另记；不把root局部回核算作另一次27页全文阅读。

## 实际阅读范围

root 已全文读 `preference-primary-paper.md` 与 `preference-primary-code.md` 当前完整笔记。原论文2305.18290v3（PDF SHA92cb3a2b71362acda98a789b03d88688fd33cf5fcf13f81d2b1de30ee7d3b67a）实际全文读物理p4、5、15、17、20的TXT，查看p17整页PNG。其余论文全文/图表阅读由合作代理完成；root没有逐页重读。

固定官方代码 f8b8c0f49dc92a430bae41585f9d467d3618fe2f：root实际读 trainers.py45–116（完整preference_loss及_get_batch_logps）、212–274（concatenated forward的调用段、完整get_batch_metrics及下一方法开头），preference_datasets.py214–278（完整tokenize_batch_element）。未执行/安装该仓库、未拉取原始偏好数据与权重，未检查所有训练器实现。

## 原文符号不一致确实存在

p4式7以chosen−rejected为margin；p5正文的梯度权重为sigmoid(rejected−chosen)。p20原附录Python也使用policy chosen log odds减reference chosen log odds。

p17原图中的式21和u定义却写rejected−chosen，后面的最终梯度又写了负号乘sigmoid(chosen−rejected)与chosen/rejected梯度差，不能同时与式7、正文和代码一致。该差异不是TXT抽取造成。后续教程采用正文与代码一致的定义，并直接说明按哪一个式子展开。

令m=beta[(log pi_w−log q_w)−(log pi_l−log q_l)]，L=−log sigmoid(m)，则dL/dm=−sigmoid(−m)。例如beta=1、同一三候选softmax策略pi=(.6,.2,.2)、q为均匀分布，m=log3，正确权重1/4，附录错误权重3/4。此处是手算的符号反例；不能用m=0检验，因为两个sigmoid都为1/2。本段没有宣称root运行了新的差分；合作包的独立差分结果待正式接收。

## 推导与实现边界

- KL方向为pi对q，固定r、q、beta后，在可归一化且适当支持上，J(pi)=beta logZ−beta KL(pi||pi*)。无限序列空间须检查Z有限；神经网络受限参数族不因此保证达到最优。p15把Z说成只依赖x/reference时隐含固定r/beta，教程应把这一条件讲出。
- 两回答同一prompt才可取消同一个logZ。规范化隐式reward不等于从有限标签唯一恢复人类真实满意度，更不是事实正确率。
- 原代码对回答位置先序列logps求和，再对pair求均值；不把它改成token均值后照搬原证明。模型输出位置与label移位一次，prompt最后位置预测第一个回答token。
- reference在no_grad中计算，优化器仅更新policy；返回的隐式reward日志detach不代表主loss断梯度。初始化相同policy/reference得到margin0，和原模型是否会回答无关。
- beta趋零使固定策略下的loss趋log2、梯度趋零，不等于reference_free开关。reference_free对训练margin与日志reward的行为也不能混为一项。
- EOS先追加再截断，所以原实现长回答可能失去EOS；显示字符串保留原长文本，不能靠打印的字符串判断实际训练内容。分别分词prompt/response也不同于无条件整段分词。
- 原函数没有空回答目标拒绝，sum模式0并非正常有效监督；本书新实验应在进入更新前检查。右PAD被忽略的是位置，输出词表里PAD等类别仍参与softmax分母。

## 后续制作

已将1007/Lab55设计交给原阅读代理：有限候选分布说明Gibbs/KL/BT重参数化，小型原创因果模型检查序列概率、不同长度、pair分母、冻结reference与实际一步更新。先固定数据/参数/预算，再实施；不依赖Lab54还未完成的最好输出，不扩为PPO/DPO性能比赛。1006由另一代理负责奖励模型与偏好数据的先修讲解。

## 最终研究包接收

作者冻结SHA为 `f4d7f9c50139501b361445fda3aa8151c71348f4bed65daddfee38dda5a4251d`。root另全文阅读最终交接、checks笔记和原创arithmetic/verify两份脚本；`dpo-primary-root-intake.py`核18研究文件及69来源的大小与SHA。作者的论文/实现笔记内容保持上述已读范围，没有把来源身份核对算为补读。

root实际重新执行作者的只读验证器，80个构造logit坐标的独立算法差分最大误差 `5.569850136666332e−12`，异工作目录完整报告一致、已有结果拒覆盖及旧报告数值不变均通过。此处复跑的是作者提供的独立验证器，不宣称root另写一套80坐标算法。root审阅其直接exp概率计算只用于有界fixture，±1000稳定性则由算术脚本的softplus实现检查，两者适用范围不同。

原始来源、阅读记录、算术结果和局部root回核可作为后续课程依据；1007和Lab55仍未制作完成，本批只备份研究。未重新执行上游、训练偏好语言模型或测量真实胜率。
