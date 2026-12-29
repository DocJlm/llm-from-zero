<script setup>
import { computed, ref } from 'vue'
import data from '../data/ddp-coordinate.json'
import { coordinateName, coordinateValues } from '../utils/ddp-coordinate.mjs'
const example = ref('B')
const j = ref(53)
const item = computed(()=>coordinateValues(data,example.value,j.value))
const stages = ['构造 DDP 前的初值','同步初值后','第一次反向后的本地梯度','第二次反向后的同步梯度','更新后的参数']
</script>

<template>
  <section class="study ddp-coordinate" aria-label="查阅 Lab72 的两份副本">
    <div class="tools" role="group" aria-label="有效目标分布">
      <button v-for="c in ['A','B']" :key="c" type="button" :aria-pressed="example===c"
              @click="example=c">{{ c==='A'?'A · 5 和 1':'B · 5 和 0' }}</button>
    </div>
    <label>按第 8.1 节的编号查一个参数
      <select v-model.number="j">
        <option v-for="n in 54" :value="n-1" :key="n">{{ n-1 }} · {{ coordinateName(n-1) }}</option>
      </select>
    </label>
    <div role="status" aria-atomic="true">
      <strong class="name">{{ item.name }}</strong>
      <div v-for="(row,k) of item.rows" class="stage" :key="k">
        <div>{{ stages[k] }}</div>
        <div class="numbers">
          <span v-for="(v,r) of row" :key="r">进程 {{ r }} <b>{{ v.toFixed(8) }}</b></span>
        </div>
      </div>
      <div class="result">
        <div class="kv">全批参照梯度 <b>{{ item.reference.toFixed(8) }}</b></div>
        <div class="kv">全批更新结果 <b>{{ item.expected.toFixed(8) }}</b></div>
        <div class="kv">进程 1 梯度绝对差 <b>{{ item.delta.toExponential(3) }}</b></div>
      </div>
    </div>
    <p class="quiet">两列来自两进程记录。梯度和参数显示八位小数，差值用保存的原数计算。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study button { min-height:44px; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
label,.name { display:block; margin:1em 0 .6em; }
select { display:block; margin-top:.4em; width:100%; min-height:44px; }
.study select,.name { font-size:.94em; overflow-wrap:anywhere; }
.stage { border-top:1px solid var(--vp-c-divider); padding:.45em 0; }
.numbers { display:grid; grid-template-columns:1fr 1fr; column-gap:1em; }
.numbers span { display:flex; flex-wrap:wrap; justify-content:space-between; gap:.3em; }
.numbers b { color:var(--mark); }
.numbers span+span b { color:var(--alt); }
@container (max-width:25em) { .numbers { grid-template-columns:1fr; } }
@container (max-width:18em) { .study select { font-size:.82em; padding-inline:.18em; } }
</style>
