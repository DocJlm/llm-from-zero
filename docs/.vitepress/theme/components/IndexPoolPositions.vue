<script setup>
import { computed, ref } from 'vue'
import evidence from '../data/indexpool-positions.json'
import { comparePositions } from '../utils/indexpool-positions.mjs'

const seed = ref(133)
const sequence = ref(354)
const prefix = ref(64)
const options = [...evidence.ids].sort((a,b) => a-b)
const report = computed(() => comparePositions(evidence, seed.value))
const current = computed(() => report.value.bySequence.find(x => x.id === sequence.value))
const row = computed(() => current.value.probes.find(x => x.prefix === prefix.value))
const methods = [['uniform', '均匀池'], ['gate', '学习门']]
const signed = n => n > 0 ? '+' + n : String(n)
const list = items => items.length ? items.join('、') : '无'
function example(id, n) {
  seed.value = 133
  sequence.value = id
  prefix.value = n
}
</script>

<template>
  <section class="pool-trace" aria-label="逐次核对找回的位置" data-pool-trace>
    <header><b>逐次对照</b><span>测试集 · 64 条序列 × 5 次查询</span></header>
    <div class="examples" role="group" aria-label="种子 133 的例子">
      <button type="button" @click="example(354, 64)">都找回两个</button>
      <button type="button" @click="example(325, 32)">一增一减</button>
      <button type="button" @click="example(400, 16)">多找回两个</button>
    </div>
    <div class="choices">
      <label>训练种子
        <select v-model.number="seed">
          <option v-for="v of [133,134,135]" :key="v" :value="v">{{ v }}</option>
        </select>
      </label>
      <label>序列编号
        <select v-model.number="sequence">
          <option v-for="id of options" :key="id" :value="id">{{ id }}</option>
        </select>
      </label>
    </div>
    <div class="bar-title">可见位置数 <small>下方的差值是学习门减均匀池</small></div>
    <div class="prefixes" role="group" aria-label="选择可见位置数">
      <button v-for="r of current.probes" :key="r.prefix" type="button" @click="prefix = r.prefix"
        :aria-label="r.prefix+' 个位置，差值 '+signed(r.delta)" :aria-pressed="prefix === r.prefix">
        <strong>{{ r.prefix }}</strong>
        <span :class="{ less: r.delta < 0, more: r.delta > 0 }">{{ signed(r.delta) }}</span>
      </button>
    </div>
    <div class="trace" aria-live="polite" aria-atomic="true">
      <div class="teacher">教师前八名 <small>按分数从高到低，编号从 0 开始</small></div>
      <div class="cells" aria-label="教师选出的位置">
        <b v-for="p of row.top" :key="p">{{ p }}</b>
      </div>
      <div v-for="[field, label] in methods" :key="field" class="method" :data-method="field">
        <div class="count"><b>{{ label }}</b><span>组号 {{ list(row[field].cards) }}</span>
          <strong>{{ row[field].found.length }} / 8</strong></div>
        <div class="cells">
          <span v-for="p of row[field].positions" :key="p" :class="{ hit:row[field].found.includes(p) }">
            {{ p }}<span class="sr">{{ row[field].found.includes(p) ? '命中' : '未命中' }}</span>
          </span>
        </div>
      </div>
      <div class="answer">
        <div>学习门多找回的位置<b>{{ list(row.gained) }}</b></div>
        <div>学习门没再找回的位置<b>{{ list(row.lost) }}</b></div>
      </div>
      <p class="sequence">这次差 {{ signed(row.delta) }} 个。把序列 {{ sequence }} 的五次查询合起来，均匀池找回 {{ current.before }} 个，学习门找回 {{ current.after }} 个。</p>
    </div>
    <small>有底色和下划线的编号在教师前八名中出现过。下两排按选中的组展开，每组四个位置。</small>
    <details>
      <summary>查看种子 {{ seed }} 的全部 320 次查询</summary>
      <p>均匀池找回 {{ report.queries.before }} / {{ report.denominator }}，学习门找回 {{ report.queries.after }} / {{ report.denominator }}。</p>
      <p>有 {{ report.different }} 次查询找回的成员不同，其中 {{ report.swapped }} 次两边找回的数量相等。</p>
      <p v-for="[field, title] in [['queries','每次查询单独算'],['sequences','每条序列合并算']]" :key="field">
        <b>{{ title }}</b>，{{ report[field].up }} 次增加，{{ report[field].down }} 次减少，{{ report[field].equal }} 次不变。只加正差得到 {{ report[field].gain }}，只加负差得到 −{{ report[field].loss }}。
      </p>
    </details>
  </section>
