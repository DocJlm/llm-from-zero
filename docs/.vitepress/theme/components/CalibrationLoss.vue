<script setup>
import { computed, ref } from 'vue'
import { calibratedLoss, labels } from '../utils/calibration-loss.mjs'
const fit = ref(0)
const test = ref(0)
const data = computed(()=>calibratedLoss(fit.value,test.value))
const describe = a=>a.map(x=>'('+x.join(', ')+')').join('、')
const paths=['逐项舍入','连续补偿后','补偿再舍入']
</script>

<template>
  <section class="study calibration-loss" aria-label="比较校准与检验输入">
    <strong>校准时用哪两条输入？</strong>
    <div class="choice fit" role="group" aria-label="校准输入">
      <button type="button" v-for="(s,i) in labels" :key="s" :aria-pressed="fit===i" @click="fit=i">{{ s }}</button>
    </div>
    <div class="values">{{ describe(data.fit) }}</div>
    <strong>检验时用哪两条输入？</strong>
    <div class="choice test" role="group" aria-label="检验输入">
      <button type="button" v-for="(s,i) in labels" :key="s" :aria-pressed="test===i" @click="test=i">{{ s }}</button>
    </div>
    <div class="values">{{ describe(data.test) }}</div>
    <div role="status" aria-atomic="true">
      <div class="kv">第二个权重的变化 <b>0.3 → {{ data.adjusted }} → {{ data.paths[2].weights[1] }}</b></div>
      <div class="grid">
        <div v-for="(row,i) in data.paths" :key="i" class="path">
          <strong>{{ paths[i] }}</strong>
          <div class="kv">权重 <b>{{ row.weights.join('，') }}</b></div>
          <div class="kv">两条误差 <b>{{ row.errors.join('，') }}</b></div>
          <div class="kv">平方和 <b>{{ row.loss }}</b></div>
        </div>
      </div>
      <div class="result">{{ data.paths[0].loss === data.paths[2].loss ? '两种舍入办法的误差平方和相同。' :
        '补偿再舍入后，检验误差平方和'+(data.paths[2].loss < data.paths[0].loss?'变小':'变大')+'了。' }}</div>
    </div>
    <div class="quiet">“连续补偿后”是中间状态，第二个权重还没有落到允许的刻度上。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.choice { display:grid; grid-template-columns:1fr 1fr 1.3fr; gap:.42em; margin:.4em 0; }
.study button { min-height:44px; padding:.25em .05em; }
.study button[aria-pressed=true] { color:var(--vp-c-white); background:var(--vp-c-brand-3); }
.values { margin-bottom:.8em; color:var(--mark); }
.grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.75em; margin-top:.7em; }
.path { border-top:2px solid var(--mark); padding-top:.4em; }
.path:nth-child(2) { border-top:2px dashed var(--vp-c-divider); color:var(--vp-c-text-2); }
.path .kv:last-child b { color:var(--mark); }
.quiet { margin-top:.6em; }
@container(max-width:37em) { .grid { grid-template-columns:1fr; } }
</style>
