<script setup>
import { computed, ref } from 'vue'
import { pairing } from '../utils/record-pairing.mjs'

const swapped = ref(false)
const mode = ref('broadcast')
const modes = [['broadcast', '每人减三次'], ['position', '按位置减'], ['id', '按编号减']]
const result = computed(() => pairing(swapped.value, mode.value))
</script>

<template>
  <section class="record-pairs" aria-label="同一次练习的预测和实际值">
    <div role="group" aria-label="实际答对数的顺序" class="options">
      <button type="button" :aria-pressed="!swapped" @click="swapped = false">保持原顺序</button>
      <button type="button" :aria-pressed="swapped" @click="swapped = true">交换前两条</button>
    </div>
    <div role="group" aria-label="相减方式" class="options modes">
      <button type="button" v-for="[key, label] in modes" :key="key" :aria-pressed="mode === key"
        @click="mode = key">{{ label }}</button>
    </div>
    <div class="guide">每行取一个预测数，减去上方的实际答对数。空格表示这对没参加计算。</div>
    <div role="table" aria-label="差值表" class="grid">
      <div role="row">
        <div role="columnheader" class="corner">预测 ↓<br>实际 →</div>
        <div role="columnheader" v-for="col in result.columns" :key="col.name">
          {{ col.name }}<strong>{{ col.value }}</strong>
        </div>
      </div>
      <div role="row" v-for="row in result.rows" :key="row.name">
        <div role="rowheader">{{ row.name }}<strong>{{ row.value }}</strong></div>
        <div role="cell" v-for="(cell,j) in row.cells" :key="result.columns[j].name"
          :class="{ matched: cell.selected && cell.same, mixed: cell.selected && !cell.same }">
          <template v-if="cell.selected">
            <strong>{{ cell.difference }}</strong><span>{{ cell.same ? '本人' : '跨人' }}</span>
          </template>
          <span v-else class="visually-hidden">未比较</span>
        </div>
      </div>
    </div>
    <div role="status" aria-atomic="true" class="outcome">
      <div>结果形状 <b>{{ result.shape }}</b>，算了 <b>{{ result.squares.length }}</b> 个差，其中 <b>{{ result.mismatch }}</b> 个跨了人。</div>
      <div>差的平方相加</div>
      <div class="arithmetic">{{ result.squares.join(' + ') }} = {{ result.total }}</div>
      <div v-if="mode === 'broadcast'">小林的预测同时减了三个人的实际值。只想核自己的成绩，该留下哪几格？</div>
      <div v-else-if="result.mismatch">小林的 7 减了小周的 6，小周的 5 减了小林的 8。数量对了，人没对上。</div>
      <div v-else-if="mode === 'position'">两列顺序相同，这次按位置就能配对。试试交换前两条。</div>
      <div v-else>每条预测都找到了同一编号的实际值。交换列的位置，三个人各自的差保持不变。</div>
    </div>
  </section>
</template>

<style scoped>
.record-pairs { container-type:inline-size; margin:24px 0; padding:clamp(10px,3%,20px); border:1px solid var(--vp-c-divider); border-radius:12px; line-height:1.5; font-variant-numeric:tabular-nums; }
.options { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:9px; }
button { min-height:44px; flex:1 1 6em; padding:5px; border:1px solid var(--vp-c-divider); border-radius:7px; font-size:.94em; line-height:1.4; }
button[aria-pressed="true"] { border-color:var(--vp-c-brand-1); background:var(--vp-c-brand-soft); font-weight:650; }
button:hover { border-color:var(--vp-c-brand-1); }
button:focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
.guide { margin:16px 0 8px; color:var(--vp-c-text-2); }
.grid { display:grid; gap:4px; }
[role=row] { display:grid; grid-template-columns:1.15fr repeat(3,1fr); gap:4px; }
[role=row]>div { display:grid; align-content:center; text-align:center; font-size:.9em; padding:5px 0; min-height:3.5em; border-radius:6px; }
[role=row]>.corner { font-size:.8em; color:var(--vp-c-text-2); }
[role=cell] { background:var(--vp-c-bg-soft); }
[role=cell] strong { font-size:1.13em; }
[role=cell] span { font-size:.85em; }
[role=cell].matched { background:var(--vp-c-brand-soft); color:var(--vp-c-brand-1); box-shadow:inset 0 0 0 1px currentColor; }
[role=cell].mixed { background:var(--vp-c-warning-soft); color:var(--vp-c-warning-1); }
.outcome { display:grid; gap:5px; margin-top:14px; overflow-wrap:anywhere; }
.arithmetic { font-weight:650; }
@container (max-width: 20em) {
  .modes button { flex-basis:100%; }
}
</style>
