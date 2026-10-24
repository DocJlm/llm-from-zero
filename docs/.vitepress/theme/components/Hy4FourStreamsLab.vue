<script setup>
import {ref,computed,useId} from 'vue'
import {fourStreams} from '../utils/hy4-paths.mjs'
const uid=useId(),input=ref('split'),pre=ref('initial'),post=ref(0),scale=ref(.01),f=n=>n.toFixed(5)
const r=computed(()=>fourStreams({input:input.value,pre:pre.value,post:post.value,scale:scale.value}))
function reset(){input.value='split';pre.value='initial';post.value=0;scale.value=.01}
</script>
<template>
 <section class="branch-lab hy4-streams" data-hy4-streams :aria-labelledby="uid+'-title'">
  <header><span>02 / 四路笔记</span><small>原创标量例子 · 展示算式</small></header>
  <h3 :id="uid+'-title'">读入总和一定是1吗？</h3>
  <p>每路只留一个数，观察sigmoid门、加权读入和恒等旁路。这里采用指定小矩阵，子层为RMS归一化后乘0.5；数值不是模型隐藏状态。</p>
  <div class="branch-controls">
   <label :for="uid+'-input'">四路原值<select :id="uid+'-input'" v-model="input" data-control="input"><option value="split">1，−0.5，2，0.5</option><option value="same">1，1，1，1</option><option value="zero">0，0，0，0</option></select></label>
   <label :for="uid+'-pre'">读门偏置<select :id="uid+'-pre'" v-model="pre" data-control="pre"><option value="initial">−log3，接近初始值</option><option value="zero">0</option><option value="open">2</option></select></label>
   <label :for="uid+'-post'">写门偏置<select :id="uid+'-post'" v-model.number="post" data-control="post"><option v-for="n in [-2,0,2]" :key="n" :value="n">{{n}}</option></select></label>
   <label :for="uid+'-scale'">输入对门的影响<select :id="uid+'-scale'" v-model.number="scale" data-control="scale"><option :value=".01">0.01，初始scale</option><option :value="1">1，放大对比</option></select></label>
  </div>
  <div class="hy4-stream-summary" aria-live="polite"><span>四个读门系数之和</span><strong data-value="sum">{{f(r.readSum)}}</strong><small>sigmoid分别算，不再除以系数总和。</small></div>
  <div class="hy4-stream-cards"><article v-for="(x,m) in r.x" :key="m" :data-stream="m"><h4>第 {{m+1}} 路</h4><dl><dt>原值</dt><dd>{{f(x)}}</dd><dt>读门 a</dt><dd data-value="read">{{f(r.read[m])}}</dd><dt>写门 β</dt><dd data-value="write">{{f(r.write[m])}}</dd><dt>新值 = 原值 + β × 更新</dt><dd data-value="after">{{f(r.after[m])}}</dd></dl></article></div>
  <div class="hy4-stream-flow"><p>① 加权读入 z = <b data-value="z">{{f(r.z)}}</b></p><p>② RMS归一化，再乘0.5，更新 = <b data-value="update">{{f(r.update)}}</b></p><p>③ 加回每路原值，再用动态head汇合 = <b data-value="head">{{f(r.output)}}</b></p></div>
  <p class="branch-note">恒等的是保留原值的旁路。写门不必相等，最终head也不是简单平均。把读门偏置改成0或2，直接看总和如何超过1。</p>
  <details><summary>查看这个例子的完整计算约定</summary><p>四路的逆RMS用 mean(x²)+10⁻⁶。pre与post的线性混合分别乘scale后加对应偏置；a=σ(·)+10⁻⁶，β=2σ(·)+10⁻⁶。写回前的标量z也用平方加10⁻⁶作RMS归一化。head使用新四路的逆RMS与另一个指定矩阵，偏置−log3，输出是加权和。</p><p>当前head门：{{r.head.map(f).join(' / ')}}。演示用浏览器数值计算；实际源的FP32门与残差约定仍须由模型实现保证。所有指定矩阵可从实验页的交互计算源码下载核对。</p></details>
  <div class="branch-actions"><button type="button" @click="reset">回到四路初始门的例子</button></div>
 </section>
</template>
<style scoped>
.hy4-streams{--ink:#916124;border-top:3px solid var(--ink)}.dark .hy4-streams{--ink:#e7bd78}.hy4-stream-summary{display:grid;grid-template-columns:1fr auto;align-items:baseline;gap:.4rem;padding:.9rem 0;border-block:1px solid var(--ink);margin:1rem 0}.hy4-stream-summary>span{font-size:.9rem}.hy4-stream-summary strong{font-size:1.5rem;font-variant-numeric:tabular-nums;color:var(--ink)}.hy4-stream-summary small{grid-column:1/-1;font-size:.8rem;color:var(--vp-c-text-2)}.hy4-stream-cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.6rem}.hy4-stream-cards article{padding:.7rem;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);min-width:0;overflow-wrap:anywhere}.hy4-stream-cards h4{margin:0 0 .4rem!important;color:var(--ink)}.hy4-stream-cards dl{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.3rem .5rem;margin:0;font-size:.8rem}.hy4-stream-cards dt{min-width:0}.hy4-stream-cards dd{margin:0;font-variant-numeric:tabular-nums}.hy4-stream-flow{margin:1rem 0;padding:.7rem;border-left:3px solid var(--ink);background:var(--vp-c-bg);overflow-wrap:anywhere}.hy4-stream-flow p{margin:.4rem 0!important;font-size:.85rem}.hy4-stream-flow b{font-variant-numeric:tabular-nums}.hy4-streams details{font-size:.8rem;overflow-wrap:anywhere}@media(max-width:480px){.hy4-stream-cards{grid-template-columns:1fr}.hy4-stream-summary{grid-template-columns:1fr}.hy4-stream-summary small{grid-column:1}}
</style>