</template>

<style scoped>
.pool-trace { --edge: var(--vp-c-divider); --up: #006d64; --down: #a64218; container-type:inline-size;
  padding:1rem; margin:1.5rem 0; background:var(--vp-c-bg-soft); color:var(--vp-c-text-1); border-block:2px solid var(--vp-c-brand-1); font-size:.94rem; }
.dark .pool-trace { --up:#74ddce; --down:#ffb38d; }
header,.bar-title,.teacher,.count { display:flex; align-items:baseline; justify-content:space-between; flex-wrap:wrap; gap:.3rem .6rem; line-height:1.6; }
header b { font-size:1.15rem; }
header span,small,.count span { color:var(--vp-c-text-2); font-size:.83rem; line-height:1.65; }
button,select { min-height:44px; border:1px solid var(--edge); border-radius:6px; background:var(--vp-c-bg); color:inherit; font:inherit; cursor:pointer; padding:.35rem .55rem; }
:is(button,select,summary):focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:2px; }
button:hover,button[aria-pressed="true"] { border-color:var(--vp-c-brand-1); background:var(--vp-c-brand-soft); }
button[aria-pressed="true"] { box-shadow:inset 0 -3px var(--vp-c-brand-1); }
.examples { display:flex; flex-wrap:wrap; gap:.45rem; margin:.85rem 0; font-size:.84rem; }
.choices,.answer { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.75rem; margin:.8rem 0; }
.choices label { display:grid; gap:.3rem; }
select { appearance:auto; width:100%; min-width:0; }
.prefixes,.cells { display:grid; gap:.3rem; grid-template-columns:repeat(5,minmax(0,1fr)); margin:.5rem 0; font: .91rem/1.5 var(--vp-font-family-mono); }
.prefixes button { display:grid; gap:.2rem; padding:.4rem 0; }
.prefixes span { color:var(--vp-c-text-2); }
.prefixes .more { color:var(--up); font-weight:700; }
.prefixes .less { color:var(--down); font-weight:700; }
.trace { margin:.95rem 0 .35rem; padding:.85rem; background:var(--vp-c-bg); border-radius:8px; }
.cells { text-align:center; grid-template-columns:repeat(8,minmax(0,1fr)); }
.cells > * { padding:.32rem 0; font-weight:600; border-radius:4px; }
.cells > span { background:var(--vp-c-bg-soft); color:var(--vp-c-text-2); }
.cells .hit { background:color-mix(in srgb,var(--up) 13%,transparent); color:var(--up); text-decoration:underline 2px; text-underline-offset:3px; }
.method { border-top:1px dashed var(--edge); padding-top:.6rem; }
.count strong { margin-left:auto; font-family:var(--vp-font-family-mono); }
.answer { font-size:.84rem; overflow-wrap:anywhere; }
.answer b { display:block; font-size:1rem; color:var(--up); }
.answer div+div b { color:var(--down); }
.pool-trace .sequence { margin:.35rem 0 0; font-size:.91rem; line-height:1.65; }
.pool-trace details { margin-top:.6rem; border-top:1px solid var(--edge); }
.pool-trace summary { padding:.7rem 0 .3rem; cursor:pointer; }
.sr { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
@container (max-width: 26rem) {
  .cells { grid-template-columns:repeat(4,minmax(0,1fr)); }
  .trace { padding:.55rem; }
  .examples { gap:.3rem; }
  .examples button { flex:1 1 auto; padding:.3rem; }
  .answer { grid-template-columns:1fr; gap:.25rem; }
  .answer b { margin-left:.5rem; display:inline; }
  .count span { width:100%; order:3; }
}
</style>
