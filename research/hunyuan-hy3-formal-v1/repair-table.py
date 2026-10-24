from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;p=R/'docs/.vitepress/theme/components/DraftVerificationLab.vue';before=D/'before-table-fix';before.mkdir(exist_ok=False);(before/p.name).write_bytes(p.read_bytes());s=p.read_text(encoding='utf8')
assert s.count('<span>目标当前缓存</span>')==1;s=s.replace('<span>目标当前缓存</span>',"<span>{{stage===1?'目标核验临时缓存':'目标已提交缓存'}}</span>");s=s.replace('</style>','.draft-checks table{table-layout:fixed;max-width:100%}.draft-checks th,.draft-checks td{min-width:0!important}\n</style>');p.write_text(s,encoding='utf8',newline='\n')
for name in ['pw-visual.js','pw-reading.js','pw-search.js','pw-interactions.js']:
 s=(D/name).read_text(encoding='utf8').replace('-v1.png','-v2.png')
 if name=='pw-visual.js':
  s=s.replace("'[data-rule-revision],[data-draft-verification]'","'[data-rule-revision],[data-draft-verification],[data-draft-verification] .draft-checks article'").replace("'p,li,label,button,strong,small'","'p,li,label,button,strong,small,table,th,td'")
 if name=='pw-interactions.js':
  s=s.replace("stageCases++", "for(const card of draft.querySelectorAll('.draft-checks article')){const c=card.getBoundingClientRect();for(const cell of card.querySelectorAll('table,th,td')){const b=cell.getBoundingClientRect();if(b.left<c.left-1||b.right>c.right+1)throw Error('Table exceeds its own card')}}stageCases++")
 (D/name.replace('.js','-v2.js')).write_text(s,encoding='utf8',newline='\n')
s=(D/'start-preview.py').read_text(encoding='utf8').replace("'preview.log'","'preview-v2.log'").replace("'preview-owner.json'","'preview-owner-v2.json'").replace("'preview-status.json'","'preview-status-v2.json'");(D/'start-preview-v2.py').write_text(s,encoding='utf8',newline='\n')
report={'finding':'Visual screenshot review found table wider than its own card, although inside the full widget; inherited global th/td min-width100px','before_component_sha256':hashlib.sha256((before/p.name).read_bytes()).hexdigest(),'after_component_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'fix':'Scoped cell min-width0 and fixed table layout; clarify temporary verification cache label','test_extension':'Check table/cell bounds against each card, as well as widget/page; new versioned screenshots','actually_viewed_before_fix':['output/playwright/hunyuan-hy3-formal/'+n for n in ['model-rules-wide-v1.png','model-draft-wide-v1.png','model-draft-results-320-v1.png','paper-rules-results-390-v1.png']],'old_outputs_retained':True,'runtime_calculations_changed':False}
(D/'table-layout-repair.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(report)
