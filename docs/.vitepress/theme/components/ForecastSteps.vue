<script setup>
import { computed, ref } from 'vue'
import data from '../data/study-controls.json'

const seedIndex=ref(2)
const names={ inverse_sqrt:'步数平方根的倒数', inverse:'步数的倒数', last:'沿用第 64 步' }
const shown=ref(false)
const row=computed(()=>data.series[seedIndex.value])
const visible=computed(()=>row.value.measurements.slice(0,shown.value?8:4))
const target=computed(()=>row.value.measurements[7])
const y=value=>100*(5.7-value)/.5
const points=computed(()=>visible.value.map((v,i)=>[i*100/7,y(v)].join(',')).join(' '))
const fixed=n=>n.toFixed(5)
</script>

<template>
  <section class="study" aria-label="从四个观测点预测第 128 步">
    <div class="tools">
      <label>训练记录
        <select v-model.number="seedIndex" @change="shown=false">
          <option v-for="(r,i) in data.series" :key="i" :value="i">第 {{ i+1 }} 组</option>
        </select>
      </label>
      <button type="button" class="main" :aria-expanded="shown" @click="shown=!shown">
        {{ shown ? '盖住后四次观测' : '揭开后四次观测' }}
      </button>
    </div>
    <div class="quiet seeds">初值种子 {{ row.seeds[0] }}，顺序种子 {{ row.seeds[1] }}</div>
    <div class="legend"><span>● 实测损失</span><span>◆ 主预测</span></div>
    <div class="plot" aria-hidden="true">
      <span v-for="n in [5.7,5.5,5.3,5.2]" :key="n" class="tick" :style="{top:y(n)+'%'}">{{n}}</span>
      <div class="future"></div>
      <svg viewBox="0 0 100 100" preserveAspectRatio="none">
        <line v-for="n in [5.7,5.5,5.3,5.2]" :key="n" x1="0" x2="100" :y1="y(n)" :y2="y(n)"
              stroke="var(--vp-c-divider)" vector-effect="non-scaling-stroke"/>
        <polyline :points="points" vector-effect="non-scaling-stroke" stroke="var(--mark)" stroke-width="2" fill="none"/>
      </svg>
      <i v-for="(v,i) in visible" :key="i" class="dot" :style="{left:i*100/7+'%',top:y(v)+'%'}"></i>
      <i class="diamond" :style="{top:y(row.estimates.inverse_sqrt)+'%'}"></i>
      <b class="start">16 步</b><b class="cut">64</b><b class="end">128</b>
    </div>
    <div class="readings">
      <div v-for="(v,i) in visible" :key="i"><span class="quiet">{{ (i+1)*16 }} 步</span><b>{{ fixed(v) }}</b></div>
    </div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <div v-if="shown" class="kv observed"><strong>第 128 步实测</strong><b>{{ fixed(target) }}</b></div>
      <div class="quiet">{{shown?'预测值和绝对误差，按未舍入的原数计算':'三种方法给出的第 128 步预测'}}</div>
      <div v-for="(name,key) in names" :key="key" :data-method="key" class="kv estimate">
        <span>{{name}}</span><div><b>{{ fixed(row.estimates[key]) }}</b>
          <span v-if="shown" class="error">相差 {{ fixed(Math.abs(row.estimates[key]-target)) }}</span>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.seeds { margin:.5em 0; }
.legend { display:flex; gap:1em; flex-wrap:wrap; color:var(--mark); font-weight:600; }
.legend span+span { color:var(--alt); }
.plot { margin:1em .8em 2.4em 2.8em; height:10em; position:relative; }
.plot>* { position:absolute; }
.tick { right:calc(100% + .55em); transform:translateY(-50%); width:max-content; white-space:nowrap;
  line-height:1.2; font-size:.85em; color:var(--vp-c-text-2); }
.future { inset:0 0 0 42.857143%; background:var(--tint); border-left:1px dashed var(--vp-c-text-2); }
.plot svg { inset:0; width:100%; height:100%; overflow:visible; }
.dot,.diamond { width:.53em; height:.53em; background:var(--mark); transform:translate(-50%,-50%); border-radius:50%; }
.diamond { border-radius:0; left:100%; background:var(--alt); transform:translate(-50%,-50%) rotate(45deg); }
.plot b { font-weight:500; font-size:.85em; top:calc(100% + .4em); }
.start { left:-.5em; }.cut { left:42.857143%; transform:translateX(-50%); }.end { right:-.6em; }
.readings { display:grid; grid-template-columns:repeat(4,1fr); gap:.45em; }
.readings>div { display:flex; flex-wrap:wrap; gap:0 .4em; justify-content:space-between; padding:.15em .35em; border-left:2px solid var(--vp-c-divider); }
.readings b { font-weight:500; }
.estimate { border-top:1px solid var(--vp-c-divider); margin-top:.4em; padding-top:.4em; }
.estimate>div { display:flex; gap:0 .65em; flex-wrap:wrap; }
.error { white-space:nowrap; }
.observed { margin-bottom:.35em; }
@container (max-width:26em) { .readings { grid-template-columns:repeat(2,1fr); } }
</style>
