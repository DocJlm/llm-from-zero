from pathlib import Path
import re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
text=(R/'research/seed-image-formal-v1/verify-stage.py').read_text('utf8')
text=text.replace('seed-image-formal-v1','seed-video-formal-v1').replace('1a8489b3d98ac94dd76b175cf61f13f64eda460c','c54e44af77959ffcf20c833d4fd5dfc1aedfe871')
owned=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
 'docs/.vitepress/theme/components/CausalVideoBudgetLab.vue','docs/.vitepress/theme/components/AVTimelineLab.vue','docs/.vitepress/theme/components/VideoEvidenceLab.vue',
 'docs/.vitepress/theme/components/seed-video-lab.css','docs/.vitepress/theme/utils/seed-video.mjs','tests/seed-video.test.mjs',
 'docs/zh-cn/models/seed-video.md','docs/zh-cn/papers/seedance.md','docs/zh-cn/papers/seedance-audio-video.md','docs/zh-cn/papers/seedance-evaluation.md',
 'docs/zh-cn/models/seed-image.md','docs/zh-cn/course/16-multimodal/video-generation.md','docs/zh-cn/labs/turning-boat.md','docs/zh-cn/labs/beat-preservation.md',
 'labs/152-turning-boat/README.md','labs/153-beat-preservation/README.md','labs/152-turning-boat/seed-video-v1/',
 'docs/public/labs/seed-video/','output/playwright/seed-video-formal-v1/','research/seed-video-formal-v1/',
 'research/reading/seed-video-formal-v1.md','research/seed-video-formal-acceptance-v1.json']
text=re.sub(r'OWNED=\[.*?\]\nREPORT=',lambda _: 'OWNED='+repr(owned)+'\nREPORT=',text,flags=re.S)
text=text.replace('==401','==405').replace('labs/151-preserve-edits/seed-image-v1','labs/152-turning-boat/seed-video-v1')
(D/'verify-stage.py').write_text(text,encoding='utf8',newline='\n')
print('Prepared explicit staging allowlist.')
