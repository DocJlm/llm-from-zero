"""Run only authored chapter/README snippets, never cached upstream code."""
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
paths=[ROOT/'docs/zh-cn/course/05-text-language/perplexity.md',
       ROOT/'labs/23-language-generation/README.md']
records=[]
for path in paths:
    snippets=re.findall(r'```python\n(.*?)\n```',path.read_text(encoding='utf-8'),re.S)
    for number,code in enumerate(snippets,1):
        result=subprocess.run([sys.executable,'-X','utf8','-c',code],cwd=ROOT,
                              capture_output=True,text=True,encoding='utf-8')
        assert result.returncode==0,(path,number,result.stderr)
        records.append({'path':path.relative_to(ROOT).as_posix(),'snippet':number,
                        'status':'passed','stdout':result.stdout})
(ROOT/'research/reading/language-generation-snippet-validation.json').write_text(
    json.dumps({'count':len(records),'records':records},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(f'Ran {len(records)} authored snippets successfully.')
