from pathlib import Path
import json
D=Path(__file__).resolve().parent;p=D/'numeric-anchors.json';raw=p.read_bytes()
with (D/'numeric-anchors-initial.json').open('xb') as f:f.write(raw)
obj=json.loads(raw);fixes={'tts_table5':7,'tts_table9':10,'tts_table4':7,'tts_table10':11,'asr_table7':11,'asr_table9':13,'clasi_table7':13}
for key,page in fixes.items():obj['pdf_groups'][key]['pages']=[page]
g=obj['pdf_groups']['asr_table5'];g['rows']['finetuned_Whisper_Medium_v2']=g['rows'].pop('E2E')
obj['pdf_groups']['asr_table3']['columns'][1:3]=['Aishell2_android','Aishell2_iOS']
p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'page_locators_corrected':fixes,'Whisper_baseline_label_corrected':True,'all_numeric_values_preserved':True}))
