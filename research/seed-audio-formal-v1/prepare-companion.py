from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
L=R/'labs/106-speech-generation/seed-audio-v1';L.mkdir(exist_ok=False)
P=R/'research/seed-audio-primary-v1';old=R/'labs/152-turning-boat/seed-video-v1'
(L/'numeric-anchors.json').write_bytes((P/'numeric-anchors.json').read_bytes())
text=(P/'check-evidence.py').read_text('utf8').replace('import hashlib,itertools,json,math,re','import hashlib,itertools,json,math,re,sys')
text=text.replace("R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent","D=Path(__file__).resolve().parent")
start=text.index('# Text confirms');end=text.index("en,zh=",start)
replacement='''# The upstream snapshots were checked in the research checkpoint, not bundled here.
anchors=sum(len(v) for g in a['pdf_groups'].values() for v in g['rows'].values())
chart_count=sum(len(v) for g in a['chart_groups'].values() for v in g['rows'].values())
for g in list(a['pdf_groups'].values())+list(a['chart_groups'].values()):
    assert all(len(v)==len(g['columns']) for v in g['rows'].values())
add('selected_source_cells',{'pdf_numeric_cells':anchors,'chart_numeric_cells':chart_count,
    'pdf_numeric_occurrence_checked_in_this_run':False,'original_page_and_chart_identity_checked_in_research':True,
    'source_snapshot_scope':'research/seed-audio-primary-v1 only; package uses frozen manually entered cells',
    'chart_values_manual_no_OCR':True,'all_tables_transcribed':False})

'''
text=text[:start]+replacement+text[end:]
text=text.replace("(D/'finite-checks-v4.json').open","Path(sys.argv[1]).open")
(L/'checks_mechanisms.py').write_text(text,encoding='utf8',newline='\n')
expected=json.loads((P/'finite-checks-v4.json').read_bytes())
expected['results']['selected_source_cells']={'pdf_numeric_cells':171,'chart_numeric_cells':71,'pdf_numeric_occurrence_checked_in_this_run':False,'original_page_and_chart_identity_checked_in_research':True,'source_snapshot_scope':'research/seed-audio-primary-v1 only; package uses frozen manually entered cells','chart_values_manual_no_OCR':True,'all_tables_transcribed':False}
(L/'expected-mechanisms.json').write_text(json.dumps(expected,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
m=json.loads((R/'research/manifests/seed-audio-primary-v1.json').read_bytes())
sources=[x for x in m['primary_sources'] if x.get('kind') in ['PDF','original_static_chart'] or (x.get('kind')=='HTML' and '-blog.html' in x['path'])]
assert len(sources)==16
(L/'source-identities.json').write_text(json.dumps({'origin_checkpoint':'29df40cd8b5b181d0f8c4af1fa11be646bac8813','sources':sources,'source_bytes_bundled':False,'new_full_reading_credit':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
for name in ['common.py','run.py','verify_saved.py']:
    text=(old/name).read_text('utf8').replace('seed-video','seed-audio')
    text=text.replace("['mechanisms','disclosures']","['mechanisms']")
    text=text.replace("first=load(out/'mechanisms.json');second=load(out/'disclosures.json')","first=load(out/'mechanisms.json')")
    text=text.replace("first['groups']+second['groups']","first['groups']")
    text=text.replace("first['tables_numeric_cells_checked']","first['pdf_selected_numeric_cells']+first['chart_selected_numeric_cells']")
    text=text.replace("'published_numeric_cells':2008","'published_numeric_cells':242").replace("'groups':11","'groups':14").replace('Saved 11 finite groups.','Saved 14 finite groups.').replace("'output_files':6","'output_files':4")
    if name=='common.py':
        start=text.index('SOURCE_FILES=');end=text.index('\ndef identity',start)
        text=text[:start]+'''SOURCE_FILES=['common.py','run.py','verify_saved.py','checks_mechanisms.py',
              'numeric-anchors.json','expected-mechanisms.json','source-identities.json',
              'README.md','DESIGN.md','SOURCES.md','LICENSE.md']
OUTPUT_FILES=['mechanisms.json','mechanisms.log','summary.json']
'''+text[end:]
    (L/name).write_text(text,encoding='utf8',newline='\n')
(L/'LICENSE.md').write_bytes((old/'LICENSE.md').read_bytes())
(L/'README.md').write_text('''# Seed声音原创伴随包

用Python 3.10+标准库复算14组固定问题；没有模型、训练、音视频生成或GPU。实际检查环境另保存在运行manifest。解压进入本目录：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
python -B verify_saved.py reference-run
```

输出目录必须不存在；禁止-O关闭断言。每次保存mechanisms.json、mechanisms.log、summary.json和manifest.json四文件。失败保留原目录，修复后换新目录。不联网、不安装依赖、不依赖.references。

14组包含171个论文所选数值、71个图表数值的冻结夹具，另核CLASI全部20条时长及片段合计；检查TTS取舍、四帧拼接、上下文概率混合与声学筛选、MWER有限差分、领域/片段分母、严格语义提交、1250种离散SVIP判断、时长/等待平顶、KL乘数、RL消融与图表量表。它们不是模型质量、真实延迟或听评。

原PDF选定数字的出现位置、行列和原图在research/seed-audio-primary-v1已核；本包只用带出处的冻结数值，不重复声称查看了未随包分发的上游快照。来源身份见source-identities.json；它记录来源摘要，不包含来源原字节。

verify_saved.py不执行计算模块，按固定答案逐字段核结果、来源文件和输出SHA；拒绝多余/缺失字段、重复JSON键、NaN/Infinity及溢出为非有限数、错误类型和改写数据。浮点比较容差abs1e-8/rel1e-9，其他值精确。固定答案不能防止攻击者同时替换代码、答案和所有清单，需要可信仓库或包摘要作为根。

DESIGN.md给出CPU至多GPU完整增量实验：可运行A层与尚未实现/执行的B/C/D入口分开；闭源Seed内部训练细节保留未知。既有Lab105/106/143/153原件不因这个包而变成新的模型结果。
''',encoding='utf8',newline='\n')
(L/'SOURCES.md').write_text('''# 来源与修改

2026-10-27，整理自research/seed-audio-primary-v1。计算程序、向量/事件/奖励反例、设计及记录复核为本项目原创。没有复制上游模型源码或打包论文、网页、图像、声音和权重；报告数值用于注明来源的技术分析，不改变原资产许可，也不暗示原团队背书。

|来源|固定版本|本包采用范围|
|---|---|---|
|[Seed-TTS](https://arxiv.org/abs/2406.02430v1)|2024-06-04 v1|所选WER/SIM/SER、相对延迟和方法边界|
|[Seed-ASR](https://arxiv.org/abs/2407.04675v2)|2024-07-10 v2|帧拼接、概率混合/MWER和所选评价数值|
|[CLASI](https://arxiv.org/abs/2407.21646v2)|2024-08-30 v2|语义提交、RealSI范围、VIP指南和检索ICL指标|
|[LiveInterpret2](https://arxiv.org/abs/2507.17527v3)|2025-07-27 v3|单轮/多轮奖励、KL乘法、消融、VIP/SVIP|
|[官方声音索引](https://seed.bytedance.com/en/blog_list/audio)|2025/2026博客，逐篇URL/SHA在source-identities.json|同传、Seeduplex、Seed Audio、SeedRealtime的文字披露与静态图；不含动态媒体评价|

numeric-anchors.json逐字节保留已修正页码的研究夹具。checks_mechanisms.py沿用14组计算，只把原上游快照定位检查改成明确的研究出处说明、设置独立输出路径；未把未分发资料假装成包内已核。expected-mechanisms.json相应只调整这一证据范围字段，其他已运行结果保留。

研究记录曾修正7处页码、方言基线名、Android/iOS列名及一个半分舍入检查；原始失败都保留在研究目录。来源自身的TTS情绪标签/合成WER方向、ASR方言文本、同传图表顺序、SVIP延迟边界和全双工百分比尺度疑点继续保留，没有修补成理想答案。

原创α、声学阈值、帧向量、固定候选、严格端点例、c/l/KL控制增益和质量分不是官方模型参数。无模型调用、训练、GPU、音频试听或视频观看；算术与语义回放不计声学质量。
''',encoding='utf8',newline='\n')
print('Prepared eleven source files after DESIGN.md is added; one mechanism checker, no upstream snapshots.')
