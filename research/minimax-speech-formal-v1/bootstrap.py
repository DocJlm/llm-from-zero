from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='ea562e35cbdcd88cf0ae3b27636be9369b5b0b6f' and not (D/'start.json').exists()
for rel in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/minimax-music3.md','docs/zh-cn/course/16-multimodal/audio-inputs.md','docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md','docs/zh-cn/course/16-multimodal/flow-matching.md']:
 p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/rel).read_bytes())
for name in ['run-command.py','pw.py','start-preview.py']:
 s=(R/'research/minimax-music3-formal-v1'/name).read_text(encoding='utf8').replace('minimaxmusic3','minimaxspeech').replace('4204','4205');(D/name).write_text(s,encoding='utf8')
(D/'start.json').write_text(json.dumps({'date':'2026-10-23','parent_commit':parent,'previous_goal_turn':'progress','goal':'active','formal_before':312,'navigation':7,'scope':'Speech andLab143formalpages,twooriginalwidgets,downloads andlocalacceptance','new_agents':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('Speech formal batch initialized')
