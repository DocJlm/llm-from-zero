from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
accept=json.loads((R/'research/hunyuan-image-formal-acceptance-v1.json').read_bytes());assert accept['passed_bounded_formal_acceptance']
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/hunyuan-image-formal-v1','research/hunyuan-image-formal-acceptance-v1.json','research/manifests/hunyuan-image-formal-v1.json','research/reading/hunyuan-image-formal-v1.md','docs/public/labs/151-preserve-edits','docs/.vitepress/theme/components/ImageLatentPathLab.vue','docs/.vitepress/theme/components/ImageConditionMaskLab.vue','docs/.vitepress/theme/utils/image-generation.mjs','docs/.vitepress/theme/index.js','docs/.vitepress/theme/style.css','docs/.vitepress/theme/data/catalog.json','tests/image-generation.test.mjs','labs/151-preserve-edits/README.md']+accept['new_pages']+[x['path'] for x in json.loads((D/'integration.json').read_bytes())['backlinks']]
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R)
code=subprocess.call(['git','-c','gc.auto=0','-c','maintenance.auto=false','add','--',*paths],cwd=R);raise SystemExit(code)
