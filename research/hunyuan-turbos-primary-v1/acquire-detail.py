from acquire import *
pins=json.loads((D/'acquisition-primary.json').read_bytes())['repositories'];s=pins['TurboS']['revision'];t=pins['T1']['revision']
targets=[('TurboS/report-figures.pdf',f'https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan-TurboS/{s}/Figures/Hunyuan_TurboS_Report.pdf'),('T1/README_EN.md',f'https://raw.githubusercontent.com/Tencent/llm.hunyuan.T1/{t}/README_EN.md'),('official/t1-release.html','https://cloud.tencent.com/product/events/detail/6702'),('official/model-events.html','https://cloud.tencent.com/product/events/103')]
for name in ['intro_p_v1.png','table3.png','table4.png']:targets.append(('TurboS/'+name,f'https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan-TurboS/{s}/Figures/{name}'))
rows=batch(targets);save('acquisition-detail.json',rows);assert all(x.get('status')==200 for x in rows)
