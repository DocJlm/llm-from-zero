<script setup>
import { computed, ref, useId } from 'vue'
import { materialMix } from '../utils/star-surface.mjs'
const uid=useId(), weight=ref(75), mode=ref('separate')
const value=computed(()=>materialMix(weight.value,mode.value))
const f=n=>n.toFixed(3)
const interpretations={separate:'两路读取不同的值，位置权重相同，输出仍然不同。',copied:'把底色路的最终数值直接复制给粗糙度，改变了这个手算定义。',constant:'固定输出对任何权重都一样，却没有正确读取指定内容。'}
</script>
<template>
 <section class="branch-lab shared-material" data-shared-material :aria-labelledby="uid+'-title'">
  <header><span>02 / 共用位置，各读内容</span><small>两位置手算 · 非模型推理</small></header>
  <h3 :id="uid+'-title'">看同样的地方，不必读出同样的数</h3>
  <p>把参考简化成两个位置。底色路的数值是0.8、0.2，粗糙度路是0.1、0.9。拖动权重，看看同一份位置分配如何产生不同结果。</p>
  <div class="branch-controls"><label :for="uid+'-weight'">位置一的权重：{{weight}}%<input :id="uid+'-weight'" v-model.number="weight" type="range" min="0" max="100" step="1" data-control="material-weight"></label><label :for="uid+'-mode'">怎样使用读到的内容<select :id="uid+'-mode'" v-model="mode" data-control="material-mode"><option value="separate">各路读取自己的值</option><option value="copied">把底色结果复制给另一路</option><option value="constant">两路都固定输出0.5</option></select></label></div>
  <div class="weight-strip" role="img" :aria-label="`位置一权重${weight}%，位置二权重${100-weight}%`"><i :style="{width:weight+'%'}"></i><i :style="{width:(100-weight)+'%'}"></i></div>
  <div class="weight-legend"><span>位置一 {{weight}}%</span><span>位置二 {{100-weight}}%</span></div>
  <div class="material-rows" aria-live="polite">
   <div v-for="(label,i) in ['底色的一项分量','粗糙度示意量']" :key="label"><b>{{label}}</b><p><span>按各自的值加权</span><strong :data-expected="i">{{f(value.expected[i])}}</strong></p><p><span>当前做法输出</span><strong :data-observed="i">{{f(value.observed[i])}}</strong></p><svg viewBox="0 0 300 32" role="img" :aria-label="`${label}：目标${f(value.expected[i])}，当前${f(value.observed[i])}`"><rect width="300" height="8" y="3" class="track"/><rect :width="300*value.expected[i]" height="8" y="3" class="expected"/><rect width="300" height="8" y="21" class="track"/><rect :width="300*value.observed[i]" height="8" y="21" class="observed"/></svg></div>
  </div>
  <p class="branch-condition" data-value="material-explanation">{{interpretations[mode]}}</p>
  <p class="branch-note">这是一维加权算例，权重由你指定。真实网络还包含QK计算、softmax、多头排列和后续变换；潜特征也不直接等于粗糙度。这里不能证明两段实际注意力代码等价，更没有测量预训练模型画质。</p>
  <button @click="weight=75;mode='separate'">回到75%与25%</button>
 </section>
</template>
<style scoped>
.shared-material{--read:#246a78;--observe:#a35430;border-top:3px solid var(--read)}.dark .shared-material{--read:#8dd2df;--observe:#edb48f}.weight-strip{height:18px;display:flex;border-radius:4px;overflow:hidden;margin-top:1.2rem}.weight-strip i:first-child{background:var(--read)}.weight-strip i:last-child{background:var(--observe)}.weight-legend{display:flex;justify-content:space-between;gap:.5rem;flex-wrap:wrap;font-size:.8rem;margin:.4rem 0 1.2rem}.material-rows{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}.material-rows>div{min-width:0;border-top:1px solid var(--vp-c-divider);padding:.7rem 0}.material-rows b{font-size:.9rem}.material-rows p{display:flex;justify-content:space-between;flex-wrap:wrap;gap:.4rem;font-size:.8rem;margin:.5rem 0}.material-rows strong{font-variant-numeric:tabular-nums}.material-rows svg{width:100%;display:block;margin:.8rem 0}.track{fill:var(--vp-c-divider)}.expected{fill:var(--read)}.observed{fill:var(--observe)}@media(max-width:600px){.material-rows{grid-template-columns:1fr}}
</style>
