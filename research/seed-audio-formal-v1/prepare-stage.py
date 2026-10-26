from pathlib import Path
import json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
text=(R/'research/seed-video-formal-v1/verify-stage.py').read_text('utf8')
text=text.replace('seed-video-formal-v1','seed-audio-formal-v1').replace('c54e44af77959ffcf20c833d4fd5dfc1aedfe871','29df40cd8b5b181d0f8c4af1fa11be646bac8813')
owned=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
 'docs/.vitepress/theme/components/ContextSpeechLab.vue','docs/.vitepress/theme/components/InterpretationCommitLab.vue','docs/.vitepress/theme/components/SpeechRewardLab.vue',
 'docs/.vitepress/theme/components/seed-audio-lab.css','docs/.vitepress/theme/utils/seed-audio.mjs','tests/seed-audio.test.mjs']
owned += ['docs/zh-cn/'+x+'.md' for x in ['models/seed-audio','papers/seed-tts','papers/seed-asr','papers/clasi','papers/seed-liveinterpret','papers/seed-full-duplex','papers/seed-scene-audio']]
owned += json.loads((D/'integration.json').read_bytes())['append_only']
owned += ['labs/106-speech-generation/seed-audio-v1/','docs/public/labs/seed-audio/','output/playwright/seed-audio-formal-v1/','research/seed-audio-formal-v1/','research/reading/seed-audio-formal-v1.md','research/seed-audio-formal-acceptance-v1.json']
assert len(owned)==len(set(owned))
text=re.sub(r'OWNED=\[.*?\]\nREPORT=',lambda _:'OWNED='+repr(owned)+'\nREPORT=',text,flags=re.S)
text=text.replace('==405','==412').replace('before_count==12','before_count==15').replace('labs/152-turning-boat/seed-video-v1','labs/106-speech-generation/seed-audio-v1')
(D/'verify-stage.py').write_text(text,encoding='utf8',newline='\n')
print('Prepared explicit staging allowlist; staging waits for final browser acceptance.')
