<script setup>
import { computed, ref } from 'vue'

const text = '去蓝桥书店吧'
const pieces = [
  { kind: '地名', start: 1, end: 3 },
  { kind: '店名', start: 1, end: 5 },
  { kind: '类别', start: 3, end: 5 }
]
const full = ref(false)
const index = ref(0)
const orders = computed(() => full.value
  ? [[0,1,2], [0,2,1], [1,0,2], [1,2,0], [2,0,1], [2,1,0]]
  : [[0,1], [1,0]])
const order = computed(() => orders.value[index.value])

function advance(step) {
  index.value = (index.value + step + orders.value.length) % orders.value.length
}
function toggle() {
  index.value = 0
  full.value = !full.value
}
const slice = p => text.slice(p.start, p.end)
const describe = p => slice(p) + '（' + p.kind + '）'
const stages = computed(() => {
  const cells = Array.from(text, () => ({ mark: 'O' }))
  return order.value.map(key => {
    const piece = pieces[key]
    for (let i=piece.start; i<piece.end; i++) {
      const mark = i === piece.start ? 'B' : i === piece.end-1 ? 'E' : 'M'
      cells[i] = { key, mark, kind: piece.kind }
    }
    return { piece, cells: cells.slice(1,5) }
  })
})

// Decode from visible marks only. A fragment cannot borrow an overwritten start.
const result = computed(() => {
  const cells = stages.value.at(-1).cells
  const found = []
  const used = new Set()
  let start = null
  for (const [i,cell] of cells.entries()) {
    const pos = i+1
    if (cell.mark === 'B') {
      start = { start: pos, kind: cell.kind }
    } else if (cell.mark === 'M' && start?.kind === cell.kind) {
      continue
    } else {
      if (cell.mark === 'E' && start?.kind === cell.kind) {
        found.push({ ...start, end: pos+1 })
        for (let j=start.start; j<=pos; j++) used.add(j)
      }
      start = null
    }
  }
  const reference = order.value.map(i => pieces[i])
  const match = (a,b) => a.start===b.start && a.end===b.end && a.kind===b.kind
  const missing = reference.filter(p => !found.some(q => match(p,q)))
  const matched = reference.length - missing.length
  const dropped = cells.flatMap((cell,i) => cell.mark !== 'O' && !used.has(i+1) ? [text[i+1]] : [])
  return { found, missing, dropped, matched, total: reference.length }
})
</script>

<template>
  <section class="span-sheet" aria-label="蓝桥书店的标注顺序实验">
    <div class="sheet-top">
      <strong>一个字只能留一张标签</strong>
      <button type="button" class="extra" :aria-pressed="full" @click="toggle">
        <span aria-hidden="true">{{ full ? '✓' : '+' }}</span> 将“书店”也标作类别
      </button>
    </div>
    <div class="steps">
      <button type="button" @click="advance(-1)">上一种</button>
      <span aria-live="polite">顺序 {{ index+1 }} / {{ orders.length }}</span>
      <button type="button" @click="advance(1)">下一种</button>
    </div>
    <div class="writing">
      <div class="strip words" aria-hidden="true">
        <span v-for="(c,i) in text.slice(1,5)" :key="i"><small>{{ i+1 }}</small>{{ c }}</span>
      </div>
      <div v-for="({piece,cells},j) in stages" :key="j" class="line">
        <div class="caption">第 {{ j+1 }} 次写入 <b>{{ describe(piece) }}</b></div>
        <div class="strip">
          <div v-for="(cell,i) in cells" :key="i" :data-kind="cell.kind"
               :class="{ current: j===stages.length-1 && result.dropped.includes(text[i+1]) }">
            <span class="sr">{{ text[i+1] }} </span>
            <b>{{ cell.mark }}</b><span v-if="cell.kind">{{ cell.kind }}</span>
          </div>
        </div>
      </div>
    </div>
    <div class="readout" aria-live="polite" aria-atomic="true">
      <div>能读回 <strong data-found>{{ result.found.map(describe).join('、') }}</strong></div>
      <div>没读回 <span data-missing>{{ result.missing.map(describe).join('、') }}</span></div>
      <div v-if="result.dropped.length" class="note">虚线框里的“{{ result.dropped.join('') }}”缺了同类的开头或结尾，不能独立算一处。</div>
      <div class="scores">
        <div>对照读回清单<b>F1 = 1</b></div>
        <div>对照原始清单<b data-score>F1 = {{ 2 * result.matched }}/{{ result.found.length + result.total }}</b></div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.span-sheet { margin: 1.5em 0; padding: clamp(10px,2vw,20px); border: 1px solid var(--vp-c-divider); border-radius: 12px; font-variant-numeric: tabular-nums; line-height: 1.55; }
.sheet-top,.steps { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap: .6rem; }
.span-sheet button { background:var(--vp-c-bg); color:var(--vp-c-brand-1); min-height:44px; padding:.3em .55em; border:1px solid var(--vp-c-divider); border-radius:6px; font:inherit; font-size:.9em; }
.span-sheet button:hover,.span-sheet button[aria-pressed="true"] { border-color:var(--vp-c-brand-1); background:var(--vp-c-brand-soft); }
.span-sheet button:focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:2px; }
.steps { font-size:.88em; padding:12px 0; margin-top:12px; border-block:1px solid var(--vp-c-divider); }
.strip { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:4px; text-align:center; }
.words { padding-top:10px; font-size:1.25em; font-weight:600; }
.words small { display:block; font-size:.57em; color:var(--vp-c-text-2); font-weight:400; }
.caption { font-size:.86em; margin:.8em 0 .3em; }
.line .strip > div { display:grid; place-content:center; padding:5px 0; font-size:.82em; background:var(--vp-c-bg-soft); border-radius:5px; border:1px solid transparent; }
.line .strip [data-kind="地名"] { background:var(--vp-c-brand-soft); }
.line .strip [data-kind="店名"] { background:var(--vp-c-indigo-soft); }
.line .strip [data-kind="类别"] { background:var(--vp-c-yellow-soft); }
.line .strip .current { border:1px dashed var(--vp-c-text-2); background:var(--vp-c-bg); color:var(--vp-c-text-2); }
.readout { margin-top:1em; border-top:1px solid var(--vp-c-divider); padding-top:.75em; font-size:.92em; }
.readout strong,.scores b { color:var(--vp-c-brand-1); }
.note { margin-top:.5em; color:var(--vp-c-text-2); font-size:.92em; }
.scores { display:flex; flex-wrap:wrap; margin-top:.75em; gap:8px; }
.scores div { flex:1 1 9em; background:var(--vp-c-bg-soft); padding:.5em .7em; border-radius:5px; }
.scores b { display:block; font-size:1.14em; }
.sr { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
</style>
