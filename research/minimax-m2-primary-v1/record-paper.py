from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-primary-v1'
notes=[
'摘要将229.9B总量与9.8B激活分开；Figure1是M2.7主图，不能挪作2025年M2首发成绩。',
'引言把环境/奖励数据、Forge和M2.7自演进分开；29.2T为预训练量，算法与数据在系列内继续演化。',
'62层3072宽、48Q/8KV、256专家top8，全层注意力替代Text01混合结构；训练期routing bias联合优化的说法待与具体发布实现对照。',
'表1是在17.8B总量/2B激活、500B词元小底座做消融；MTP的MMLU39.8到39.7反例不得被consistently措辞抹去。注意力取舍依真实多跳与基础设施条件。',
'表2在128K计数检索和语法书翻译退化明显，32K两检索项持平。MTP1到3模块复制初始化，先冻结主模型再联合训练，不是随机增层立即可用。',
'表3SWA在ARC/IFBench/XBench/retail反而较高，不能写全任务都差；预训练19.9T常量阶段加9.3T衰减，8K到32K到192K。',
'Figure2核共享embedding/head、归一化与投影后Transformer模块；后续长文包含PDF与同主题打包。SWE从许可/合入/测试条件选PR。',
'Figure3六处理阶段加最终产物，非七独立算法；编译语言环境构造需专家反馈；不同PR类型应路由至不同验证合同。',
'BugFix用F2P和P2P，新增功能不强套旧接口失败测试；SWE-Test倒转任务要求写测试。代码审阅仅近似验证，不能和可执行测试同等确定。',
'AppDev专家meta query、MinHash和rubric先筛题；prompt distillation采样丰富指导、训练选择性删指导，是明确分布设计。',
'AaaV先执行硬门，再交互与视觉；截图好看不能抵消无法运行。Terminal-Gym筛StackOverflow可脚本/可验证场景。',
'Terminal任务去提示仍用统一测试；难度校准依参考solver通过率。Cowork四域使用真实工作区与格式相符验收，不是单一judge覆盖全部。',
'搜索任务要求实际检索证据；办公任务按行业层级合成并清虚构实体；金融从真实工具轨迹倒推任务，不能把数据存在误当回答正确。',
'工作簿验收先外部引擎重算再值级比对，形态可变才用rubric；幻灯片需运行/功能/布局/渲染视觉各层。',
'推理数据分别扩题、扩解法和调混合比例，强调OOD；通用写作/QA/多轮保持工具与无工具两类，具体分配未公开。',
'角色扮演是独立长时序一致性数据轨；SFT把思考、动作、观察交错。RL模型边界以生成接口为界，其余视为环境。',
'式1任意上下文变换；训练原子是实际(state,completion)，episode仍可传奖励。式2总有效长度分母与sg、式3零下界已视觉核；提取器破损符号用PDF而非猜测。',
'式4未折扣reward-to-go减trajectory baseline，式6含gamma，关系与baseline定义未完全说明。alpha/beta/h函数及阈值未知；停止sg增加的是乘积求导项，不照抄second-order表述。',
'阶段内混合四域、阶段间调整比例/上下文/难度；式8是工程目标描述，未给出普遍收敛证明，方差受控不能单独推出单调改进。',
'Figure4代理、网关/数据池、推理/训练三部分解耦；黑盒指代理内部不可见，不等于训练第三方模型隐藏权重。',
'白盒段backpropagate through context transformation措辞不能扩展为可对任意离散删历史求导；window以最老未消费编号为锚，不随完成顺序随便滑动。',
'Figure5例N8/W4、最多乱序3、lag10需一条一更新与持续补充等假设；W=.3N是作者经验非保证。prefix tree先共享计算后独立loss，不是删除重复样本。',
'Figure6后续请求共享同一前缀；等价要相同位置/掩码/权重与随机语义，40倍是作者上限缺完整载荷。MTP以topK KL随RL共同训练，PD解耦和全局KV池是系统优化。',
'式9/10保留先前思考再观察；ablation句子按字面把stripping和gains连在一起，与本节意图矛盾且无数表，需标为措辞疑点。M2.7自演进由人设目标审核。',
'Figure7对比无思考/集中思考/交错思考；100轮scaffold提升30%是内部口径，30%-50%日常工作份额也非全自动训练证据。',
'Figure8明确人主导计划和大迭代，模型执行分析；默认温度1/top-p.95，声称同scaffold需结合下一页GPT例外看。',
'GPT5.4代码题用Codex，其他用改系统提示Claude Code；Terminal部分引用官方成绩。MLE22竞赛/A30/24小时/3次；搜索超过30%上下文删assistant/tool历史。AA推理pass@1，不能和M1采样均值混用。',
'表4共23行，M2.7对M2.5的MMLU-Pro85.2到81.8下降，其余22上升；内部与公开测试区分，缺值不是0。',
'Figure9只选11个共同报告项，不能推广成所有指标单调；AIME2025不同于表4AIME2026，M2 BrowseComp明确引HF44分。跨版本提升不隔离数据/算法因果。',
'MLE最佳9金5银1铜共15/22与三次平均66.6%不同口径；图10蓝any-medal与红CV-selected曲线明显不同，横轴有效累计时长超过24，原始数据缺失不可改画为本方实测。',
'结论延续系列经验，不作为计算量强弱的独立证明；参考目录上半读取，模型卡年份/URL是文献记录，不自动当最新可用资料。',
'参考目录中MTP、GQA、speculative、WebExplorer、CVE-Factory等作为后续来源入口；阅读这些条目不等于打开被引论文。',
'参考目录含Role-Play链接、GDPval、M1/Text01和aux-loss-free；单独登记采用概念，未跟随读取全部引用。',
'参考目录末尾HELMET/RULER/多语软件工程，评测来源可后续固定；条目仅索引阅读。',
'贡献者附录已读；v1/v2的71行文本diff只涉及首行版本日期与此附录姓名，技术正文提取文本一致，不宣称两PDF像素相同。'
]
assert len(notes)==35
viewed=[1,4,5,6,7,8,17,18,19,20,22,23,24,25,26,28,29,30]
rows=[]
for i,note in enumerate(notes,1):
 p=C/'series-v2'/f'page-{i:02d}.txt';rows.append({'page':i,'text_path':p.relative_to(R).as_posix(),'text_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'text_read':True,'PNG_viewed':i in viewed,'observation':note})
report={'paper':'2605.26494v2','paper_sha256':hashlib.sha256((C/'series-v2.pdf').read_bytes()).hexdigest(),'text_pages_read':35,'visual_pages_viewed':viewed,'figures_viewed':list(range(1,11)),'tables_viewed':[1,2,3,4],'equations_visually_checked':list(range(1,11)),'extraction_unmapped_pages':[17,18],'scope':'v2 complete35text pages including bibliography/contributors;18selected PNG pages, all10figures/4tables/10numbered equations. v1 only exact text diff, no separate full-read credit.','rows':rows}
(D/'paper-reading.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k!='rows'}))
