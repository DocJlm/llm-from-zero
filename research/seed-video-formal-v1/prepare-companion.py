from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
L=R/'labs/152-turning-boat/seed-video-v1'
assert {p.name for p in L.iterdir()}=={'DESIGN.md'},'prepare only over the design-only directory'
old=R/'labs/151-preserve-edits/seed-image-v1';primary=R/'research/seed-video-primary-v1'
for name in ['tables-extracted-v3.json','numeric-anchors.json']:(L/name).write_bytes((primary/name).read_bytes())
for label,source,output in [('mechanisms','check-evidence.py','finite-checks-v1.json'),('disclosures','check-disclosures.py','disclosure-checks-v1.json')]:
    text=(primary/source).read_text('utf8').replace('from pathlib import Path','from pathlib import Path\nimport sys',1)
    text=text.replace(f"(D/'{output}').open",'Path(sys.argv[1]).open')
    (L/f'checks_{label}.py').write_text(text,encoding='utf8',newline='\n')
    (L/f'expected-{label}.json').write_bytes((primary/output).read_bytes())
for name in ['common.py','run.py','verify_saved.py']:
    text=(old/name).read_text('utf8').replace('seed-image','seed-video').replace("'primary'","'mechanisms'").replace("'support'","'disclosures'")
    for a,b in [('checks_primary.py','checks_mechanisms.py'),('checks_support.py','checks_disclosures.py'),('fixtures-primary.json','tables-extracted-v3.json'),('fixtures-support.json','numeric-anchors.json'),('expected-primary.json','expected-mechanisms.json'),('expected-support.json','expected-disclosures.json'),('primary.json','mechanisms.json'),('support.json','disclosures.json'),('primary.log','mechanisms.log'),('support.log','disclosures.log')]:text=text.replace(a,b)
    text=text.replace("first['published_numeric_cells_checked']+second['published_numeric_cells_checked']","first['tables_numeric_cells_checked']")
    text=text.replace("'published_numeric_cells':199","'published_numeric_cells':2008").replace("'groups':20","'groups':11").replace('Saved 20 finite groups.','Saved 11 finite groups.')
    if name=='common.py':
        text=text.replace('import hashlib,json','import hashlib,json,math')
        text=text.replace("return json.loads(path.read_text('utf-8'),object_pairs_hook=pairs,parse_constant=invalid)","""data=json.loads(path.read_text('utf-8'),object_pairs_hook=pairs,parse_constant=invalid)
    def finite(value):
        if isinstance(value,float) and not math.isfinite(value):raise ValueError('nonfinite parsed JSON number')
        if isinstance(value,dict):
            for child in value.values():finite(child)
        if isinstance(value,list):
            for child in value:finite(child)
    finite(data)
    return data""")
    (L/name).write_text(text,encoding='utf8',newline='\n')
(L/'LICENSE.md').write_bytes((old/'LICENSE.md').read_bytes())
(L/'README.md').write_text('''# Seed视频原创伴随包

用Python标准库复核11组固定问题；没有模型、训练、音视频生成或GPU调用。Python 3.10+；本批实际使用3.13。解压进入本目录：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
python -B verify_saved.py reference-run
```

输出目录必须不存在；不允许-O禁用断言。输出包含mechanisms/disclosures各自JSON和日志、summary.json与manifest.json，共6文件。失败记录不覆盖；修复后换新输出目录。无网络、无需安装包、无需.references。

10组机制核查涵盖28表2,008数值结构/范围、163独立手工校验值、80支持标记、门槛/均值/联合分母、分类独赢/并列、混合尺度、257个首帧形状、时空连接/mask、时间身份与分阶段耗时。第11组核两份训练数据摘要的10个数值边界及重叠反例。163是2,008的校验子集；10个披露边界另计，不当作模型样本。

固定答案来自本项目已经人工审读并运行的研究记录。verify_saved.py不执行两个计算模块，逐字段比较结果及来源/输出摘要，拒绝缺字段、额外字段、重复键、非有限数、错类型与篡改。整数/字符串精确比较；浮点绝对容差1e-8、相对1e-9。固定答案不是独立模型复现，也不能抵御攻击者同时替换程序、答案和全部清单；需要可信仓库或包摘要作为根。

表22的0.56越界按已知来源异常保留；表25只存可见20行，正文22项单列，不补造两行。横杠不填0。默认提取的错行版本未采用，固定夹具为已按原页核查的v3。来源版本与摘要关系见SOURCES.md。

DESIGN.md给出B训练、C服务媒体评价、D多GPU完整增量方案，新增入口尚未实现或执行。A的固定检查通过不替代B/C/D结果。原Lab152/153训练、数据、模型与运行记录保持各自真实状态。
''',encoding='utf8',newline='\n')
(L/'SOURCES.md').write_text('''# 固定来源与修改范围

本项目原创程序、机制反例与设计；2026-10-27由research/seed-video-primary-v1两份检查整理为独立目录，只增加显式输出路径和保存记录复核，不复制上游模型源码。

|来源|版本|采用内容|
|---|---|---|
|[Seedance1.0](https://arxiv.org/abs/2506.09113v2)|v2，2025-06-28|首帧VAE形状、空间/时间连接、条件mask、训练与耗时背景|
|[Seedance1.5 Pro](https://arxiv.org/abs/2512.13507v3)|v3，2025-12-23|联合音画公开框架；完整支路与联合损失未知|
|[Seedance2.0](https://arxiv.org/abs/2604.14148v1)|v1，2026-04-15|28表历史数值、80支持标记、任务/量表/范围限制|
|[Seed透明度入口](https://seed.bytedance.com/transparency)|2.0与2.5各v1.0，2026-07-31|两份训练数据摘要的区间与下限|

tables-extracted-v3.json与numeric-anchors.json逐字节保留研究夹具；expected-mechanisms.json中登记两者SHA256，reference-run/manifest.json登记全13个源文件摘要。研究来源的上游快照、文件清单和实际阅读记录分别在项目.references、research/manifests/seed-video-primary-v1.json及research/reading/seed-video-primary-v1.md。独立包不依赖这些目录。

原创时间轴、80ms容差、48位置连接、成本与失败重叠集合均为教学构造；不是官方参数或媒体质量。数据摘要属于提供方声明，没有独立审计其真实语料。报告选择帧只作静态观察，没有因此增加动态视频或音频听核记录。

本包不含PDF、上游网页/插图、权重或上游代码；报告数值用于带出处的技术分析，未改变原资产许可，也不暗示原团队背书。
''',encoding='utf8',newline='\n')
print('Prepared independent sources; write DESIGN before reference run.')
