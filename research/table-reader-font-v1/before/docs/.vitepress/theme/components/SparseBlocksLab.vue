<script setup>
import {computed,ref,useId} from 'vue'
import {blockSelection} from '../utils/sparse-blocks.mjs'
const uid=useId(),blockSize=ref(2),topk=ref(2),query=ref(9),group=ref(0),allowFuture=ref(false)
const result=computed(()=>blockSelection({blockSize:blockSize.value,topk:topk.value,query:query.value,group:group.value,allowFuture:allowFuture.value}))
const reset=()=>{blockSize.value=2;topk.value=2;query.value=9;group.value=0;allowFuture.value=false}
const statement=computed(()=>allowFuture.value?(result.value.futureSlots?`错误选择让${result.value.futureSlots}个未来块占了名额。主分支后来再遮未来，也补不回被挤掉的远程块。`:'这个设置没有未来块抢占名额。可将位置移到9、每块2个token、预算2块观察反例。'):'先遮住未来，再对块取最大值。当前块占用一个名额；早期可见块不足预算时只选已有块。')
</script>
<template>
  <section class="branch-lab sparse-block-lab" data-sparse-blocks :aria-labelledby="uid+'-title'">
    <header><span>把访问范围画出来</span><small>12个原创分数 · 两个GQA组</small></header>
    <h3 :id="uid+'-title'">当前块也要占一个名额</h3>
    <div class="branch-actions" role="group" aria-label="选择GQA组"><button v-for="g in [0,1]" :key="g" type="button" :aria-pressed="group===g" @click="group=g">GQA组{{g+1}}</button></div>
    <div class="sb-options">
      <label :for="uid+'-size'">每块token数<select :id="uid+'-size'" v-model.number="blockSize" data-control="block-size"><option v-for="n in [2,3,4]" :key="n" :value="n">{{n}}个</option></select></label>
      <label :for="uid+'-topk'">总预算k<select :id="uid+'-topk'" v-model.number="topk" data-control="topk"><option v-for="n in [1,2,3]" :key="n" :value="n">{{n}}块（含当前块）</option></select></label>
      <label :for="uid+'-query'" class="sb-query">当前query位置 <b>{{query}}</b><input :id="uid+'-query'" v-model.number="query" data-control="query" type="range" min="0" max="11" step="1"></label>
    </div>
    <label class="sb-error" :for="uid+'-future'"><input :id="uid+'-future'" v-model="allowFuture" data-control="future" type="checkbox">显示错误做法：允许未来块参选</label>
    <div class="sb-legend"><span>实线底色：入选</span><span>虚线：尚不可见</span><span>箭头：当前query</span></div>
    <ol class="sb-board" aria-label="分块分数与选择结果">
      <li v-for="block in result.blocks" :key="block.id" :class="{chosen:block.selected,future:block.future,current:block.current}" :data-block="block.id" :data-selected="block.selected">
        <div class="sb-block-heading"><b>块{{block.id}}</b><span>{{block.current?'当前块':block.selected?(block.future?'错误入选':'远程入选'):block.future?'未来块':'未入选'}}</span></div>
        <div class="sb-tokens" :style="{gridTemplateColumns:`repeat(${blockSize},minmax(0,1fr))`}"><div v-for="token in block.tokens" :key="token.index" :class="{unseen:!token.visible}"><small>{{token.index===query?'↓ ':''}}位置{{token.index}}</small><b>{{token.visible?token.score:'×'}}</b><span v-if="!token.visible">原分{{token.score}}</span></div></div>
        <p>可见max：{{block.score===null?'无':block.score}}<span v-if="allowFuture"> · 未遮max：{{block.rawScore}}</span></p>
      </li>
    </ol>
    <div class="sb-metrics" aria-live="polite"><div><span>实际选中块</span><strong data-value="selected">{{result.selected.join('、')}}</strong></div><div><span>选中且可见的token</span><strong data-value="tokens">{{result.visibleTokens}}</strong></div><div><span>未来块占用名额</span><strong data-value="future">{{result.futureSlots}}</strong></div></div>
    <p class="sb-explanation" aria-live="polite">{{statement}}</p>
    <p class="sb-note">每组有自己的选择；同组头共享块集合。这里的分数是教学输入，不是模型实测。即使选中当前块，query之后的token仍须遮住。</p>
    <button type="button" @click="reset">恢复选块算例</button>
  </section>
</template>
<style scoped>
.sb-options{display:grid;grid-template-columns:1fr 1fr;gap:.8rem;margin:1rem 0}.sb-options label{display:flex;flex-direction:column;gap:.4rem;min-width:0;font-size:.9rem}.sb-options select{width:100%;padding:.5rem;border:1px solid var(--vp-c-divider);border-radius:6px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}.sb-query{grid-column:1/-1}.sb-query input{width:100%;accent-color:var(--vp-c-brand-1)}.sb-query b{font-variant-numeric:tabular-nums}.sb-error{display:flex;align-items:flex-start;gap:.5rem;font-size:.9rem;line-height:1.6}.sb-error input{flex:0 0 auto;margin-top:.35em;accent-color:var(--vp-c-brand-1)}.sb-legend{display:flex;gap:.4rem 1rem;flex-wrap:wrap;margin:1rem 0 .5rem;font-size:.75rem;color:var(--vp-c-text-2)}.sb-board{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.65rem;list-style:none!important;margin:0!important;padding:0!important}.sb-board>li{min-width:0;margin:0!important;padding:.65rem;border:1px solid var(--vp-c-divider);border-radius:8px;background:var(--vp-c-bg)}.sb-board>li.chosen{border:2px solid var(--vp-c-brand-1);padding:calc(.65rem - 1px);background:var(--vp-c-brand-soft)}.sb-board>li.future{border-style:dashed}.sb-block-heading{display:flex;justify-content:space-between;gap:.3rem;align-items:baseline}.sb-block-heading span{font-size:.68rem;color:var(--vp-c-text-2)}.sb-tokens{display:grid;gap:.25rem;margin-top:.6rem;text-align:center}.sb-tokens>div{min-width:0;border-top:2px solid var(--vp-c-divider);padding-top:.3rem}.sb-tokens small{display:block;font-size:.6rem;white-space:nowrap}.sb-tokens b{font-size:1.2rem;font-variant-numeric:tabular-nums}.sb-tokens span{display:block;font-size:.6rem}.sb-tokens .unseen{border-top-style:dashed;color:var(--vp-c-text-2)}.sb-board p{margin:.45rem 0 0!important;font-size:.68rem;overflow-wrap:anywhere}.sb-metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.7rem;margin:1rem 0}.sb-metrics>div{min-width:0;padding:.7rem;border-top:1px solid var(--vp-c-divider)}.sb-metrics span,.sb-metrics strong{display:block}.sb-metrics span{font-size:.8rem}.sb-metrics strong{font-size:1.5rem;font-variant-numeric:tabular-nums;margin-top:.3rem}.sb-note{font-size:.85rem;color:var(--vp-c-text-2)}.sb-explanation{font-size:.9rem}@media(max-width:700px){.sb-board{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:420px){.sb-options,.sb-board,.sb-metrics{grid-template-columns:1fr}.sb-block-heading span{font-size:.75rem}.sb-tokens small,.sb-tokens span{font-size:.7rem}.sb-board p{font-size:.75rem}}
</style>
