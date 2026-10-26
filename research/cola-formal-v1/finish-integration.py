"""Continue after the first integration script met legacy YAML front matter."""
from pathlib import Path
import hashlib,json,re,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
for rel,ids in [
 ('docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md',['model-seed-continuous','paper-cola']),
 ('docs/zh-cn/course/13-inference-deployment/kv-cache.md',['paper-cola'])]:
    raw=(R/rel).read_bytes();assert raw==(D/'before'/rel).read_bytes()
    text=raw.decode('utf-8');nl='\r\n' if '\r\n' in text else '\n'
    match=re.search(r'(?m)^related:\r?\n(?:  - [^\r\n]+\r?\n)+',text);assert match
    add=''.join('  - '+x+nl for x in ids)
    (R/rel).write_bytes((text[:match.end()]+add+text[match.end():]).encode('utf-8'))
index=R/'docs/.vitepress/theme/index.js';raw=index.read_bytes();assert raw==(D/'before/docs/.vitepress/theme/index.js').read_bytes()
needle=b"    app.component('StableCacheLab', defineAsyncComponent(() => import('./components/StableCacheLab.vue')))"
assert raw.count(needle)==1;nl=b'\r\n' if b'\r\n' in raw else b'\n'
addition=nl.join([b"    app.component('ColaProbabilityLab', defineAsyncComponent(() => import('./components/ColaProbabilityLab.vue')))",
 b"    app.component('ColaBlockLab', defineAsyncComponent(() => import('./components/ColaBlockLab.vue')))"])
index.write_bytes(raw.replace(needle,needle+nl+addition))
src=R/'research/cola-companion-v1/package-v2/cola-companion-v1.zip'
dst=R/'docs/public/labs/cola/cola-companion-v1.zip';dst.parent.mkdir(parents=True,exist_ok=True);assert not dst.exists();shutil.copyfile(src,dst)
assert hashlib.sha256(dst.read_bytes()).hexdigest()=='51451bf2e46d1fdf74983ac202ace509dbc771382abbf7f11395761d5d734474'
with (D/'integration-repair.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({
 'initial_failure':'integrate.py expected JSON related for legacy YAML course front matter; assertion before modifying those two files, theme registration or asset',
 'already_completed':['two formal pages','two JSON related arrays'],
 'repair':'added YAML related entries, registered async components and copied canonical archive',
 'old_prose_unchanged':True,'new_reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
print('Completed YAML links, widget registration and archive copy.')
