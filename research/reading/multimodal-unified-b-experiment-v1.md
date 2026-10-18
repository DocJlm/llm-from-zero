# Lab113 B实现、有限验证与D资源方案

2026-10-19（本轮收到用户环境日期更新后采用）。父2e22fd0017304c4f20240a9dd5e3fc66922e742b；dabd48确认洁净与HEAD，get_goal实际active。上一轮与本轮均progress，没有阻塞。

## 设计与实现

先冻结B_EXPERIMENT_DESIGN_V1.md及b-experiment-v1.json，再实现b_unified_experiment_v1.py和b_probe_v1.py。模型为原创两层/宽64/四头Transformer，Q为11类，图像为像素epsilon；显式协议token而非自然语言模型。shared84759参数、separate339036参数且初始化函数相同；full/brightness_blind配对；输入不消费target、属性元数据或ID字符串，问题类型从input模板解析。

69位置Q/G、133位置R/E；源图与目标噪声图分块双向、外部因果。干净源图条件不同于原版Transfusion图前加噪。固定Q/R/G/E周期、global8/micro2、2000更新、AdamW、32步eta0 DDIM；十二全训练作业2×2×3在b-plan-v1，全部not_started。存在小模型实现不等学习质量已验证。

train/sample/select/mixed均有真实CLI；正式选择改用资格补充b_select_complete_v1.py。checkpoint绑定配置/源码/数据/环境/profile，CPU/完整更新边界恢复，支持raw图保存、全请求分母和逐项错误。mixed是显式G→Q程序编排，Q读取实际生成RGB；不声称自主混合解码或持久统一KV。

## 实际运行与范围

719618语法编译通过；00010e启动有限检查session77790，74b5bc仍活后继续同handle，4fffbf终态exit0、九组首次全过。没有把观察等待当失败或重新启动。

- B01：篡改target/attribute/family/ID、用等价像素加载键仍同输入；288明暗配对blind相同/full不同；非法问题模板拒绝。
- B02：69/133长度和Q11类/图像64×12；改未来噪声与t，源前缀隐藏逐位不变，目标输出改变。
- B03：参数量84759/339036、相同初始函数；分离模型Q反向只有Q核心有梯度。没有在这一项更新优化器。
- B04：训练加噪反解最大误差2.98e-8；32步解析epsilon oracle恢复常量目标最大误差0，索引999→0唯一降序。不是模型质量。
- B05：micro2/8梯度最大差5.960464477539063e-8，低于预定2e-6；无优化器。
- B06：实际train一步、resume到二步、连续二步，共4次optimizer调用，CPU模型/AdamW/next_step/RNG/protocol逐位一致。损坏SHA文件及改micro拒绝，文件保留。
- B07：sample真实CLI四请求（每任务1）、图像两步；四条status=ok，三份raw浮点/SHA，评价分母仍672。未做32步完整validation/test。
- B08：人工指标排序和五类拒绝（test、partial、步数、SHA、profile）；未做完整训练后的选择，不能称120点完整选点验收。
- B09：mixed两步两图/八文字/十段，图像ref/实际像素SHA匹配；图像均不可解析，truth_available=0，不冒称正确回答或高质量生成。

1ffdab读回sample元数据和真实更新日志；毫秒数仅为这些小调用的实际记录，不外推硬件成本。d21044复核B源/配置/原规格与补充检查身份、八个正常tensor文件SHA、29相对链接及候选旧正文。故意损坏的pt按拒绝材料保留，不当正常恢复点。无下载预训练权重、无GPU、无新依赖、无完整训练。77790已终止，无后台服务/浏览器。

## 两项审校修正，原证据保持

发现旧选择器在R部分失败时可能偏好很小的条件MSE。先写B_SELECTION_ADDENDUM_V1.md，再加b_select_complete_v1.py：要求96个R全部格式有效并计分，再用旧排序。37f8f4用人工反例证实旧规则问题，0/1/95有效R拒绝、96接受，未增加训练或改模型源码/检查点身份。所有预定十个validation目录仍应由调用者按计划完整传入；CLI不会自动补跑缺少的点。

D_RESOURCE_AND_RECOVERY_V1.md覆盖B CPU/单GPU/独立多GPU作业与推理/DDP/切分的具体合同，C实际资产另补。37f8f4核计划12/24000更新/80640验证请求及参数/注意力字节整数。后续作者复读明确16P在动态grad=None场景不是固定下界，用D_MEMORY_CLARIFICATION_V1.md纠正解释，原D和算术回执不变。无硬件峰值/成本虚构。

## 采用资料与作者审校

PyTorch2.9 torch.load文档turn880view0的68—115行：weights_only/map_location及state_dict读取范围；serialization页turn881view0的160—202行与turn881view1的260—277行：保存状态字典和受限加载。只计采用段落，不计整页/整站/源码通读。Context7版本查询中部分片段指向main，未冒称固定2.9.1源码已全文审计。实际runtime为Python3.13.7、torch2.9.1+cpu。

DDIM采用已有2010.02502v4原文与源码阅读记录，508f41只回看既有说明采用部分（输出存在截断），没有增加DDIM论文或整个旧说明全文通读信用。原创求解器不复制上游文件，eta0公式与常量oracle分别检查。

b97ce7完整复读B设计及资格补充；f28fb8读D和16P说明；03a7d3读README新增执行段落。主候选只更新制作状态，整段119106正文bytes原样；34a0e7静态v12通过，仍1—7节94小节/202公式/57显示/7表/40来源，130292B/SHA 8f037080ee803009f2bb749a4c05b5f90b3c460ade82c922be6a96d4c43f9d3b。正式仍242内容+7导航，无全站build/browser。

## 下一步

C公开模型的固定版本/真实资产/许可/采用路径、请求与评分适配、资源补充；随后第8节把B/C/D完整组织、题解/交互、全章作者审校与正式1617。B完整设计和有限实现已交付，不再列待首次制作；用户只要求完整实验设计，12全训与120验证点不应自动变成必须执行的后续任务。C也不默认下载权重或付费。

统一单元后证据综合项目、多模态收束、第17编、模型家族、原文带读、Datawhale实际逐篇阅读、全书验收与最终公开范围保持。无新独立代理或Datawhale信用，持续PRIVATE仓库同步，Goal保持active。
