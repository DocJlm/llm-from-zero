"""New candidate revision; preserve previous batch artifacts verbatim."""
from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;old=R/'research/minimax-m2-primary-v1'
def rep(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b,1)
def write(name,s):
 p=D/name;assert not p.exists();p.write_text(s,encoding='utf8',newline='\n')
m=(old/'model-candidate.md').read_text(encoding='utf8')
m=m.replace('(arithmetic-v1/results.json)','(../minimax-m2-primary-v1/arithmetic-v1/results.json)')
m=rep(m,'配置另列FP8分块与部分模块例外。',
'路由还分“选谁”和“给谁多大权重”。[固定源码](https://huggingface.co/MiniMaxAI/MiniMax-M2/blob/757303d492a50514c312788b5247a4f696a4c6a3/modeling_minimax_m2.py)先对各专家分数做sigmoid，加校正偏置后选8个；实际混合权重却取入选专家未加偏置的sigmoid值，再归一化。偏置能让一个原本落选的专家入选，却不直接增加它在混合中的权重。公开文件把偏置保存为buffer，训练中如何更新需另找实现。\n\nQ与K的归一化也发生在拆分注意力头之前：分别归一化6144维与1024维投影。64维旋转位置编码只覆盖每头128维的一半。画结构图时，这些差别不能用“都有RMSNorm与RoPE”一笔带过。\n\n配置另列FP8分块与部分模块例外。')
m=rep(m,'一份配置不足以证明某台设备能跑完整模型。',
'一份配置不足以证明某台设备能跑完整模型。按这份远程文件实际构造的模块做整数计数得到228,689,748,992个参数，与报告约229.9B未完全一致；它没有构造MTP，检查点口径还需核对，不能强行凑成相等。若KV用两字节、保留全部62层和8个KV头，单序列196608位置的K与V数值载荷为49,928,994,816字节，即46.5GiB；这还不包括权重、工作区、批处理与分配器，也不是实测内存。')
m=rep(m,'这段描述与“某个公开后端已走通MTP”是两回事。当前固定远程模型文件的索引尚未发现MTP标识，配置却启用三个模块；需要逐条核源码和后端，不能仅凭配置宣称完成复现。表1的MTP消融也有小幅下降项，并非每项都提高。',
'这段描述与“某个公开后端已走通MTP”是两回事。逐段检查固定HF远程代码后，模型构造与前向都没有MTP模块；缩小配置中切换MTP字段也不改变参数结构。这个结论只适用于这一份入口，其他服务后端仍要分别审阅。表1的MTP消融也有小幅下降项，并非每项都提高。\n\n入口版本同样重要：原文件的装饰器写法对应指南指定的Transformers 4.57.1接口，4.57.3已改为装饰器工厂。在4.57.3原样前向会失败；只补这一对括号后，随机小配置通过了因果、KV缓存、两种attention实现和一次反向检查。它说明这一小路径的行为，完整权重、FP8和MTP部署仍是另一项验证。')
m=rep(m,'训练数据应记录真实请求，不能事后凭最后一份长文本猜测每一步看到了什么。',
'训练数据应记录真实请求，不能事后凭最后一份长文本猜测每一步看到了什么。固定聊天模板就是一个具体例子：最新用户提问之后的助手思考可以留在同一工具循环中；下一轮用户到来后，更早助手的思考会被移除。原始消息列表与最终送入模型的文本因此不是同一份记录。\n\n工具调用还要经过数据校验。模板要求包装后的函数定义和字典形式参数，却不检查工具结果ID是否对应正确调用；指南中的手动解析器也会接受缺失必需项或未知参数。正确流程应先校验函数名、字段类型、必需项与调用关联，再渲染或执行，不能以“能解析出一个字典”代替这些检查。')
m=rep(m,'首发网页top-k写20，后来固定仓库和生成配置写40。',
'M2.1博客还展示了同一模型配不同代码代理流程的SWE分数74.0、71.3和67.0。OctoBench逐检查项的CSR为83.9，整条指令全部满足的ISR却是18.2；这两个分母回答不同问题。某项检查经常通过，不代表完整请求经常成功。博客关于数据规模的图与文字又分别使用仓库、PR和变体任务单位，未经消歧不能合成一个数据量。\n\n首发网页top-k写20，后来固定仓库和生成配置写40。')
write('model-candidate.md',m)
p=(old/'paper-candidate.md').read_text(encoding='utf8').replace('(check-forge.py)','(../minimax-m2-primary-v1/check-forge.py)')
p=rep(p,'“黑盒代理”表示训练框架看不到代理内部流程，但仍可记录它向受训模型发出的请求。',
'固定M2模板会按最后一条用户消息的位置决定哪些思考片段留下；工具参数还有字典与JSON字符串两种接口表示。只存一份“对话正文”可能丢掉这些处理差异。应保留每次实际请求的词元、位置、生成掩码、模型与模板版本，并单独保存工具调用ID与结果的关联。这样才能核对旧log概率的条件是否与训练输入一致。\n\n“黑盒代理”表示训练框架看不到代理内部流程，但仍可记录它向受训模型发出的请求。')
p=rep(p,'我们的算例只证明选定数学合同，不借用40倍充当自己的成绩。',
'我们的算例只证明选定数学合同，不借用40倍充当自己的成绩。另一次随机小模型的源码核查验证了路由、缓存和有限梯度；那条检查既未合并前缀，也没有加载M2权重，不能拿来替代这里设计的三路径数值与性能实验。\n\nM2.1博客中的一张稳定性曲线改编自Meta的《The Art of Scaling Reinforcement Learning Compute for LLMs》，图上的CISPO/GSPO/DAPO与GPU小时不是MiniMax的新实验或本书运行结果。读图时连同图注保留来源，引用某幅图也不等于读完了被引论文。')
write('paper-candidate.md',p)
e=(old/'experiment-design.md').read_text(encoding='utf8').replace('(check-forge.py)','(../minimax-m2-primary-v1/check-forge.py)')
e=rep(e,'原始文本、工具观察和prompt仅作为上下文；',
'同时记录template_sha256、tokenizer_revision、原始消息到实际词元的转换版本、工具调用ID和对应结果ID；缺失/重复/未知结果ID、未知函数或参数、错误字段类型与非有限数值必须在进入训练数据前拒绝。被渲染器接受不等于合同有效。\n\n原始文本、工具观察和prompt仅作为上下文；')
e=rep(e,'M2的MoE、FP8、MTP和192K部署不在此小模型性能外推范围。',
'M2的MoE、FP8、MTP和192K部署不在此小模型性能外推范围。本批另有14640参数的固定M2源码检查，使用一处明确的4.57.3兼容适配；它与这里398976参数的前缀实验不同，不能复用其8次前向/1次反向作为本实验完成证明。')
e=rep(e,'本批只有标准库算例已经完成。',
'开始模型实验前记录实际版本、源码SHA与入口签名；先运行最小前向确认入口可用，原样失败和适配结果分别保存，不因依赖版本问题悄悄改上游文件。\n\n本设计中的已完成部分仍只有前批标准库算例。')
write('experiment-design.md',e)
print('wrote2 revised8-section candidates and8-section experiment design;original artifacts preserved')
