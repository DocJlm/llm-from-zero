from pathlib import Path
import json
D=Path(__file__).resolve().parent
names=['browser-interactions.js','browser-layout.js','browser-reader.js','browser-search.js','browser-formulas.js','browser-tables.js','browser-final.js','browser-runtime-final.js']
for name in names:
    p=D/name;s=p.read_text('utf8');s=s.replace('page.__codeAudit','page.__codeAuditV2')
    if name=='browser-interactions.js':s=s.replace(' return {passed:true,filter_reference_cases:'," assert(page.__codeAuditV2.errors.length===0&&page.__codeAuditV2.console.length===0&&page.__codeAuditV2.badResponses.length===0,'runtime audit '+JSON.stringify(page.__codeAuditV2));\n return {passed:true,filter_reference_cases:")
    p.write_text(s,encoding='utf8',newline='\n')
for name in ['finish-stage.py','verify-final.py']:
    p=D/name;s=p.read_text('utf8').replace('tests-v1','tests-v2').replace('build-v1','build-v2').replace('browser-interactions-v1','browser-interactions-v2').replace('431','432')
    p.write_text(s,encoding='utf8',newline='\n')
record={'initial_build':'build-v1','initial_interaction':'browser-interactions-v1.json','finding':'FIM start/end v-model and secondary handlers exposed a temporary reversed interval; RangeError: end appeared in console although final visible values recovered','repair':'Store both bounds in one ref object; event handler replaces them atomically via moveFimCut','regression_interval_transitions':11132,'current_tests':'tests-v2','current_build':'build-v2','current_interaction_expected':'browser-interactions-v2','initial_visual_files_viewed':['initial-filter-light.png','initial-fim-dark.png','initial-diffusion-light.png'],'visual_followup':'Restore native select arrow with appearance:auto; initial layout had no document overflow','all_initial_logs_preserved':True,'current_browser_audit':'fresh __codeAuditV2; initial __codeAudit retained in v1 evidence'}
(D/'repair-record.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print('Updated current acceptance targets; preserved initial source and logs.')
