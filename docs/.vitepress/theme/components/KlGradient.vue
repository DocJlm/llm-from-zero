<script setup>
import { computed, ref } from 'vue'
import { klGradient } from '../utils/kl-gradient.mjs'
const key = ref('table')
const k = ref(2)
const attached = ref(false)
const info = computed(() => klGradient(key.value, k.value, attached.value))
const show = n => Math.abs(n) < 5e-7 ? '0.000000' : n.toFixed(6)
</script>

<template>
  <section class="study kl-gradient" aria-label="对照 KL 的数值和梯度">
    <label>当前概率表
      <select v-model="key">
        <option value="table">沿用原表</option>
        <option value="swap">交换 A 和 C</option>
        <option value="equal">与参考相同</option>
      </select>
    </label>
    <div class="quiet">按 A、B、C 排列，当前概率为 {{ info.rows.map(r => r.p).join('、') }}，参考概率固定为 0.1、0.6、0.3。</div>
    <div class="options" role="group" aria-label="选估计器">
      <button type="button" v-for="n in [1,2,3]" :key="n" :aria-pressed="k === n" @click="k = n">k{{ n }}</button>
    </div>
    <div class="paths" role="group" aria-label="外层概率是否参与求导">
      <button type="button" :aria-pressed="!attached" @click="attached = false">固定外层权重</button>
      <button type="button" :aria-pressed="attached" @click="attached = true">外层也求导</button>
    </div>
    <div class="readout" aria-live="polite" aria-atomic="true">
      <div class="kv">k{{ k }} 加权均值<b>{{ show(info.mean) }}</b></div>
      <div class="kv">完整 KL<b>{{ show(info.kl) }}</b></div>
      <strong>数值{{ info.sameValue ? '一致' : '不同' }}，梯度{{ info.sameGradient ? '一致' : '不同' }}。</strong>
    </div>
    <div class="quiet">每一行比较对同一个原始分数的导数。数值保留六位小数。</div>
    <div class="rows">
      <div v-for="r in info.rows" :key="r.token" class="row">
        <strong>{{ r.token }}</strong>
        <div>所选求法 <b>{{ show(r.result) }}</b></div>
        <div>完整 KL <b>{{ show(r.target) }}</b></div>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.kl-gradient label { display:flex; align-items:center; flex-wrap:wrap; gap:.4em; }
.kl-gradient button,.kl-gradient select { min-height:44px; }
.kl-gradient button { padding-inline:.16em; }
.options,.paths { display:grid; gap:.4em; margin:.45em 0; grid-template-columns:repeat(3,minmax(0,1fr)); }
.paths { grid-template-columns:repeat(auto-fit,minmax(min(100%,9em),1fr)); }
.kl-gradient [aria-pressed=true] { color:var(--vp-c-white); background:var(--vp-c-brand-3); border-color:transparent; }
.readout { background:var(--tint); border-radius:.5em; padding:.65em; margin:.6em 0; }
.readout strong { display:block; color:var(--mark); margin-top:.35em; }
.row { display:grid; grid-template-columns:2em 1fr 1fr; gap:.5em; border-bottom:1px solid var(--vp-c-divider); padding:.5em 0; }
.row div { display:flex; flex-wrap:wrap; justify-content:space-between; gap:.1em .6em; }
.row div + div { color:var(--mark); }
@container (max-width:30em) {
  .row { grid-template-columns:1.2em minmax(0,1fr); gap:.1em .35em; }
  .row strong { grid-row:span 2; }
}
</style>
