<script setup>
import {ref,computed,useId} from 'vue'
import {ruleRevision,EVENTS,MODES} from '../utils/rule-drafts.mjs'
const uid=useId(),cut=ref(4),x=ref(3),key=ref('F'),scope=ref('D0'),mode=ref('brief')
const r=computed(()=>ruleRevision({cut:cut.value,x:x.value,key:key.value,scope:scope.value,mode:mode.value}))
const status={future:'还没发生',revoke:'撤销记录',revoked:'已经撤销',active:'当前生效',shadowed:'被后续覆盖'}
function reset(){cut.value=4;x.value=3;key.value='F';scope.value='D0';mode.value='brief'}
</script>
<template>
 <section class="branch-lab rule-revision" data-rule-revision :aria-labelledby="uid+'-title'">
  <header><span>01 / 沿记录找有效规则</span><small>手算规则 · 不运行模型</small></header>
  <h3 :id="uid+'-title'">撤销一次更正，会回到哪条规则？</h3>
  <p>两份命名空间D0、D1各有F、G。选定历史位置，再用当时仍有效的规则算输入x；没有规则时显示NA。</p>
  <div class="branch-controls">
   <label :for="uid+'-cut'">读到哪条记录<select :id="uid+'-cut'" v-model.number="cut" data-control="cut"><option v-for="n in 6" :key="n" :value="n">第 {{n}} 条之后</option></select></label>
   <label :for="uid+'-scope'">查哪份规则<select :id="uid+'-scope'" v-model="scope" data-control="scope"><option value="D0">D0</option><option value="D1">D1</option><option value="pair">并排查 D0、D1</option></select></label>
   <label :for="uid+'-key'">规则名<select :id="uid+'-key'" v-model="key" data-control="key"><option>F</option><option>G</option></select></label>
   <label :for="uid+'-x'">输入 x<select :id="uid+'-x'" v-model.number="x" data-control="x"><option :value="-2">−2</option><option :value="0">0</option><option :value="3">3</option></select></label>
   <label :for="uid+'-mode'">答案附带什么<select :id="uid+'-mode'" v-model="mode" data-control="mode"><option v-for="(label,k) in MODES" :key="k" :value="k">{{label}}</option></select></label>
  </div>
  <ol class="rule-events" aria-label="六条规则记录"><li v-for="(event,i) in EVENTS" :key="event.id" :class="r.events[i].status"><span>{{event.text}}</span><small>{{status[r.events[i].status]}}</small></li></ol>
  <div class="rule-result" aria-live="polite">
   <div v-for="row in r.rows" :key="row.key" class="rule-value"><span>{{row.key}}</span><strong>{{row.value===null?'NA':row.value}}</strong><small>{{row.event===null?'这个位置没有有效规则':`采用 e${row.event}：${row.a} × ${x} + (${row.b})`}}</small></div>
   <p data-value="answer">答案：<b>{{r.answer}}</b></p>
   <p data-value="certificate">证书：<code>{{r.certificate||'（空）'}}</code></p>
  </div>
  <p class="branch-note">到第4条时，e3被撤销，D0.F重新采用e1；D1.F保持e2。到第6条，e1也被撤销，D0.F变成未知。证书列公开可复算的事件编号，不代表内部思维；NA也不等于0。</p>
  <details><summary>查看结构词元与长度</summary><p>结构顺序为 CERT → 证书 → ANSWER → 答案 → EOS。内容按UTF-8字节编码，空证书仍保留结构边界。</p><code class="rule-ids" data-value="tokens">{{r.tokens.join(', ')}}</code><p>共 {{r.tokens.length}} 个输出词元。</p></details>
  <div class="branch-actions"><button type="button" @click="reset">回到撤销更正的例子</button></div>
 </section>
</template>
<style scoped>
.rule-revision{--rule-ink:#225c54;border-top:3px solid var(--rule-ink)}.dark .rule-revision{--rule-ink:#9fd5c5}.rule-events{list-style:none!important;padding:0!important;margin:1rem 0!important;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.4rem}.rule-events li{margin:0!important;padding:.65rem;border:1px solid var(--vp-c-divider);min-width:0;overflow-wrap:anywhere;background:var(--vp-c-bg)}.rule-events span,.rule-events small{display:block}.rule-events span{font-size:.83rem;font-variant-numeric:tabular-nums}.rule-events small{font-size:.72rem;color:var(--vp-c-text-2)}.rule-events .active{border-left:3px solid var(--rule-ink)}.rule-events .revoked span{text-decoration:line-through}.rule-events .future{border-style:dashed}.rule-result{padding:.8rem;border-top:1px solid var(--rule-ink);background:var(--vp-c-bg);overflow-wrap:anywhere}.rule-value{display:grid;grid-template-columns:1fr auto;gap:.1rem 1rem}.rule-value strong{font-size:1.6rem;color:var(--rule-ink);font-variant-numeric:tabular-nums}.rule-value small{grid-column:1/-1;color:var(--vp-c-text-2);font-size:.8rem}.rule-result p{font-size:.85rem;margin:.4rem 0!important}.rule-result code,.rule-ids{white-space:normal;overflow-wrap:anywhere}.rule-ids{display:block;font-size:.72rem}.rule-revision details{font-size:.82rem}@media(max-width:480px){.rule-events{grid-template-columns:1fr}}
</style>
