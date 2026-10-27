<script setup>
import {ref,computed,useId} from 'vue'
import {prefixSources} from '../utils/reference-voice.mjs'
const uid=useId(),frame=ref(0),layers=ref(1),peek=ref(false)
const result=computed(()=>prefixSources({frame:frame.value,layers:layers.value,peek:peek.value}))
const short=['音色','文字','S0','S1','S2','S3']
const reset=()=>{frame.value=0;layers.value=1;peek.value=false}
const path=computed(()=>result.value.leaked?`${result.value.labels[result.value.forbidden[0]]} → 第1层前缀 → 第2层预测帧${frame.value}`:peek.value?(frame.value===3?'此截取例子没有帧3的答案输入；错误前缀规则仍影响前面的预测。':'当前只有一层，前缀读入的信息还没有传到下一层声音位置。'):'前缀只读取前缀；声音位置无法绕过它读取当前或之后的答案。')
</script>
<template>
 <section class="branch-lab reference-prefix" data-reference-prefix :aria-labelledby="uid+'-title'">
  <header><span>沿信息路径逐层检查</span><small>原创缩略图 · 4个预测位置</small></header>
  <h3 :id="uid+'-title'">声音用了三角遮罩，为什么仍会泄漏？</h3>
  <div class="branch-controls">
   <label :for="uid+'-frame'">选择待预测帧<select :id="uid+'-frame'" v-model.number="frame" data-control="frame"><option v-for="n in 4" :key="n" :value="n-1">帧{{n-1}}</option></select></label>
   <label :for="uid+'-layers'">传播层数：{{layers}}<input :id="uid+'-layers'" v-model.number="layers" data-control="layers" type="range" min="1" max="3" step="1"></label>
  </div>
  <label class="prefix-toggle" :for="uid+'-peek'"><input :id="uid+'-peek'" v-model="peek" data-control="peek" type="checkbox">错误做法：允许前缀读取所有声音输入</label>
  <p class="prefix-legend">行是查询位置，列是它能读取的输入。“读”表示允许，“·”表示禁止；选中行负责预测当前帧。S0读起始标记，S1读帧0，依次右移一格。</p>
  <table class="prefix-matrix" aria-label="单层可读取关系"><thead><tr><th scope="col">行↓</th><th v-for="(name,k) in short" :key="k" scope="col">{{name}}</th></tr></thead><tbody><tr v-for="(row,q) in result.matrix" :key="q" :class="{selected:q===result.row}"><th scope="row">{{short[q]}}</th><td v-for="(allowed,k) in row" :key="k" :data-cell="`${q}-${k}`" :data-allowed="allowed" :class="{allowed,unsafe:peek&&q<2&&k>=2}" :aria-label="`${short[q]}${allowed?'可以':'不能'}读取${short[k]}`">{{allowed?'读':'·'}}</td></tr></tbody></table>
  <p class="prefix-sources-title"><strong>{{result.target}}</strong>，经过{{layers}}层后可能接触到的原始输入：</p>
  <ul class="prefix-sources"><li v-for="s in result.sources" :key="s.index" :data-source="s.index" :data-role="s.role" :class="s.role"><span>{{s.label}}</span><b>{{s.role==='leaked'?'答案可达':s.role==='visible'?'可达':'不可达'}}</b></li></ul>
  <div class="branch-metrics" aria-live="polite"><div><span>原始输入可达数</span><strong data-value="sources">{{result.sourceCount}}</strong></div><div><span>违规答案可达数</span><strong data-value="forbidden">{{result.forbiddenCount}}</strong></div><div><span>前缀规则是否违规</span><strong data-value="invalid">{{peek?'是':'否'}}</strong></div></div>
  <p class="branch-condition" :class="{warning:peek}" data-value="path" aria-live="polite">{{path}}</p>
  <p class="branch-note">这是Lab143信息路径的缩略算例，将声音条件和文字／节奏分别压成一个前缀格。只检查路径是否允许，不计算注意力权重；不是MiniMax私有模型结构。初始声音输入已右移，当前答案在下一输入格中。</p>
  <button type="button" @click="reset">恢复前缀算例</button>
 </section>
</template>
<style scoped>
.prefix-toggle{display:flex;gap:.5rem;align-items:flex-start;font-size:.85rem;line-height:1.6}.prefix-toggle input{flex:none;margin-top:.3em}.prefix-legend{font-size:.75rem;color:var(--vp-c-text-2)}.prefix-matrix{display:table!important;width:100%;table-layout:fixed;border-collapse:separate;border-spacing:3px;overflow:visible!important;margin:.8rem 0!important;font-size:calc(var(--ev-table-unit) * 11.68)}.prefix-matrix th,.prefix-matrix td{padding:.28rem .05rem;text-align:center;border:0;border-radius:3px;background:var(--vp-c-bg);white-space:nowrap}.prefix-matrix th{font-weight:600}.prefix-matrix .allowed{background:var(--vp-c-brand-soft)}.prefix-matrix .unsafe{background:var(--vp-c-danger-soft);color:var(--vp-c-danger-1);text-decoration:underline}.prefix-matrix .selected th{outline:2px solid var(--vp-c-brand-1);outline-offset:-2px}.prefix-matrix .selected td{box-shadow:inset 0 -2px var(--vp-c-brand-1)}.prefix-sources-title{font-size:.85rem}.prefix-sources{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.5rem;list-style:none!important;padding:0!important}.prefix-sources li{margin:0!important;border:1px dashed var(--vp-c-divider);border-radius:6px;padding:.55rem;min-width:0;background:var(--vp-c-bg)}.prefix-sources span,.prefix-sources b{display:block;font-size:.75rem}.prefix-sources b{margin-top:.25rem;color:var(--vp-c-text-2)}.prefix-sources .visible{border-style:solid;background:var(--vp-c-brand-soft)}.prefix-sources .leaked{border:3px double var(--vp-c-danger-1);padding:calc(.55rem - 2px);background:var(--vp-c-danger-soft)}.prefix-sources .leaked b{color:var(--vp-c-danger-1)}.warning{border-color:var(--vp-c-danger-1)}@media(max-width:600px){.prefix-sources{grid-template-columns:repeat(2,minmax(0,1fr))}.prefix-matrix{font-size:calc(var(--ev-table-unit) * 10.88);border-spacing:2px}.prefix-matrix th,.prefix-matrix td{padding:.3rem 0}.prefix-legend{font-size:.75rem}}
</style>
