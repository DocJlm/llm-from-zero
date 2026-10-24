from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
assert json.loads((D/'finalize-v1.status.json').read_bytes())['exit_code']==0
assert json.loads((R/'research/hunyuan-video-formal-acceptance-v1.json').read_bytes())['passed_formal_local_acceptance']
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/hunyuan-video-formal-v1','research/reading/hunyuan-video-formal-v1.md','research/manifests/hunyuan-video-formal-v1.json','research/hunyuan-video-formal-acceptance-v1.json','docs/public/labs/152-turning-boat','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/utils/video-conditions.mjs','docs/.vitepress/theme/components/VideoConditionLab.vue','docs/.vitepress/theme/components/VideoSparseBlocksLab.vue','tests/video-conditions.test.mjs']
paths+=['docs/zh-cn/'+p for p in json.loads((D/'integration.json').read_bytes())['pages']]
paths+=['docs/zh-cn/'+p for p in json.loads((D/'start.json').read_bytes())['backlink_files']]
subprocess.run(['git','add','--',*paths],cwd=R,check=True)
print({'staged_requested_paths':len(paths)})
