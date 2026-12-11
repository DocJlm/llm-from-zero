<script setup>
import { computed, ref } from 'vue'

const steps = ['加 2', '乘 3', '与 0 取较大值', '减 5']
const cuts = ref([true, true, true])
const save = ref(false)
const groups = computed(() => {
  const result = [[]]
  steps.forEach((step,i) => {
    result[result.length-1].push(step)
    if (cuts.value[i]) result.push([])
  })
  return result
})
const extra = computed(() => Number(save.value && !cuts.value[1]))
const ledger = computed(() => [
  { label:'最初读入和最后写出', n:2, color:'ends' },
  { label:'组与组之间的读写', n:2*(groups.value.length-1), color:'middle' },
  { label:'额外保留第二步', n:extra.value, color:'copy' }
])
const transfers = computed(() => 2 * groups.value.length + extra.value)
</script>

<template>
  <section class="cuts" aria-label="四步计算的读写量">
    <div class="head">在哪一步之后写回数组？</div>
    <div class="options">
      <label v-for="(_, i) in cuts" :key="i">
        <input type="checkbox" v-model="cuts[i]">第 {{ i+1 }} 步后
      </label>
    </div>
    <label><input type="checkbox" v-model="save">另外保留第二步的结果</label>
    <div aria-live="polite" aria-atomic="true">
      <div class="groups">
        <div class="step-group" v-for="(group, i) in groups" :key="i">
          <span>第 {{ i+1 }} 组</span><b>{{ group.join(' → ') }}</b>
        </div>
      </div>
      <div class="bar" aria-hidden="true">
        <span v-for="r in ledger" :key="r.color" :class="r.color" :style="{width: (100*r.n/8)+'%'}"></span>
      </div>
      <div class="amount" v-for="r in ledger" :key="r.color">
        <i :class="r.color"></i><span>{{ r.label }}</span><b>{{ 13*r.n }} 项</b>
      </div>
      <div class="totals">
        <strong>共读写 {{ 13*transfers }} 项</strong>
        <span>若每份数组为 64 MB，共 {{ 64*transfers }} MB</span>
      </div>
      <div class="help">{{ save
        ? (extra ? '第二步原本留在组内，现在要额外写出一份。' : '第二步本来就写回了，可以保留同一份数组。')
        : '只交付最后一步的结果。每道组间边界增加一写一读。' }}</div>
    </div>
  </section>
</template>

<style scoped>
.cuts {
  container-type:inline-size; margin:1.25em 0; padding:.95em 0;
  border-block:1px solid var(--vp-c-divider); line-height:1.6;
  font-size:var(--ev-doc-font-size,16px);font-variant-numeric:tabular-nums;
}
.head {font-weight:600;}
.options,.groups,.bar,.totals,label {display:flex;align-items:center;}
.options,.totals {gap:.1em 1.1em;flex-wrap:wrap;justify-content:space-between;}
label {gap:.36em;min-height:2.4em;cursor:pointer;}
input {width:1.1em;height:1.1em;accent-color:var(--vp-c-brand-1);}
input:focus-visible {outline:2px solid var(--vp-c-brand-1);outline-offset:.16em;}
.groups {gap:.45em;align-items:stretch;margin:.7em 0;flex-wrap:wrap;}
.step-group {
  display:flex; gap:.4em 1em; flex-direction:column;
  padding:.4em .65em; border:1px solid var(--vp-c-divider);
  border-radius:.32em; flex:auto;
}
.step-group span,.help {color:var(--vp-c-text-2);font-size:.92em;}
.bar {height:.95em; background:var(--vp-c-default-soft);margin:1em 0 .6em;overflow:hidden;border-radius:.22em;}
.bar span {height:100%;}
.ends {background:var(--vp-c-brand-1);}
.middle {background:repeating-linear-gradient(120deg,#b87519 0 5px,#edb569 5px 7px);}
.copy {background:#8871d0;}
.amount {display:grid;grid-template-columns:.8em minmax(0,1fr) auto;gap:.5em;align-items:center;padding:.1em 0;}
.amount i {height:.8em;border-radius:.12em;}
.totals {padding:.6em .7em;margin:.65em 0;background:var(--vp-c-bg-soft);}
@container (max-width:26em) {
  .step-group {flex:1 1 100%;flex-direction:row;justify-content:space-between;flex-wrap:wrap;}
  .options {justify-content:start;}
}
</style>
