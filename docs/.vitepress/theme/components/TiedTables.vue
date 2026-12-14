<script setup>
import { computed, ref } from 'vue'
import counts from '../data/tied-tables.json'

const model = ref('toy')
const shared = ref(true)
const current = computed(() => counts[shared.value ? 'shared' : 'separate'][model.value])
const size = computed(() => current.value.rows * current.value.width)
const other = computed(() => current.value.named - 2 * size.value)
const format = n => n.toLocaleString('en-US')
const portion = computed(() => (100 * size.value / current.value.named) + '%')
</script>

<template>
  <section class="study tied-tables" aria-label="比较按名字和按参数对象计数">
    <div class="switches" role="group" aria-label="选择模型">
      <button type="button" :aria-pressed="model==='toy'" @click="model='toy'">四行小表</button>
      <button type="button" :aria-pressed="model==='qwen'" @click="model='qwen'">Qwen1.5</button>
    </div>
    <div class="switches" role="group" aria-label="输出头怎样取值">
      <button type="button" :aria-pressed="shared" @click="shared=true">共用一张表</button>
      <button type="button" :aria-pressed="!shared" @click="shared=false">各用一张表</button>
    </div>

    <div aria-live="polite" aria-atomic="true">
      <div class="kv shape">
        <span>一张表</span>
        <strong>{{ format(current.rows) }} × {{ format(current.width) }} = {{ format(size) }}</strong>
      </div>
      <div class="legend quiet">
        <span class="input">输入表</span>
        <span class="output">输出头</span>
        <span v-if="other" class="rest">其余参数</span>
      </div>
      <div v-for="key in ['named', 'unique']" :key="key" class="measure">
        <div class="kv">
          <span>{{ key === 'named' ? '按状态名称' : '按独立参数' }}</span>
          <b>{{ format(current[key]) }}</b>
        </div>
        <div class="bar" aria-hidden="true">
          <i class="input"></i>
          <i v-if="key==='named' || !shared" class="output"></i>
          <i v-if="other" class="rest"></i>
          <i v-if="key==='unique' && shared" class="saved"></i>
        </div>
      </div>
      <div class="result">
        <strong>{{ shared ? '少算一份重复项' : '两份都要计入' }}</strong>
        <span class="delta">相差 {{ format(current.named-current.unique) }} 个数</span>
        <div v-if="model==='toy'" class="note">两边的第二行第一格原来都是 2。把输入表的这一格改成 {{ current.inputAfter }}，输出头对应的格子{{ shared ? '也变成' : '仍是' }} {{ current.outputAfter }}。</div>
        <div v-else class="note">两种结构都有 {{ current.keys }} 个状态名称。{{ shared ? '原配置让输入和输出指向同一张表，斜纹标出扣掉的重复项。' : '这里特意关掉绑定作对照，输入和输出各有一份独立参数。' }}</div>
      </div>
    </div>
    <div class="tools">
      <span class="quiet">{{ model==='toy' ? '小表只计输入表和输出头。' : '其余参数共 ' + format(other) + ' 个。' }}</span>
      <button type="button" @click="model='toy'; shared=true">重来</button>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tied-tables { --a:#147167; --b:#ae5624; --c:#697a94; --part:v-bind(portion); }
.dark .tied-tables { --a:#82e1cd; --b:#ffb079; --c:#9aaaca; }
.switches {
  display:grid;
  grid-template-columns:repeat(2,minmax(0,1fr));
  gap:.45em;
  margin:.45em 0;
}
button { min-height:44px; }
.switches button { padding:.28em .4em; color:var(--vp-c-text-1); }
.switches button[aria-pressed=true] {
  color:var(--a); border-color:var(--a); background:var(--vp-c-brand-soft);
  box-shadow:inset 0 -3px var(--a);
}
.shape { margin:1em 0 .5em; }
.legend { display:flex; flex-wrap:wrap; gap:.25em 1em; }
.legend span::before {
  content:""; display:inline-block; width:.72em; height:.72em; margin-right:.4em;
  border-radius:2px; background:var(--fill);
}
.input { --fill:var(--a); }
.output { --fill:var(--b); }
.rest { --fill:var(--c); }
.measure { margin:.7em 0 1em; }
.measure b { font-size:1.12em; }
.bar { display:flex; overflow:hidden; border-radius:.18em; height:1.28em; margin-top:.22em; }
.bar i { display:block; width:var(--part); background:var(--fill); }
.bar .rest { flex:1; }
.bar .saved {
  color:var(--vp-c-divider);
  background:repeating-linear-gradient(-45deg, transparent 0 5px, currentColor 5px 8px);
  box-shadow:inset 0 0 0 1px currentColor;
}
.result { border-left:.23em solid var(--a); }
.result strong { color:var(--a); margin-right:.8em; }
.delta { display:inline-block; }
.note { margin-top:.25em; }
.tools { margin-top:.65em; justify-content:space-between; }
@container (max-width:14em) {
  .switches { grid-template-columns:1fr; }
  .shape strong { font-size:.9em; }
}
@media(forced-colors:active) {
  .switches button[aria-pressed=true] { outline:2px solid Highlight; }
  .bar { border:1px solid CanvasText; }
  .bar i:not(.saved) { forced-color-adjust:none; }
}
</style>
