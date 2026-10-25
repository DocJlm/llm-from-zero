from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;old=R/'research/seed-formal-v1'
s=(old/'browser-layout.js').read_text(encoding='utf8')
for a,b in [('4217','4218'),('models/seed-thinking','models/seed-oss'),('papers/seed-thinking','papers/seed-oss'),('labs/warehouse-route','labs/two-counter'),('seed-formal/','seed-oss-formal/'),('page.__seedAudit','page.__ossAudit'),('[data-warehouse-route],[data-seed-advantage],[data-seed-queue]','[data-oss-shape],[data-oss-budget],[data-oss-recovery]')]:s=s.replace(a,b)
s=s.replace("await page.locator(widgets).first().waitFor()","await page.locator('.vp-doc h1').waitFor()")
s=s.replace("window.scrollTo(0,e.getBoundingClientRect().top+scrollY-105)","window.scrollTo(0,e?e.getBoundingClientRect().top+scrollY-105:0)")
(D/'browser-layout.js').write_text(s,encoding='utf8',newline='\n')
s=(old/'browser-reader.js').read_text(encoding='utf8')
for a,b in [('4217','4218'),('models/seed-thinking','models/seed-oss'),('papers/seed-thinking','papers/seed-oss'),('labs/warehouse-route','labs/two-counter'),('seed-formal/','seed-oss-formal/'),('page.__seedAudit','page.__ossAudit'),('[data-warehouse-route]','[data-oss-budget]'),('[data-seed-queue]','[data-oss-recovery]')]:s=s.replace(a,b)
s=s.replace("['源码、配置与数据包','downloaded-source.zip'],['独立评分包','downloaded-scorer.zip'],['三个诊断actor推理包','downloaded-neural.zip'],['真实版本队列包','downloaded-queue.zip']","['源码与数据包','downloaded-source.zip'],['评分包','downloaded-scorer.zip'],['神经推理包','downloaded-neural.zip'],['恢复队列包','downloaded-queue.zip']")
s=s.replace("['长推理先要有可信的反馈','把奖励、优势和采样成本逐项对上','仓库路线实验']","['隐藏宽度、思考预算与输出上限','从模型卡走到生成入口','双计数器实验']")
s=s.replace("[['route','[data-oss-budget]'],['advantage','[data-seed-advantage]'],['queue','[data-oss-recovery]']]","[['budget','[data-oss-budget]'],['recovery','[data-oss-recovery]']]")
(D/'browser-reader.js').write_text(s,encoding='utf8',newline='\n')
s=(old/'browser-search.js').read_text(encoding='utf8')
start=s.index("[\n  ['长推理");end=s.index(']){',start)
s=s[:start]+"[\n ['隐藏宽度','/models/seed-oss#','Seed-OSS'],['从模型卡走到生成入口','/papers/seed-oss#','Seed-OSS'],['双计数器实验','/labs/two-counter#','双计数器'],['80个头','/models/seed-oss#','5120'],['顺着预算走到Jinja模板','/papers/seed-oss#','模板'],['输出写到文件','/labs/two-counter#','提交成功']"+s[end:]
s=s.replace('seed-formal/','seed-oss-formal/').replace("hasText:'半条路线'","hasText:'提交成功'").replace('warehouse-route','two-counter')
(D/'browser-search.js').write_text(s,encoding='utf8',newline='\n')
print('layout/reader/search adapted; browser not yet run')
