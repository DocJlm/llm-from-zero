<script setup>
import { computed, ref, useId, watch } from 'vue'
import { ledgerState } from '../utils/mistral-general.mjs'
const uid=useId(),order=ref('revision'),cancelled=ref([5]),count=ref(4)
const full=computed(()=>ledgerState(order.value,cancelled.value))
const state=computed(()=>ledgerState(order.value,cancelled.value,count.value))
watch([order,cancelled],()=>{count.value=full.value.events.length},{flush:'sync'})
const value=x=>x===null?'UNKNOWN':`V${x}`,reference=x=>x===null?'NONE':`R${x}`
function reset(){order.value='revision';cancelled.value=[5];count.value=4}
</script>
<template>
  <section class="mg-lab" data-revision-ledger :aria-labelledby="uid+'-title'">
    <header>01 / 修订台账<span>三修订手算例；下载语料每实体有四修订</span></header>
    <h3 :id="uid+'-title'">同样答 V6，引用还可能错</h3>
    <div class="mg-controls">
      <label :for="uid+'-order'">记录到达顺序<select :id="uid+'-order'" v-model="order" data-ledger-order><option value="revision">R1 → R3 → R5</option><option value="late-low">R5 → R3 → R1，旧版晚到</option></select></label>
      <fieldset><legend>读完 SET 后，再追加这些撤销</legend><div class="mg-checks"><label v-for="r in [1,3,5]" :key="r"><input v-model="cancelled" type="checkbox" :value="r" :data-ledger-cancel="r" />撤销 R{{r}}</label></div></fieldset>
    </div>
    <label class="mg-step" :for="uid+'-step'">已读事件：{{count}} / {{full.events.length}}<input :key="full.events.length" :id="uid+'-step'" v-model.number="count" data-ledger-step type="range" min="0" :max="full.events.length" step="1" /></label>
    <ol class="mg-events" aria-label="完整事件顺序，已读部分有文字标记"><li v-for="(e,i) in full.events" :key="i" :class="{'mg-seen':i<count}"><span>{{i<count?'已读':'未读'}}</span><code>{{e.type}} E0 R{{e.revision}}<template v-if="e.type==='SET'"> V{{e.value}}</template></code></li></ol>
    <div class="mg-answer" role="status" aria-live="polite"><span>按当前已读事件求解</span><b data-ledger-answer>{{value(state.correct.value)}} · 引用 {{reference(state.correct.revision)}}</b><p>{{state.correct.value===null?'当前没有未撤销的 SET。':'先排除已撤销记录，再选修订号最大的一条。'}}</p></div>
    <p class="mg-note">{{state.complete?'完整读完后，改变到达顺序不会改变这组记录的真值。':'现在只看前缀；不同顺序在中途可能出现不同答案。只有读完同一组事件后才比较顺序不变性。'}}</p>
    <div class="mg-scroll" role="region" tabindex="0" aria-label="三个错误规则的输出，窄屏可横向滚动"><table><caption>对照规则必须同时检查值与引用</caption><thead><tr><th scope="col">规则</th><th scope="col">输出</th><th scope="col">检查</th></tr></thead><tbody><tr v-for="r in state.rules" :key="r.id" :data-ledger-rule="r.id"><th scope="row">{{r.name}}</th><td class="mg-answer-tokens">{{value(r.value)}} / {{reference(r.revision)}}</td><td>{{r.exact?'本例碰巧完整正确':r.valueCorrect?'值对，引用错':'值和完整答案不符'}}<strong v-if="!r.valid">；UNKNOWN 与引用搭配非法</strong></td></tr></tbody></table></div>
    <p class="mg-note">“正确值，最后引用”借助求解器拿到正确值，是诊断用消融。这里没有神经模型，也不能用一个例子的成功代表整份语料的正确率。</p>
    <button type="button" data-ledger-reset @click="reset">恢复默认记录</button>
  </section>
</template>
<style scoped src="./mistral-general-lab.css"></style>
