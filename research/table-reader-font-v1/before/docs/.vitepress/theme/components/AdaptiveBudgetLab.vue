<script setup>
import {ref,computed,watch,useId} from 'vue'
import {budgetFixture,budgetResult,MODES,CASES,PHASES,tokenLabel} from '../utils/state-budget.mjs'
const uid=useId(),mode=ref('auto'),choice=ref('short'),scenario=ref('right'),policy=ref('equal'),maxNew=ref(160)
const inputs=computed(()=>({mode:mode.value,choice:choice.value,scenario:scenario.value,policy:policy.value,maxNew:maxNew.value}))
const fixture=computed(()=>budgetFixture(inputs.value)),count=ref(fixture.value.visible.length)
watch(inputs,()=>{count.value=fixture.value.visible.length})
const result=computed(()=>budgetResult(inputs.value,Math.min(count.value,fixture.value.visible.length)))
const reset=()=>{mode.value='auto';choice.value='short';scenario.value='right';policy.value='equal';maxNew.value=160;count.value=budgetFixture().visible.length}
</script>
<template>
 <section class="branch-lab adaptive-budget" data-adaptive-budget :aria-labelledby="uid+'-title'">
  <header><span>02 / 选择、输出、独立评分</span><small>受控片段 · 不生成新答案</small></header>
  <h3 :id="uid+'-title'">选了 short，就已经答对了吗？</h3>
  <div class="branch-controls">
   <label :for="uid+'-mode'">请求模式<select :id="uid+'-mode'" v-model="mode" data-control="mode"><option v-for="(label,key) in MODES" :key="key" :value="key">{{label}}</option></select></label>
   <label :for="uid+'-choice'">自主片段中的选择<select :id="uid+'-choice'" v-model="choice" :disabled="mode!=='auto'" data-control="choice"><option value="short">SHORT</option><option value="trace">TRACE</option></select></label>
   <label :for="uid+'-case'">片段内容<select :id="uid+'-case'" v-model="scenario" data-control="scenario"><option v-for="(label,key) in CASES" :key="key" :value="key">{{label}}</option></select></label>
   <label :for="uid+'-policy'">预算规则<select :id="uid+'-policy'" v-model="policy" data-control="policy"><option value="equal">各模式用相同上限</option><option value="split">short再限制到最多32</option></select></label>
   <label :for="uid+'-max'">公共输出上限<select :id="uid+'-max'" v-model.number="maxNew" data-control="maxNew"><option :value="8">8 词元</option><option :value="16">16 词元</option><option :value="32">32 词元</option><option :value="160">160 词元</option></select></label>
  </div>
  <div class="budget-question"><b>同一道账本题，答案是11</b><p>D0从A=1、B=2开始；A增加3，再从A转2给B，最后把B更正为9。于是A=2、B=9，合计11。D1是另一份账本，仍属于同一道题。</p><small>{{mode==='auto'?'模式由输出的第一个结构词元给出，也计入输出预算。':'强制模式标记属于输入，不计入新输出词元。'}} 前缀共 {{fixture.prefixTokens}} 词元。</small></div>
  <label class="budget-scrubber" :for="uid+'-count'">送入解析器的新输出：<b data-value="consumed">{{result.usedTokens}} / {{fixture.visible.length}}</b><input :id="uid+'-count'" v-model.number="count" type="range" min="0" :max="fixture.visible.length" data-control="count" /></label>
  <ol class="budget-tokens" aria-label="输出片段，深色表示已经送入"><li v-for="(id,i) in fixture.visible" :key="i" :class="{fed:i<result.usedTokens,marker:id<11}" :aria-label="(i+1)+'号词元 '+tokenLabel(id)+(i<result.usedTokens?' 已送入':' 未送入')"><span>{{tokenLabel(id)}}</span></li></ol>
  <div class="budget-readout" aria-live="polite">
   <div><span>本次有效上限</span><strong data-value="cap">{{fixture.cap}}</strong><small>{{fixture.budgetCut?'上限截断了片段，不能自动补上答案或EOS。':'上限是最多可用，不会自动填满剩余预算。'}}</small></div>
   <div><span>实际识别的模式</span><strong data-value="selected">{{result.parsed.mode||'尚未识别'}}</strong><small data-value="phase">{{PHASES[result.parsed.phase]}}</small></div>
  </div>
  <div class="budget-verdict" aria-live="polite"><b data-value="verdict">{{result.parsed.result.parseable?(result.correct?'协议闭合，答案正确：11':'协议闭合，答案错误：'+result.parsed.result.answer):'尚不是一个可接受的答案'}}</b><p data-value="reason">{{result.parsed.result.error||'parseable'}}</p><p>分母保持 <strong>1 个请求</strong>，正确 <strong data-value="correct">{{Number(result.correct)}}</strong>。演算证书：<strong data-value="certificate">{{result.certificateValid===null?'不适用':result.certificateValid?'正确':'未通过'}}</strong>。</p></div>
  <p class="branch-note">拖动到“答案结束、EOS尚未到达”的位置再看结果。当前片段按独立账本解释器核对；错误协议、错误答案、错误证书分开记录。这里的正确片段不是模型成绩：Lab147真实短运行的18请求均未解析成功。</p>
  <div class="branch-actions"><button type="button" @click="reset">恢复完整正确的自主短答片段</button></div>
 </section>
</template>
<style scoped>
.adaptive-budget{--budget-ink:#795025;border-top:3px solid var(--budget-ink)}.dark .adaptive-budget{--budget-ink:#e8bf88}.budget-question{background:var(--vp-c-bg);padding:.8rem;border-left:3px solid var(--budget-ink);font-size:.82rem}.budget-question p{margin:.5rem 0}.budget-question small{font-size:.76rem;color:var(--vp-c-text-2);line-height:1.9}.budget-scrubber{display:block;margin:1rem 0;font-size:.85rem}.budget-scrubber input{display:block;width:100%;height:32px;accent-color:var(--budget-ink);margin-top:.5rem}.budget-tokens{display:flex;flex-wrap:wrap;gap:.28rem;list-style:none!important;padding:0!important;margin:1rem 0!important}.budget-tokens li{margin:0!important;min-width:1.4rem;max-width:100%;padding:.25rem .38rem;border:1px dashed var(--vp-c-divider);color:var(--vp-c-text-2);font: .7rem/1.7 var(--vp-font-family-mono);overflow-wrap:anywhere}.budget-tokens li.fed{border-style:solid;border-color:var(--budget-ink);background:var(--vp-c-bg);color:var(--vp-c-text-1)}.budget-tokens li.marker{border-radius:.25rem}.budget-readout{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.7rem}.budget-readout>div{border:1px solid var(--vp-c-divider);min-width:0;padding:.8rem;background:var(--vp-c-bg);overflow-wrap:anywhere}.budget-readout span,.budget-readout small{display:block;font-size:.78rem;line-height:1.8}.budget-readout strong{display:block;font-size:1.3rem;line-height:1.9;color:var(--budget-ink);font-variant-numeric:tabular-nums}.budget-verdict{padding-top:.9rem;overflow-wrap:anywhere}.budget-verdict>b{font-size:.92rem;color:var(--budget-ink)}.budget-verdict p{font-size:.8rem;margin:.45rem 0;line-height:1.8}.budget-verdict [data-value=reason]{font: .75rem/1.8 var(--vp-font-family-mono)}@media(max-width:480px){.budget-readout{grid-template-columns:1fr}}
</style>
