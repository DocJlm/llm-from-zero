"""Record actually completed page reading. Does not infer reading from acquisition."""
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PAPER=ROOT/'.references/gae-primary/paper'
READING=ROOT/'research/reading'
PAGES=[
    (1,'摘要、§1开头','长延迟奖励的归因和高方差是动机；论文把GAE方差控制与策略/价值信赖域更新联合用于控制任务，不能将机器人表现单独归因于λ。'),
    (2,'§1续、§2、公式1–3','明确无折扣、吸收终止且总回报有限；V/Q/A的条件期望变量不同。六种score乘子中baseline仅能使用当前动作前信息。视频地址是唯一补充入口。'),
    (3,'§2续、公式4–8、Definition 1、Proposition 1、脚注1','γ改变估计目标；γ-just定义是与score相乘后的期望，不等于优势逐点无偏。Q条件无偏与动作前baseline给充分条件，脚注明确g^γ相对无折扣问题有偏。'),
    (4,'§3、公式9–15','逐项读TD残差和k步望远镜求和；尾项γ^k V(s_{t+k})不能在有限片段忽略。原文把exact V写成only条件，教学应写一般充分保证并保留正交误差例外。'),
    (5,'§3续、§4开头、公式16–20','几何混合推到(γλ)^l残差和；λ=1需由残差和/极限理解，不是把0乘发散级数。γ决定V^πγ的定义，λ调当前估计如何使用critic，奖励塑形开始。'),
    (6,'§4续、公式21–27','塑形望远镜有边界前提；V/Q同减势函数而A不变。response function按滞后奖励差分解优势。原文式21动作下标和式23 state-value参数有符号简写疑点，采用展开定义说明。'),
    (7,'§5、§6开头、公式28–30、脚注2','主critic拟合MC/TD1折扣回报并限制相对旧V更新；脚注另讨论V_old+GAE的λ目标且报告未见表现差异。不能把GAE与value target视为同一个数组。'),
    (8,'§6.1算法框、公式31、§6.2.1','先用旧V算优势，再更新policy/V；过拟合本批再重算优势可能使信号消失。机器人网络100/50/25 tanh，cart-pole线性policy及20单元V。式31min正优势与前面reward最大化需区分cost约定。'),
    (9,'Figure1、§6.2.2奖励表、§6.3/6.3.1','亲看机器人与步态帧、完整奖励表。33/10与29/8维、50K/200K批步数、2000步上限、0.01秒；No VF仍用时间baseline。Cart-pole21种子。'),
    (10,'Figure2全部子图、Figure3全部子图、§6.3.2/6.3.3','再用170dpi核完整图例；cost越低越好、热图白色奖励更高。biped9试验、quadruped5试验。正文λ集合{0,.96}与图λ=1不一致；standing的gamma另见p11。不把图误差棒称未定义的CI。'),
    (11,'Figure4、§7、致谢开头','完整看standing曲线与6帧；图例γ=.99对照正文§6.3.3的.995，图注还描述一个未在本页出现的quadruped panel。讨论主张中等λ在这些仿真任务有效，不是所有RLHF默认值保证。'),
    (12,'致谢续、Appendix A.1/A.2、Appendix B开头、公式32–33','兼容特征只关心优势在score子空间的投影；拟合Q输入维度/偏差取舍是本文讨论而非Q方法不可能无偏的普遍定理。证明先拆Q项和baseline项。'),
    (13,'Appendix B证明结束、参考文献前半','逐行看期望拆解与baseline零项；排版中A缺γ和动作积分范围需按p3定义补齐，笔记给完整条件期望证明。读取参考文献条目不记其中论文全文。'),
    (14,'参考文献后半','读完TRPO、Sutton/Barto、Thomas、MuJoCo、Wawrzynski、Williams、优化教材等条目；只建立引用入口，未扩张为这些文献已读。'),
]


def identity(p):
    b=p.read_bytes();return {'path':str(p.relative_to(ROOT)).replace('\\','/'),'sha256':sha256(b).hexdigest(),'bytes':len(b)}


def main():
    dest=READING/'gae-primary-reading-ledger.json'
    assert not dest.exists()
    rows=[]
    for p,scope,obs in PAGES:
        row={'physical_page':p,'status':'full_page_text_and_visual_read','reader':'/root/olmo_lab_review/llama2_appendix','scope':scope,'observation':obs,'artifacts':[identity(PAPER/f'page-{p:03}.{ext}') for ext in ('txt','png')]}
        if p in (10,11):row['additional_visual']=identity(PAPER/f'detail-{p}.png')
        rows.append(row)
    doc={'paper':'High-Dimensional Continuous Control Using Generalized Advantage Estimation','version':'arXiv:1506.02438v6','version_date':'2018-10-20','reading_date':'2026-09-20','pdf':identity(PAPER/'source.pdf'),'pages':rows,'counts':{'physical_pages_fully_read':14,'text_pages':14,'visual_pages':14,'additional_170dpi_pages':2},'personal_code_followup':{'author_gist':'full_text_read','core.py':['49–148','393–440'],'agentzoo.py':['33–50'],'collaborating_code_reader':'/root/olmo_lab_review/llama2_appendix/retention_math','separate_scope_record':'research/reading/gae-primary-code-modular-rl-2016.md'},'limits':['No references-cited papers counted as read.','Supplementary video page could not be accessed; no video viewing claim.','Code collaborator full/range reads remain attributed to collaborator; primary reader only the additional listed ranges.','Download/rendering record remains acquired_not_yet_read; this separate later record states actual completed reading.']}
    with dest.open('x',encoding='utf-8',newline='\n') as f:json.dump(doc,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'pages':len(rows),'sha256':sha256(dest.read_bytes()).hexdigest()}))


if __name__=='__main__':main()
