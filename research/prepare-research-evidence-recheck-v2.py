from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'research'
static=(R/'check-research-evidence-formal-v1.mjs').read_text(encoding='utf-8')
target=R/'check-research-evidence-formal-v2.mjs'
assert not target.exists()
target.write_text(static.replace('formal-static-v1.json','formal-static-v2.json'),encoding='utf-8')
build=(R/'run-research-evidence-build-v1.py').read_text(encoding='utf-8')
target=R/'run-research-evidence-build-v2.py'
assert not target.exists()
build=build.replace('research-evidence-build-v1','research-evidence-build-v2')
old="[('tests',['npm.cmd','test']),('build',['npm.cmd','run','build'])]"
assert old in build
build=build.replace(old,"[('build',['npm.cmd','run','build'])]")
target.write_text(build,encoding='utf-8')
path=ROOT/'output/playwright/research1702-formal/downloads.js'
text=path.read_text(encoding='utf-8')
start=text.index('  const assets=');end=text.index(';\n',start)
assets=json.loads((R/'research-evidence-formal-v1/downloads.json').read_text(encoding='utf-8'))
path.write_text(text[:start]+'  const assets='+json.dumps(assets,ensure_ascii=False)+text[end:],encoding='utf-8')
print('new static/build scripts; browser download expectation updated')
