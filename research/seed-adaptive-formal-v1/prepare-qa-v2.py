from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
conditions=json.loads((R/'docs/.vitepress/theme/data/seed-adaptive-observations.json').read_bytes())['conditions']
s=(D/'browser-interactions-template.js').read_text(encoding='utf8').replace('CONDITION_DATA',json.dumps(conditions,ensure_ascii=False))
(D/'browser-interactions.js').write_text(s,encoding='utf8',newline='\n')
for name in ['browser-layout.js','browser-search.js','browser-reader.js','browser-final.js','browser-formulas.js']:
    p=D/name;s=p.read_text(encoding='utf8').replace('output/playwright/seed-adaptive-formal/','output/playwright/seed-adaptive-formal-v2/')
    p.write_text(s,encoding='utf8',newline='\n')
p=D/'check-served.py';p.write_text(p.read_text(encoding='utf8').replace("D/'served-check.json'","D/'served-check-v2.json'"),encoding='utf8',newline='\n')
p=D/'check-download.py';p.write_text(p.read_text(encoding='utf8').replace('output/playwright/seed-adaptive-formal/','output/playwright/seed-adaptive-formal-v2/').replace("D/'download-check.json'","D/'download-check-v2.json'"),encoding='utf8',newline='\n')
p=D/'finish-stage.py';s=p.read_text(encoding='utf8')
for stage in ['interactions','layout','search','reader','final','formulas']:s=s.replace('browser-'+stage+'-v1','browser-'+stage+'-v2')
s=s.replace("['build-v1','tests-v1','content-v1','preservation-v1']","['build-v2','tests-v2','content-v1','preservation-v1']").replace("D/'tests-v1.log'","D/'tests-v2.log'")
s=s.replace("'served-check','download-check'","'served-check-v2','download-check-v2'")
s=s.replace('生产构建通过，已有大chunk警告仍列全书性能门。','第二次生产构建通过，已有大chunk警告仍列全书性能门。首次视觉检查发现区间select显示与实际计算不同，改为v-model绑定并加15项显示值/重载断言；原组件、第一轮截图与日志保留。')
s=s.replace("'source_package_reused':True,","'source_package_reused':True,'select_hydration_display_repaired':True,'selected_option_checks':15,'first_HTTP_check_refused_until_preview_ready':True,")
p.write_text(s,encoding='utf8',newline='\n')
print('v2 expectations and separate screenshots/log outputs prepared; v1 evidence preserved')
