<script setup>
import { computed, ref } from 'vue'
import { attentionBudget, variants } from '../utils/attention-budget.mjs'

const axis = ref('heads')
const spec = computed(() => variants[axis.value])
const choice = ref(spec.value.base)
const row = computed(() => attentionBudget(axis.value, choice.value))
const base = attentionBudget('heads', 8)
const number = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',')
const difference = computed(() => {
  const change = row.value.matrices - base.matrices
  if (!change) return choice.value === spec.value.base ? '基线配置' : '矩阵权重数与基线相同'
  return '比基线' + (change > 0 ? '多 ' : '少 ') + number(Math.abs(change)) + ' 个权重'
})
</script>

<template>
  <section class="study budgets" aria-label="按论文表 3 逐项改变模型尺寸">
    <div class="kv">
      <b>改动一项，看哪条带子变了</b>
      <button type="button" @click="choice = spec.base">恢复基线</button>
    </div>
    <div class="axes" role="group" aria-label="选择要改变的尺寸">
      <button v-for="(item, key) in variants" :key="key" type="button"
              :aria-pressed="axis === key" @click="axis = key; choice = item.base">
        {{ item.label }}
      </button>
    </div>
    <div class="choices" role="group" :aria-label="spec.label">
      <button v-for="v in spec.values" :key="v" type="button"
              :aria-pressed="choice === v" @click="choice = v">{{ v }}</button>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <div class="strip">
        <div class="kv"><span>查询与键各自的宽度</span><b>{{ row.heads }} × {{ row.key }} = {{ row.heads * row.key }}</b></div>
        <div class="track" aria-hidden="true">
          <i v-for="n in row.heads" :key="n" :style="{ width: row.key / 512 * 100 + '%' }"></i>
        </div>
      </div>
      <div class="strip">
        <div class="kv"><span>值拼接后的宽度</span><b>{{ row.heads }} × {{ row.val }} = {{ row.heads * row.val }}</b></div>
        <div class="track values" aria-hidden="true">
          <i v-for="n in row.heads" :key="n" :style="{ width: row.val / 512 * 100 + '%' }"></i>
        </div>
      </div>
      <div class="strip">
        <div class="kv"><span>前馈内宽</span><b>{{ row.hidden }} / 4096</b></div>
        <div class="track inner" aria-hidden="true">
          <i :style="{ width: row.hidden / 4096 * 100 + '%' }"></i>
        </div>
      </div>
      <div class="quiet">上两行各满 512 格，一段代表一个头。末行另用 4096 格，虚线在基线 2048 处。</div>
      <div class="result">
        <div class="kv"><span>每处注意力的投影权重</span><b>{{ number(row.projection) }}</b></div>
        <div class="kv"><span>每处前馈的矩阵权重</span><b>{{ number(row.feedForward) }}</b></div>
        <div class="kv total"><span>18 处投影与 12 处前馈合计</span><strong>{{ number(row.matrices) }}</strong></div>
        <div class="quiet">{{ difference }}</div>
      </div>
      <div class="kv counts"><b>短句的分数格</b><span>共 {{ number(row.scores) }} 格，允许读 {{ number(row.legal) }} 格</span></div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.budgets { --ink: #126958; --clay: #a04b29; }
.dark .budgets { --ink: #71dac0; --clay: #ffaf85; }
.budgets .kv { gap:.25em .8em; }
.axes, .choices { display:flex; flex-wrap:wrap; gap:.38em; margin-top:.7em; }
.budgets button { color:var(--vp-c-text-1); min-height:2.75em; }
.axes button { flex:auto; font-size:.95em; border-width:0 0 2px; border-radius:0; }
.axes button[aria-pressed=true] { color:var(--ink); border-color:currentColor; background:var(--tint); }
.choices button { flex:1; min-width:2.75em; padding:.35em; }
.choices button[aria-pressed=true] { background:var(--ink); color:var(--vp-c-bg); }
.strip { margin:.85em 0; }
.track { position:relative; display:flex; margin-top:.2em; height:1em; background:var(--tint); }
.track i { display:block; background:var(--ink); }
.track i+i { border-left:2px solid var(--vp-c-bg); }
.values i { background:var(--clay); }
.inner i { background:var(--vp-c-text-2); }
.inner::after { content:''; position:absolute; inset:-.17em 50% -.17em auto;
  border-left:2px dashed var(--vp-c-text-1); box-shadow:1px 0 var(--vp-c-bg); }
.total { border-top:1px solid var(--vp-c-divider); margin-top:.4em; padding-top:.35em; }
.total strong { font-size:1.25em; color:var(--ink); }
.counts { margin-top:.6em; }
@container (max-width:26rem) {
  .axes button { padding:.3em; }
  .strip .kv, .result .kv, .counts { display:grid; gap:0; }
  .result .kv+.kv { margin-top:.45em; }
}
</style>
