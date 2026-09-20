"""Serialize manually authored reading observations after direct reading."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/ties-primary'
COMMIT = '44e7891fc84f3de7e4caa52664cd864ca3715e91'
FORMAL = 'https://proceedings.neurips.cc/paper_files/paper/2023/file/1644c9af28ab7916874f6fd6228a9bcf-Paper-Conference.pdf'
FIGPAGES = {2,4,6,7,8,9,10,17,18,19,20,21,22,23}

OBS = {
1: ('摘要与引言：同底座微调后权重合并、两类干扰。', '不把多权重推理集成等同一套合并参数。'),
2: ('Fig1三步流程、Fig2冗余稀释与异号抵消；图已看。', '箭头是增量；漫画不能证明通用准确率改善。'),
3: ('相关工作与多设置贡献，模型共同初始化的背景。', '被引工作仅入口；不新增被引论文全文完成记录。'),
4: ('Fig3 top20%观察、Fig4冲突、Algorithm1逐坐标合并；原图已看。', 'k为保留比例；sign0和分母需要实现补充。'),
5: ('tau、方向/幅度、trim/elect/disjoint、lambda与基线。', '方向按数值总和；零不参与disjoint mean。'),
6: ('Table1两种验证条件与IA3协议；原表已看。', '默认配方先由PEFT开发；T5-base主表差值有不一致。'),
7: ('Table2、Fig5、NLP/视觉/OOD各任务设定；原图表已看。', '归一化准确率不能当原始accuracy，OOD均值非逐任务保证。'),
8: ('Tables3/4、Fig6、同任务checkpoint/再微调；原图表已看。', 'WNLI可退化；参数幅度不是任务质量。'),
9: ('Fig7翻符号、Table5 oracle sign、两类干扰分析；图表已看。', 'oracle来自多任务训练，不能算无数据免费合并。'),
10: ('消融Table6、sign实验三次运行、oracle、结论；表已看。', '消融是验证集；主表是测试集，不直接拼接。'),
11: ('致谢与引用1–14逐条读。', '引用列表不是被引论文已读。'),
12: ('引用15–31逐条读。', 'LoRA与Task Arithmetic入口不等于本轮全文。'),
13: ('引用32–48逐条读。', '数据集和merging文献身份保持分开。'),
14: ('引用49–64逐条读。', '架构/数据/融合引用只作定位。'),
15: ('引用65–80逐条读。', '没有从摘要推断其他方法完整实现。'),
16: ('引用81–91逐条读。', '同参数shape不足以保证任意checkpoint直接合并。'),
17: ('AppendixA限制、Table7估计sign、B2超参；表已看。', '32验证样本训练sign是额外训练路线；67.7差值栏可疑。'),
18: ('Figs8/9/10与B2–B4全文；三幅图已看。', '图9与文字80%不一致；k曲线并非普遍最优。'),
19: ('Figs11/12、Table8全部任务、B5；图表已看。', '误差棒是参数分布std，不是accuracy置信区间。'),
20: ('Tables9/10/11逐行读与C1算力；表已看。', 'TA无验证73.9与主表73.2不同；作者硬件时长不能当本项目实测。'),
21: ('Tables12/13、C1续、许可C2、实验C3；表已看。', '作者未找到许可不构成本项目再分发授权。'),
22: ('Table14、Fig13、k/lambda网格与任务子集；图表已看。', '配方由开发选择；TA OOD32.3/33.3存在原文差异。'),
23: ('各子集lambda、训练参数与rank classification；原页已看。', '七/八任务与列表格式差异保留；候选logprob不是开放聊天评测。'),
}
SUPP = {
1: ('印刷16/行599–611，Algorithm1、Table5与少样本方向估计。', '与正式版表号不同；不是独立新实验结果。'),
2: ('印刷17/行612–621，Figs8/9、Table6、参数幅度std。', '高std文字矛盾亦存在历史版。'),
3: ('印刷18/行622–634，Tables7–9、逐任务分解与资源段。', 'T5-base TA73.9保留，不用历史重复投票定真值。'),
4: ('印刷19/行635–657，Tables10/11、许可、配方搜索。', 'k20/lambda1来自PEFT选择，不是完全无开发。'),
5: ('印刷20/行658–677，Table12/Fig10、七任务子集与训练设置。', '本页没有正式版后来列出的逐子集lambda表。'),
6: ('印刷21/行678–679，rank classification段末。', '只有两行仍实际阅读全文和图，不虚构额外内容。'),
}
CODES = {
'README.md': ('全部1–130行；训练、验证、多模板、lambda扫描与引用。','命令是历史示范，未运行其下载/训练路径。'),
'LICENSE.txt': ('全部1–14行；BSD-3-Clause。','许可范围是仓库代码，不由此推断论文图许可。'),
'requirements.txt': ('全部1–14行；历史固定与非固定依赖。','没有安装任何列出的训练依赖。'),
'configs/ia3_base.json': ('全部1–35行；门控/批量/模板/bf16/早停。','batch8×16、eval16/patience5与论文描述不同，不能确定未公开覆盖值。'),
'configs/ia3_base_fs.json': ('全部1–33行；fewshot seed及batch16×16。','每任务样本数与batch不是同一个量。'),
'configs/t5_base.json': ('全部1–23行；batch256×4、maxlen128、lr1e-4。','length_normalization false；未读所有配置覆盖路线。'),
'configs/t5_large.json': ('全部1–23行；batch64×16与base同有效batch。','模型差异与批量实现差异分开。'),
'src/ties_merging.py': ('全部1–365行；载入、合并、lambda循环、CLI。','默认验证评估；本文件不直接执行最佳lambda选择。'),
'src/utils/merge_utils.py': ('全部1–680行；展平、门控底座、topk/sign/disjoint等。','阈值/全局tie/逐坐标分母有具体边界，已用小算例实核。'),
'src/model/merge.py': ('全部1–223行；平均/增量/正交/convex旧基线。','不是TIES三步主实现入口；未运行上游模型流程。'),
'src/ties_minimal.ipynb': ('全部16 cells源代码/Markdown及已存文本输出；没有图片。','裸HF key与带transformer.前缀remove_keys不一致；无权重执行。'),
'src/data/dataset_mixtures.py': ('全部1–187行；11任务与七任务最终定义，模板混合。','33行10项被34行7项覆盖；不能取首次赋值作有效设置。'),
}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def row(repo, commit, path, scope, know, caveat, **extra):
    return {'repository':repo, 'commit':commit, 'path':path.relative_to(ROOT).as_posix(),
            'sha256':sha(path), 'read_date':'2026-09-20', 'reader':'/root/read_foundations',
            'status':'full_text_read', 'read_scope':scope, 'knowledge_points':know,
            'writing_observations':'按具体增量算例解释，再对应论文与代码；不把参考教程选题搬入主线。',
            'technical_caveats':caveat, 'course_mapping':['1009 模型合并：任务增量、选择与退化边界'], **extra}

def main():
    records=[]
    pdf=BASE/'neurips-2023/source.pdf'
    for p,(know,caveat) in OBS.items():
        image=BASE/f'neurips-2023/page-{p:03d}.png'
        records.append(row(FORMAL,'PDF-SHA256:'+sha(pdf),BASE/f'neurips-2023/page-{p:03d}.txt',
                           f'正式版物理/印刷p{p}全文；'+('实际查看原页图。' if p in FIGPAGES else '纯文字页，未另作页面视觉声明。'),know,caveat,
                           page=p, image_viewed=p in FIGPAGES,
                           image_sha256=sha(image) if p in FIGPAGES else None))
    spdf=BASE/'supplement/source.pdf'
    for p,(know,caveat) in SUPP.items():
        records.append(row('NeurIPS2023 official Supplemental.zip ties/ties.pdf','PDF-SHA256:'+sha(spdf),
                           BASE/f'supplement/page-{p:03d}-plain.txt',f'历史补充物理p{p}全文+原页图',know,caveat,
                           page=p, image_viewed=True, image_sha256=sha(BASE/f'supplement/page-{p:03d}.png')))
    for name,(know,caveat) in CODES.items():
        records.append(row('prateeky2806/ties-merging',COMMIT,BASE/'fixed-code'/COMMIT/name,know,know,caveat))
    out=ROOT/'research/reading/ties-primary-reading.jsonl'
    with out.open('x',encoding='utf-8',newline='\n') as f:
        for r in records: f.write(json.dumps(r,ensure_ascii=False)+'\n')
    print(json.dumps({'records':len(records),'formal_pages':23,'historical_pages':6,'selected_files':12}))

if __name__=='__main__': main()
