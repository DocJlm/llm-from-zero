from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'docs/.vitepress/theme/components/ReplicationTargetLab.vue'
out=ROOT/'research/replication-target-formal-v1/matrix-before'
out.mkdir(exist_ok=False)
before=source.read_bytes()
(out/source.name).write_bytes(before)
text=before.decode('utf-8')
start=text.index('      <div class="rt-matrices">')
end=text.index('      <dl class="rt-errors">',start)
block=text[start:end]
rows=block.splitlines()
for i,line in enumerate(rows):
    if line.lstrip().startswith('<table>'):
        label='权重矩阵' if 'logical_weight' in line else '输出矩阵'
        rows[i]='        <div class="rt-matrix-scroll" tabindex="0" role="region" aria-label="'+label+'，窄屏可横向滚动">'+line.strip()+'</div>'
text=text[:start]+'\n'.join(rows)+'\n'+text[end:]
assert text.count('class="rt-matrix-scroll"')==2
text=text.replace('summary,pre,.rt-scroll):focus-visible','summary,pre,.rt-scroll,.rt-matrix-scroll):focus-visible')
text=text.replace('.rt-matrices{display:grid;grid-template-columns:1fr 1fr;',
                  '.rt-matrices{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));')
text=text.replace('.rt-matrices table{',
                  '.rt-matrix-scroll{min-width:0;max-width:100%;overflow-x:auto}.rt-matrices table{')
assert text!=before.decode('utf-8')
after=text.encode('utf-8');source.write_bytes(after)
(out/'repair.json').write_text(json.dumps({
    'reason':'visual inspection found float32 matrix clipping at 320px; page-width assertion alone missed inner overflow',
    'diagnosis':'output/playwright/replication1703-formal/matrix-before.json',
    'before_sha256':hashlib.sha256(before).hexdigest(),
    'after_sha256':hashlib.sha256(after).hexdigest(),
    'change':'independent named keyboard-scrollable containers for both matrices; no numerical or content changes'
},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Saved original component and repaired both matrix containers.')
