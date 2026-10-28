from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
notes={
1:'摘要与引言：3/8/14B各base/instruct/reasoning，来自24B Small3.1；1至3T是子模型叙述，不能省略父模型预训练成本。引言明确reasoning为128k，与后文笼统256k分开。',
2:'图1确认14B短上下文检查点再剪8B，8B短上下文再剪3B，长上下文final各自分叉；教师虚线均来自Small3.1。表1为40/34/26层、5120/4096/3072残差宽、32Q/8KV、16384/14336/9216FFN，3B共享embedding，词表131K；head_dim未给，不可直接用残差宽除头数替代。',
3:'410M ViT从Small3.1复制且冻结，每个子模型新训投影。算法1的model与final_model分开，对应短上下文到下一剪枝；train返回/原地语义未给实现。图2标注Illustration/CE Loss(EMA)，不作为可下载训练日志。',
4:'层重要性伪码用mean(output_norm/input_norm)，正文措辞方向相反；算法2的n_dims未定义。列向量W2(SiLU(W1x)*W3x)写法下，正文W1/W3列及W2行的剪枝描述与维度惯例相反。采用伪码中间激活绝对均值，教学需自行声明矩阵约定。forward KL优于混合NTP是文内实验结论，不补齐未披露参数。',
5:'短上下文16384到长262144，YaRN加位置温度。Instruct SFT描述Medium3教师/FP8/frozen vision，ODPO每prompt在T0.7采两候选，以概率加权双侧DPO并校准PWRM温度、beta重缩放；公式细节未完整公开。reasoning从long-context base起而非Instruct成品。',
6:'3B reasoning SFT的重复问题采用Magistral Small1.2蒸馏；GRPO先STEM再通用rubrics，最大生成32K升80K，不能当平均输出或GPU成本。ODPO评分前剥离thinking。p6声称14B对Gemma12B所有benchmark更强，表2有TriviaQA反例。',
7:'表2同一内部harness：14B相对Qwen14B只2/5高，8B相对Qwen8B3/5高；14B/8B对Gemma12B均4/5高，TriviaQA较低。表3学生可在部分指标超过父模型，GPQA14B/8B相等；学生保留能力不等于逐项无损。',
8:'表4中Qwen14B是Non-Thinking而8/4B是VL，N/A不能计零。表5明确标pass@16，LCB为pass@5，未给harness细节，不能当单采样准确率。图3展示14B预训练中Small3.1教师比Medium3更好，实验非FLOP匹配，不能泛化强教师必然更差。',
9:'后训练教师在p5写Medium3，此页写Medium3.1且脚注链接3.1，版本差异保留。图4图例MS3.1 Instruct2506、正文更宽泛，不能静默改称另一版本。图5图注提instruction/reasoning，但可见点标注均Instruct系列；输出token数还受tokenizer影响，不直接等于延迟。',
10:'长CoT混入SFT既提升STEM也引入冗长行为，例题独立算得base21/49之和70。图6为GRPO后ODPO的聊天评测改善，14/8B提升明显，3B公共评测改善不显著但内部人评更好；不把内部未公开人评分数补出来。',
11:'结论笼统称全部256K，与引言reasoning128K不同；保留更具体的变体限制并待固定配置核对。贡献者列表完整读，不给予引用论文额外阅读信用。',
12:'参考文献第一页包含Pixtral、GQA、Distillation Scaling Laws、Distilled Pretraining及online alignment；仅登记机制线索，不把引用列表当这些论文通读。',
13:'参考文献第二页定位Minitron前身、Scalable-Softmax、YaRN和Magistral；后续仅按本书采用的长上下文/剪枝/GRPO机制核必要原文。',
14:'参考文献末页含Minitron、Wanda、RoFormer、SwiGLU、RMSNorm等。报告至此结束，无额外附录；14页文字范围完整，图表与算法原页另有实际查看记录。'}
viewed={2,3,4,7,8,9,10};rows=[]
for p,note in notes.items():
 text=S/f'ministral3-v1/p{p:02d}.txt';b=text.read_bytes()
 row={'source':'https://arxiv.org/abs/2601.08584v1','page':p,'state':'full_page_text_read','path':text.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'observation':note,'original_page_viewed':p in viewed}
 if p in viewed:
  img=S/f'ministral3-original-pages/p{p:02d}.png';bb=img.read_bytes();row['image']={'path':img.relative_to(R).as_posix(),'bytes':len(bb),'sha256':hashlib.sha256(bb).hexdigest()}
 rows.append(row)
with (D/'report-reading.jsonl').open('x',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
print(json.dumps({'pages_text_read':14,'original_pages_viewed':7,'figures':6,'tables':5,'algorithms':2,'references_not_read_by_citation':True}))
