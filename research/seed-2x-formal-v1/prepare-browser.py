from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;OLD=R/'research/seed-adaptive-formal-v1'
s=(OLD/'pw.py').read_text(encoding='utf8').replace('-s=seedadaptive','-s=seeddelivery')
(D/'pw.py').write_text(s,encoding='utf8',newline='\n')
s=(OLD/'browser-layout.js').read_text(encoding='utf8').replace('4219','4220').replace("['models/seed-adaptive','papers/seed-adaptive','labs/belief-query']","['models/seed-2x-agents','papers/seed-2x-evidence']").replace('[data-adaptive-choice],[data-belief-evidence],[data-belief-budget]','[data-delivery-repeat],[data-delivery-rubric]').replace('seed-adaptive-formal-v2','seed-2x-formal-v1').replace('layout_combinations:24','layout_combinations:16').replace('answers_opened:18','answers_opened:12').replace('bookmarks_restored:3','bookmarks_restored:2').replace('page.__adaptiveAudit','page.__deliveryAudit')
(D/'browser-layout.js').write_text(s,encoding='utf8',newline='\n')
s=(OLD/'browser-final.js').read_text(encoding='utf8').replace('4219','4220').replace("[['models/seed-adaptive','[data-adaptive-choice]','choice'],['papers/seed-adaptive','[data-belief-evidence]','belief'],['labs/belief-query','[data-belief-budget]','budget']]","[['models/seed-2x-agents','[data-delivery-repeat]','repeat'],['papers/seed-2x-evidence','[data-delivery-rubric]','rubric']]").replace('.adaptive-lab input,.adaptive-lab select','.delivery-lab input,.delivery-lab select').replace('seed-adaptive-formal-v2','seed-2x-formal-v1').replace('page.__adaptiveAudit','page.__deliveryAudit').replace('belief-query-reference-v1.zip','seed-delivery-companion-v1.zip')
(D/'browser-final.js').write_text(s,encoding='utf8',newline='\n')
s=(OLD/'browser-runtime-final.js').read_text(encoding='utf8').replace('page.__adaptiveAudit','page.__deliveryAudit').replace('belief-query-reference-v1.zip','seed-delivery-companion-v1.zip')
(D/'browser-runtime-final.js').write_text(s,encoding='utf8',newline='\n')
print('Reused browser checks adapted to 2 pages and port4220; no browser work yet.')
