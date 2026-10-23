<script setup>
import {ref,computed,useId,watch} from 'vue'
import {CASES,PHASES,protocolExample,parseProtocol,tokenLabel} from '../utils/mode-boundaries.mjs'
const uid=useId(),mode=ref('fast'),prefill=ref('fast-empty'),scenario=ref('valid'),count=ref(4)
const example=computed(()=>protocolExample({mode:mode.value,prefill:prefill.value,scenario:scenario.value}))
watch(example,e=>{count.value=e.generated.length},{flush:'sync'})
const parsed=computed(()=>parseProtocol(example.value.generated.slice(0,count.value),mode.value,example.value.trusted))
const correct=computed(()=>parsed.value.result.parseable&&parsed.value.result.answer===example.value.expected)
const reset=()=>{mode.value='fast';prefill.value='fast-empty';scenario.value='valid';count.value=example.value.generated.length}
</script>
<template>
 <section class="branch-lab mode-boundary" data-mode-boundary :aria-labelledby="uid+'-title'">
  <header><span>02 / 输入与输出分开</span><small>受控夹具 · 不是模型生成</small></header>
  <h3 :id="uid+'-title'">题目里的 999，为什么不能拿来评分？</h3>
  <div class="branch-controls">
   <label :for="uid+'-mode'">输出模式<select :id="uid+'-mode'" v-model="mode" data-control="mode"><option value="fast">fast：空演算块</option><option value="trace">trace：附演算记录</option></select></label>
   <label :for="uid+'-prefill'">可信预填<select :id="uid+'-prefill'" v-model="prefill" data-control="prefill"><option value="fast-empty">fast 预填空演算块</option><option value="none">不预填</option></select></label>
   <label class="mode-wide" :for="uid+'-case'">输出夹具<select :id="uid+'-case'" v-model="scenario" data-control="scenario"><option v-for="(name,key) in CASES" :key="key" :value="key">{{name}}</option></select></label>
  </div>
  <div class="mode-input"><b>用户题面：普通文字字节</b><p>{{example.prompt}}</p><small>2 + 7 的答案是9。题面中的标记仍然是文字，不是结构ID，也不进入答案解析器。</small></div>
  <div class="mode-prefix"><b>程序预填：{{example.trusted.length}} 个结构词元</b><p>{{example.trusted.length?'THINK_OPEN → THINK_CLOSE':'无；trace模式不会套用fast的预填。'}}</p></div>
  <label class="mode-scrubber" :for="uid+'-count'">送入解析器的新输出：<b data-value="consumed">{{count}} / {{example.generated.length}}</b><input :id="uid+'-count'" v-model.number="count" type="range" min="0" :max="example.generated.length" :disabled="!example.generated.length" data-control="count" /></label>
  <ol class="mode-tokens" aria-label="新输出词元，深色表示已经送入"><li v-for="(id,i) in example.generated" :key="i" :class="{fed:i<count,marker:id<11}" :aria-label="(i+1)+'号词元 '+tokenLabel(id)+(i<count?' 已送入':' 未送入')"><span>{{tokenLabel(id)}}</span><small>{{id}}</small></li></ol>
  <div class="mode-result" aria-live="polite"><b data-value="phase">{{PHASES[parsed.phase]}}</b><p data-value="verdict">{{parsed.result.parseable?(correct?'格式闭合，答案正确：9':'格式闭合，答案错误：'+parsed.result.answer):'尚不能算一个有效答案'}}</p><code data-value="reason">{{parsed.result.error||'parseable'}}</code><p>分母保持 <strong>1 个请求</strong>；当前正确 <strong data-value="correct">{{correct?1:0}}</strong>。{{parsed.result.parseable&&mode==='trace'?'演算记录还要单独核对：'+(parsed.result.certificate===example.certificate?'与此题执行记录一致。':'不一致。'):'语法完整与答案正确是两项检查。'}}</p></div>
  <p class="branch-note">拖动到答案结束但没有EOS的位置，再看状态。可信预填算输入，不计入生成词元数；即使已有错误，也保留后续原始词元。此例的字符显示是ASCII便于逐个查看，Lab146字节编码另有Unicode与坏UTF-8检查。</p>
  <div class="branch-actions"><button type="button" @click="reset">恢复完整正确的 fast 夹具</button></div>
 </section>
</template>
<style scoped>
.mode-boundary{--mode-ink:#795025;border-top:3px solid var(--mode-ink)}.dark .mode-boundary{--mode-ink:#e8bf88}.mode-wide{grid-column:1/-1}.mode-input,.mode-prefix{border-left:3px solid var(--vp-c-divider);padding:.55rem .8rem;margin:.8rem 0;background:var(--vp-c-bg);overflow-wrap:anywhere}.mode-input b,.mode-prefix b{font-size:.8rem}.mode-input p,.mode-prefix p{font-family:var(--vp-font-family-mono);font-size:.8rem;line-height:1.8;margin:.4rem 0}.mode-input small{font-size:.75rem;color:var(--vp-c-text-2)}.mode-prefix{border-left-color:var(--mode-ink)}.mode-scrubber{display:block;font-size:.85rem;margin:1rem 0}.mode-scrubber input{display:block;width:100%;height:32px;accent-color:var(--mode-ink);margin-top:.5rem}.mode-tokens{display:flex;flex-wrap:wrap;gap:.3rem;list-style:none!important;padding:0!important;margin:1rem 0!important;min-height:2.5rem}.mode-tokens li{margin:0!important;border:1px dashed var(--vp-c-divider);padding:.25rem .4rem;text-align:center;min-width:1.6rem;max-width:100%;color:var(--vp-c-text-2);overflow-wrap:anywhere}.mode-tokens li.fed{border-style:solid;border-color:var(--mode-ink);color:var(--vp-c-text-1);background:var(--vp-c-bg)}.mode-tokens li.marker{border-radius:.25rem}.mode-tokens span{font-family:var(--vp-font-family-mono);font-size:.7rem}.mode-tokens small{display:block;font-size:.65rem;color:var(--vp-c-text-2)}.mode-result{border-top:1px solid var(--vp-c-divider);padding-top:.8rem;overflow-wrap:anywhere}.mode-result>b{color:var(--mode-ink)}.mode-result p{font-size:.83rem;line-height:1.9;margin:.4rem 0}.mode-result code{font-size:.75rem;white-space:normal}
</style>
