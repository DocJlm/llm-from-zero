from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;OLD=R/'research/hunyuan-audio-primary-v1/candidates';OUT=D/'candidates';OUT.mkdir(exist_ok=False)
mapping=[]
def replace(s,a,b):
 assert s.count(a)==1,a[:60]
 return s.replace(a,b)
def section(s,start,end,body):
 a=s.index(start);b=s.index(end,a);return s[:a]+body+'\n\n'+s[b:]
for name in ['hunyuan-audio.md','hunyuan-foley.md','hunyuan-auk.md']:
 p=OLD/name;s=p.read_text(encoding='utf8')
 if name=='hunyuan-audio.md':
  s=replace(s,'制作状态：原文研究后的候选稿，尚未接入正式站点。原始来源与待核实现见本批台账；本文的算例是教学计算，表格成绩属于原作者。','制作状态：采用源码后的v2候选稿，尚未接入正式站点。已区分原文、公开实现与有限CPU检查；本文算例是教学计算，表格成绩属于原作者。')
  s=replace(s,'名称相近不表示权重可以混用。Foley的Hugging Face XXL配置比固定GitHub配置多了一个`use_mmaudio_singleblock`字段；AuK的Base与Flash配置虽然形状相同，加载的检查点和采样方式仍不同。源码采用时要把“模型卡版本、配置、检查点、入口参数”一起固定。','名称相近不表示权重可以混用。Foley的Hugging Face XXL配置多了`use_mmaudio_singleblock`字段，但固定推理类没有读取它；字段出现不能证明结构实际改变。AuK的Base与Flash结构相同，推理器却按配置名称识别Flash并固定四步网格、关闭CFG。应把模型卡版本、配置、检查点和实际生效入口一起固定，不能只看文件名。')
  s=replace(s,'音画的时间长度可能不同。报告提出交错位置编码，使相邻时间的音频和视觉位置在位置表示上相邻；其描述包含最近邻对齐、交错、再拆分。真正采用时还需查清：插值的是特征还是位置、输出怎样回到原长度、首末位置怎样处理。图中箭头不能回答这些细节。','音画的时间长度可能不同。公开代码先把视觉Q/K按nearest-exact插值到音频长度，将两路Q/K交错后施加RoPE，再恢复视觉Q/K的原长度；V保持原长度，之后才拼起来做注意力。这是具体的张量处理，不是直接把物理秒时间戳交给RoPE。恢复形状也不保证下采样丢掉的信息恢复。')
  s=replace(s,'语义编码器的多个层并非简单只取最后一层。报告使用逐层归一化、可学习加权融合；这些权重不能未经说明就画成总和为1的概率。生成器逐步把噪声推向目标音频潜在表示，最后由VAE解码成波形。','语义编码器的多个层并非只取最后一层。报告写逐层归一化后用无约束标量融合；固定公开代码则排除embedding层，对层权重做softmax，再乘一个可学习scale。讲解应把两者分开：实际层数来自编码器配置，不能固定照抄图里的32。生成器逐步把噪声推向目标音频表示，最后由VAE解码成波形。')
  s=replace(s,'任务也决定哪些条件合法。','公开代码的“撤声学”分支只清零VAE参考，已编码的音频语义仍在；它不等同于没有输入音频的纯文字任务。\n\n任务也决定哪些条件合法。')
  s=replace(s,'完整实验还需明确数据划分、网络、训练预算、恢复状态和真实媒体检查范围。','完整设计已经规定数据划分、小模型、训练预算、恢复状态与文件评分，实施和媒体检查随后进行。程序规则的正确输出也须与神经生成结果分开记账。')
 elif name=='hunyuan-foley.md':
  s=replace(s,'制作状态：候选带读；','制作状态：采用源码后的v2候选带读；')
  s=replace(s,'代码采用问题保留在第7节。','公开实现的采用结论与边界见第7节。')
  s=section(s,'## 3.','## 4.','''## 3. 交错RoPE具体改变哪些张量

公开`interleave_two_sequences`以音频长度N1为准：当视觉长度N2不同，先对视觉Q/K做nearest-exact插值到N1，再交错成2N1个位置。RoPE作用后，`decouple_interleaved_two_sequences`拆成两路，并把视觉Q/K插值回N2。V不走这条插值—旋转路径；注意力时仍用原长度的视觉V与音频V。

这比“统一到较长长度”更具体，二者在视觉较长时并不等价。先不加旋转，只检查重采样：音频2位置、视觉5位置，视觉值为100、101、102、103、104。先变2位置会选101、103，再变回5位置得到101、101、103、103、103。恢复了形状，却没有恢复所有原值。实际正常输入通常音频位置更多，但实现的定义仍应如实写。

位置编号也不是物理时间。声音50Hz、视觉8fps、同步视频25fps分别来自不同阶段。公开特征提取按16帧窗口、8帧步长处理同步画面，每窗口给8个特征；8秒200帧得到24个窗口、192个同步特征，不能直接把192当192个原视频帧。[固定位置/特征实现](https://github.com/Tencent-Hunyuan/HunyuanVideo-Foley/tree/df7b005b5023df2a9b73e1d66dd51d452799884e/hunyuanvideo_foley)''')
  s=section(s,'## 7.','## 8.','''## 7. 图中的路径与公开运行路径分别核

默认配置关闭`sync_modulation`、开启`add_sync_feat_to_audio`。源码先把同步特征投影并插值到音频长度，在首个双流块之前加到音频表示；单流块使用同步特征加时间表示作为调制条件。不能把图中另一条同步调制分支也说成同时启用。

还要留意普通helper：`modulate`对三维输入只保留二维shift/scale并扩维，传入已有三维的shift/scale时会将其设成None。有限张量反例已重现这种行为；单流块自己的显式广播路径不同。开关组合和helper的限制需要保留，不能静默修源码再称原版验证通过。

默认Euler的sigma从1降到0，模型读1000倍的sigma，更新直接是x加v乘负的步长。调度器不会自动替模型输出再变号。CFG使用u+s(c−u)，把两组条件拼成双倍batch，一次入口完成预测。标识`AUDIO_FRAME_RATE=75`的常量没有控制这个入口，生成长度实际读取YAML的50Hz。

HF额外字段和REPA层配置未被当前推理类读取，不能据此称推理计算了REPA损失。解码按B×1×T返回，而外层的`audio[:, :N]`切到声道轴；实际使用时须另核末轴样本数与容器时长。源码中的CPU选项也不消除同步编码的CUDA调用。[固定推理实现](https://github.com/Tencent-Hunyuan/HunyuanVideo-Foley/blob/df7b005b5023df2a9b73e1d66dd51d452799884e/hunyuanvideo_foley/utils/model_utils.py)

第12页静态画面和频谱不等于实际听音。原创练习将三次图形接触与程序短音对应，再要求只改一个事件、保留背景；完整设计已明确输入视图、训练、恢复与独立文件评分，实际模型和声音质量仍按实施证据记录。''')
 else:
  s=replace(s,'制作状态：候选带读；','制作状态：采用源码后的v2候选带读；')
  s=replace(s,'公开源码实现采用尚待下一批。','下文同时区分报告与固定公开实现；没有使用预训练权重或跑完整模型。')
  s=replace(s,'这里的可逆密度变换，与后面生成噪声到音频的Flow Matching不是一个模块。','这里的可逆密度变换，与后面生成噪声到音频的Flow Matching不是一个模块。公开VAE的标准化实际除以`sqrt(global_log_std)`，不能按变量名就改写成指数；其forward的KL写法也与报告密度差形式不同，不能把这份推理发布代码称为完整VAE训练复现。')
  s=replace(s,'正文实际采用logit-normal时间采样，不是架构示意图上写的均匀分布。报告的损失按有效帧掩码归一化，特征维平均怎样落到代码仍要核。','正文实际采用logit-normal时间采样，不是架构示意图上写的均匀分布。公开代码先取有效帧，再对全部特征标量求mean；因此不同长样本按有效帧数贡献权重，不能称为逐句等权平均。')
  s=replace(s,'不能把0.3和0.2当作互斥组直接相加。还要注意语义编码器本来可能读到输入音频：仅撤掉VAE声学参考，是否也撤掉语义编码中的音频信息，必须追公开实现。论文用“text-only”称某分支，并不足以替代这个检查。','不能把0.3和0.2当作互斥组直接相加。公开代码先编码完整语义输入，再抽取Python random的两个标量开关，整个batch共享分支；只撤声学时，语义表示保持不变，仍可含输入音频。它与不提供任何参考音频的纯文字任务不同。\n\n报告说层融合权重无约束，公开`encode_text`实际对权重做softmax、乘可学习scale，并排除embedding层。初始logit全零给各Transformer层均匀权重；给所有logit同时加同一个数不改变融合结果。本文保留论文与实现的区别。[固定CFM实现](https://github.com/Tencent-Hunyuan/AuK/blob/370b4d922157289d33ca19dbd566c741e67146c0/src/auk/model/cfm_edit.py)')
  s=replace(s,'报告采用500次初始化更新、2500次学生更新，每次学生更新对应5次fake-score更新，即后者12500次。公开DISTILL指南的初始化CFG默认3.0、任务分流默认false，与报告2.0及采用分流的配方不同；还需查启动脚本和参数覆盖，不能把默认命令叫作报告复现。','报告采用500次初始化更新、2500次学生更新，每次学生更新对应5次fake-score更新，即后者12500次。公开启动脚本没有开启task_routing，学生初始化路径也为空；按默认执行会从teacher开始，而不是自动接上阶段一。编号快照仅含部署所需的EMA等字段，完整恢复状态另存model_last；其随机状态与批内位置仍不完整。\n\nCFG数字还需先统一定义。推理写c+s(c−u)，初始化写u+g(c−u)，所以s=2与g=3在同一c/u上等价。不能只看到2和3不同就说引导强度改变。任务路由开启后，分离样本在DMD与fake损失中权重为0；实现仍计算相关前向，不能把“无损失贡献”说成“省掉所有计算”。[固定蒸馏实现](https://github.com/Tencent-Hunyuan/AuK/tree/370b4d922157289d33ca19dbd566c741e67146c0/src/auk/train/distill)')
  s=replace(s,'报告用UTF-8字节数比例帮助估算部分任务时长。“船停了”为9字节，“船又停了”为12字节，比为4/3；这不是可靠的精确发音时长，更不能随意换成字符数或token数。速度修改则用输入时长除速度倍数，例如6秒调到1.5倍为4秒。','报告用UTF-8字节数比例估算部分任务时长。“船停了”为9字节，“船又停了”为12字节，比为4/3；这只是报告公式的算例。公开PE进一步采用中英文不同字节权重、短文本修正和F5帧量化，内容编辑则按中文字符与英文词估计，不能把4/3当全部实现的实际结果。速度修改仍用输入时长除速度倍数，例如6秒调到1.5倍为4秒。\n\nPE先round到50Hz，必要时用nextafter避免上层ceil多出一个位置；直接推理器则使用ceil。Flash还会覆盖传入的时间网格。采样seed在参考VAE随机采样之后才生效，因此一个同名seed也不能保证整条流程的参考潜在表示相同。')
 out=OUT/name;out.write_text(s,encoding='utf8',newline='\n');mapping.append({'source':p.relative_to(R).as_posix(),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'candidate':out.relative_to(R).as_posix(),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'status':'code-revised candidate, not formal page'})
(D/'candidate-revision.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(D/'check-candidates.cjs').write_bytes((R/'research/hunyuan-audio-primary-v1/check-candidates.cjs').read_bytes())
print({'candidates':3,'old_primary_candidates_unchanged':True})
