<script setup>
import { computed, reactive } from 'vue'
import graph from '../../../../labs/202-graph-paths/cards.json'
import { tracePlaces } from '../utils/graph-paths.mjs'

const defaults = { join: 'name', hops: 2, require: false, missing: false }
const config = reactive({ ...defaults })
const result = computed(() => tracePlaces(graph, config))
const record = Object.fromEntries(graph.rows.map(r => [r[0], r]))
const name = k => graph.names[k]
const label = k => name(k) + (['P7','V4'].includes(k) ? ' ' + k : '')
const lead = p => p.score === result.value.candidates[0].score
</script>

<template>
  <section class="study path-lab" aria-label="摄影社上课地点的路径实验">
    <div class="kv intro"><b>{{ graph.question }}</b>
      <button type="button" @click="Object.assign(config, defaults)">还原</button>
    </div>
    <div class="options">
      <div role="group" aria-label="怎样连接两条记录">
        <button type="button" v-for="k in ['name','id']" :key="k" :aria-pressed="config.join===k"
                @click="config.join=k">{{ k==='id' ? '按编号接' : '按名称接' }}</button>
      </div>
      <div role="group" aria-label="最多走几步">
        <button type="button" v-for="n in [2,3]" :key="n" :aria-pressed="config.hops===n"
                @click="config.hops=n">最多 {{ n }} 步</button>
      </div>
      <label><input type="checkbox" v-model="config.require">末步只留“上课地点”</label>
      <label><input type="checkbox" v-model="config.missing">撤下记录 03</label>
    </div>
    <div class="quiet">每条指向终点的记录得 1 分。最后一步写明上课地点，另加 1 分。</div>
    <div class="paths" aria-live="polite" aria-atomic="true">
      <div v-for="p in result.candidates" :key="p.rows.join('-')" class="route" :data-path="p.rows.join('-')">
        <div class="kv heading">
          <strong>{{ name(p.place) }}</strong>
          <span :class="{ winner: lead(p) }">{{ lead(p) ? (result.delivered.length > 1 ? '并列送审' : '送审') : '未送审' }} · {{ p.score }} 分</span>
        </div>
        <div class="rail">
          <div v-for="(rid,i) in p.rows" :key="rid" class="leg"
               :class="{ gap: i && record[p.rows[i-1]][3]!==record[rid][1] }">
            <span class="ticket">{{ rid }}</span>
            <span class="connection"><span>{{ label(record[rid][1]) }}</span>
              <span class="edge">{{ record[rid][2] }} →</span>
              <span class="destination">{{ label(record[rid][3]) }}</span></span>
          </div>
        </div>
        <div class="diagnosis" :class="{ good: p.supported }">
          <template v-if="!p.continuous">编号断开了。上一条到 P7，这条从 V4 出发。</template>
          <template v-else-if="!p.supported">这里只能确认报名台在哪儿。</template>
          <template v-else>{{ lead(p) ? '编号和关系都能对上。' : '有依据，但分数没进第一名。' }}</template>
        </div>
      </div>
      <div v-if="!result.candidates.length" class="route">没有符合条件的路径。检查记录 03 是否还在。</div>
      <div class="result">
        <div class="kv"><span>只复核第一名和并列项</span><strong>{{ result.answer }}</strong></div>
        <div class="quiet">找到 {{ result.candidates.length }} 条，送审 {{ result.delivered.length }} 条。</div>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.path-lab { --pine:#116754; --alert:#914111; --stamp:#e1f1e9; }
.dark .path-lab { --pine:#8ee0bd; --alert:#ffb379; --stamp:#173c35; }
.path-lab .intro { align-items:center; gap:.6em; }
.options { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.6em 1em; margin:1em 0 .35em; }
.options [role=group] { display:flex; gap:.25em; }
.options button { flex:1; min-height:2.85em; padding:.36em .22em; color:var(--vp-c-text-1); }
.options button[aria-pressed=true] { color:var(--vp-c-bg); background:var(--pine); border-color:var(--pine); }
.options label { display:flex; align-items:center; gap:.55em; min-height:2.65em; cursor:pointer; }
.options input { appearance:auto; accent-color:var(--pine); width:1.15em; height:1.15em; flex:none; }
.options input:focus-visible { outline:2px solid var(--pine); outline-offset:3px; }
.path-lab button:focus-visible { outline-color:var(--pine); }
.paths { margin-top:.8em; }
.route { padding:.85em 0; border-top:1px solid var(--vp-c-divider); }
.heading { font-size:1.02em; }
.heading span { color:var(--vp-c-text-2); font-size:.92em; }
.heading span.winner { color:var(--pine); font-weight:650; }
.rail { display:grid; gap:.55em; margin:.55em 0; }
.leg { display:flex; gap:.7em; align-items:baseline; position:relative; }
.leg+.leg::before { content:''; position:absolute; inset:auto auto calc(100% - .25em) 1em; height:.83em;
  border-left:2px solid var(--pine); }
.leg.gap::before { border-left:2px dashed var(--alert); }
.ticket { flex:none; width:2em; text-align:center; font-weight:650; background:var(--stamp);
  color:var(--pine); border-radius:.25em; position:relative; }
.gap .ticket { background:var(--tint); color:var(--alert); outline:1px dashed currentColor; }
.connection { display:flex; align-items:baseline; flex-wrap:wrap; column-gap:.25em; min-width:0; }
.connection span { white-space:nowrap; }
.edge { color:var(--vp-c-text-2); }
@container (max-width:23rem) {
  .connection { font-size:.94em; }
}
.diagnosis { color:var(--alert); font-size:.93em; }
.diagnosis.good { color:var(--pine); }
.result { margin:0; background:var(--stamp); border-inline-start:3px solid var(--pine); }
.result strong { font-size:1.23em; color:var(--pine); }
@container (max-width:34rem) {
  .options { grid-template-columns:1fr; gap:.4em; }
  .intro button { min-height:2.7em; }
}
</style>
