from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
assert json.loads((D/'finalize-v1.status.json').read_bytes())['exit_code']==0
lock=json.loads((D/'final-source-lock.json').read_bytes())
paths=[x['path'] for x in lock]+['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/hunyuan-ocr-formal-acceptance-v1.json','research/manifests/hunyuan-ocr-formal-v1.json','research/reading/hunyuan-ocr-formal-v1.md','research/hunyuan-ocr-formal-v1']
assert len(paths)==len(set(paths))
subprocess.run(['git','add','--',*paths],cwd=R,check=True)
print({'explicit_staging_targets':len(paths)})
