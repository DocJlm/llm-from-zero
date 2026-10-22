<script setup>
import {computed,ref,useId} from 'vue'
import {scalarPresets,scalarTrace} from '../utils/minimax01.mjs'
const uid=useId(),preset=ref('hand'),decay=ref(.5),block=ref(2),step=ref(3),showWrong=ref(false)
const rows=computed(()=>scalarTrace(preset.value,decay.value,block.value)),selected=computed(()=>rows.value[Math.min(step.value,rows.value.length)-1])
const n=x=>Number(x.toFixed(6)).toString()
function choose(id){preset.value=id;step.value=Math.min(3,scalarPresets[id].q.length)}
function reset(){choose('hand');decay.value=.5;block.value=2;showWrong.value=false}
</script>
<template>
  <section class="branch-lab lightning-workbench" data-lightning-state :aria-labelledby="uid+'-title'">
    <header><span>线性状态工作台</span><small>先读旧块，再合并当前块</small></header>
    <h3 :id="uid+'-title'">这一词的输出，来自哪两部分？</h3>
    <div class="branch-actions" role="group" aria-label="选择算术例子"><button v-for="(p,id) in scalarPresets" :key="id" type="button" :aria-pressed="preset===id" @click="choose(id)">{{p.label}}</button></div>
    <div class="branch-controls">
      <label :for="uid+'-decay'">旧状态保留比例r<select :id="uid+'-decay'" v-model.number="decay" data-control="decay"><option v-for="r in [0,.25,.5,.75,1]" :key="r" :value="r">{{r}}</option></select></label>
      <label :for="uid+'-block'">每块词数<select :id="uid+'-block'" v-model.number="block" data-control="block"><option v-for="b in [1,2,3,4]" :key="b" :value="b">{{b}}词</option></select></label>
      <label :for="uid+'-step'">正在观察的位置<select :id="uid+'-step'" v-model.number="step" data-control="step"><option v-for="r in rows" :key="r.position" :value="r.position">第{{r.position}}词</option></select></label>
      <label class="branch-check"><input v-model="showWrong" type="checkbox">比较错误顺序：先更新整块，再读旧块</label>
    </div>
    <div class="branch-scroll" tabindex="0" role="region" aria-label="逐词输入、状态和输出，可横向滚动"><table><caption>状态先乘r，再加k×v；输出为q×状态。高亮的是当前观察位置。</caption><thead><tr><th scope="col">位置</th><th scope="col">查询q</th><th scope="col">键k</th><th scope="col">值v</th><th scope="col">新状态</th><th scope="col">输出</th></tr></thead><tbody><tr v-for="r in rows" :key="r.position" :class="{'observed-row':r.position===selected.position}"><th scope="row">{{r.position}}</th><td>{{r.q}}</td><td>{{r.k}}</td><td>{{r.v}}</td><td>{{n(r.state)}}</td><td>{{n(r.output)}}</td></tr></tbody></table></div>
    <p>当前块覆盖第{{selected.blockStart}}—{{selected.blockEnd}}词。块开始前的状态为 <b data-value="carry">{{n(selected.carry)}}</b>，不是当前块结束后的状态。</p>
    <div class="state-sum" aria-live="polite"><div><span>旧块贡献</span><strong data-value="previous">{{n(selected.previous)}}</strong></div><b aria-hidden="true">＋</b><div><span>块内因果贡献</span><strong data-value="within">{{n(selected.within)}}</strong></div><b aria-hidden="true">＝</b><div><span>当前输出</span><strong data-value="output">{{n(selected.output)}}</strong></div></div>
    <p class="branch-condition">新状态 <b data-value="state">{{n(selected.state)}}</b> × 当前查询{{selected.q}}，得到同一个输出。换块长不会改变这里的数学结果。</p>
    <p v-if="showWrong" class="wrong-order" aria-live="polite">错误顺序会得到 <b data-value="wrong">{{n(selected.premature)}}</b>。{{Math.abs(selected.premature-selected.output)<1e-9?'这组数字碰巧相同，不能证明更新顺序正确。':'它把已并入当前块的状态再次当作旧状态，重复计入了贡献。'}}</p>
    <p class="branch-note">这是单头、单维原创算术，不含softmax、学习到的投影或训练。r=0只是观察“完全不保留旧状态”的边界；实验包的精确分数主检查使用0&lt;r≤1。</p>
    <button type="button" @click="reset">恢复三步手算</button>
  </section>
</template>
<style scoped>
.state-sum>div{align-self:stretch;display:flex;flex-direction:column;justify-content:center}
.observed-row{outline:2px solid var(--vp-c-brand-1);outline-offset:-2px}.state-sum{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr) auto minmax(0,1fr);gap:.4rem;align-items:center;margin:1.2rem 0}.state-sum>div{min-width:0;padding:.8rem .3rem;text-align:center;background:var(--vp-c-bg);border-bottom:3px solid var(--vp-c-brand-1);border-radius:6px}.state-sum span{display:block;font-size:.75rem;color:var(--vp-c-text-2)}.state-sum strong{display:block;font-size:1.5rem;line-height:1.8;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.wrong-order{padding:.8rem;border:1px dashed var(--vp-c-text-2);border-radius:8px}.state-sum>b{font-size:1.2rem}@media(max-width:400px){.state-sum{gap:.2rem}.state-sum strong{font-size:1.05rem}.state-sum span{font-size:.68rem}.state-sum>b{font-size:1rem}}
</style>
