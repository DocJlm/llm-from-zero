<script setup>
import {computed,ref,useId} from 'vue'
import {rateEvidence,formulaEvidence,fractionNumber} from '../utils/research-evidence.mjs'
import examples from '../data/research-evidence-examples.json'
const props=defineProps({mode:{type:String,default:'rates'}}),uid=useId()
const mode=computed(()=>props.mode==='formula'?'formula':'rates')
const basis=ref('throughput'),dimension=ref('2'),relation=ref('same')
const rate=computed(()=>rateEvidence(examples.input,basis.value))
const comparison=computed(()=>formulaEvidence(Number(dimension.value),relation.value))
const percentage=computed(()=>(100*fractionNumber(rate.value.selected_fraction)).toFixed(2)+'%')
const record=computed(()=>JSON.stringify({result:mode.value==='rates'?rate.value:comparison.value,source:examples.primary_source,location:examples.locations[mode.value],inputs:mode.value==='rates'?examples.input.throughput:{p:Number(dimension.value),relation:relation.value},source_identities:examples.sources},null,2))
function reset(){basis.value='throughput';dimension.value='2';relation.value='same'}
</script>

<template>
  <section class="re-lab" :data-evidence-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="re-kicker">{{mode==='rates'?'01 / 先看分母':'02 / 代回定义'}}</span><span class="re-origin">{{mode==='rates'?'原文数字 · 本书计算':'本书构造 · 定义反例'}}</span></header>
    <h3 :id="uid+'-title'">{{mode==='rates'?'两个吞吐值，为什么会算出两种变化？':'先试一维，再看二维反例'}}</h3>
    <template v-if="mode==='rates'">
      <p>两个报告值保持不变：全量微调32.5、LoRA 43.1 token/s per V100。只切换你要问的量，不重新测量速度。</p>
      <div class="re-source-values"><div><span>原吞吐 v₀</span><strong>32.5</strong></div><span class="re-arrow" aria-hidden="true">→</span><div><span>新吞吐 v₁</span><strong>43.1</strong></div></div>
      <label :for="uid+'-basis'">这次计算哪个量<select :id="uid+'-basis'" v-model="basis"><option value="throughput">吞吐相对增加</option><option value="time">固定工作量用时相对减少</option></select></label>
      <div class="re-result" aria-live="polite"><span>{{basis==='throughput'?'吞吐相对增加':'固定工作量用时相对减少'}}</span><strong>{{percentage}}</strong><span class="re-exact">精确分数 {{rate.selected_fraction}}</span></div>
      <div class="re-calculation"><code>{{rate.formula}}</code><p>{{basis==='throughput'?'多出来的10.6，除以原吞吐32.5。':'先把原时间作为1，新时间是32.5/43.1，再算减少的部分。'}}</p></div>
      <p class="re-condition">{{rate.assumption}}。{{basis==='time'?'加载、准备等其他阶段若也计入，总时间不一定严格遵循这个比例。':'不要把“用时减少”与“吞吐增加”的分母混在一起。'}}</p>
      <p class="re-limit">脚注还限定相同的模型并行权重分片数。24.59%接近正文25%的措辞，不能仅凭接近就推断作者当时的计算意图。</p>
    </template>
    <template v-else>
      <p>把第二组方向从完全相同改为斜交，再改为彼此正交。看看三种情形下，定义值与印刷末式相差多少。向量均为本书构造。</p>
      <div class="re-controls">
        <label :for="uid+'-dimension'">每组方向数 p<select :id="uid+'-dimension'" v-model="dimension"><option value="1">1：一个方向</option><option value="2">2：两个方向</option></select></label>
        <label :for="uid+'-relation'">两组方向的关系<select :id="uid+'-relation'" v-model="relation"><option value="same">完全相同</option><option value="tilted">斜交，对应内积为 0.6</option><option value="orthogonal">彼此正交</option></select></label>
      </div>
      <div class="re-bases"><div v-for="name in ['U','V']" :key="name"><strong>基 {{name}}</strong><code v-for="(vector,i) in comparison.bases[name]" :key="i">({{vector.join(', ')}})</code></div></div>
      <p class="re-steps">奇异值：{{comparison.singular_values.join('、')}}。平方和 S = {{comparison.sum_sigma_squared}}；距离平方 D² = p − S = {{comparison.distance_squared}}。</p>
      <div class="re-comparison" aria-live="polite">
        <div><span>按定义</span><code>S / p</code><strong>{{comparison.from_definition}}</strong></div>
        <div><span>按定义推导</span><code>1 − D² / p</code><strong>{{comparison.derived_expression}}</strong></div>
        <div class="re-printed"><span>该版本印刷末式</span><code>(1 − D²) / p</code><strong>{{comparison.printed_expression}}</strong></div>
      </div>
      <p class="re-condition">定义值减去印刷末式，差为 <b>{{ comparison.difference }}</b>。{{dimension==='1'?'p=1 时两式总是相同，只检查这个特殊维数，发现不了问题。':'p=2 时换一组方向试试。两个值都会变，差值却保持不变。'}}</p>
      <p class="re-limit">这没有证明作者实际分析代码采用了印刷式，也没有证明整篇实证结果无效。原件与本书推导分别保留。</p>
    </template>
    <p class="re-source"><a :href="examples.primary_source" target="_blank" rel="noreferrer">原文入口：LoRA v2</a> · {{mode==='rates'?'第5页脚注5':'第23—24页附录G'}}</p>
    <footer><span>只改变教学算例，不保存研究结果</span><button type="button" @click="reset">复位本例</button></footer>
    <details class="re-record"><summary>查看输入、计算和来源身份</summary><pre tabindex="0">{{record}}</pre></details>
  </section>
</template>

<style scoped>
.re-lab{--re-ink:#225e94;--re-warm:#8b4f21;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--re-ink);background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);min-width:0;border-radius:4px}
.re-lab header,.re-lab footer{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}.re-kicker{font:600 12px/1.6 var(--vp-font-family-mono);letter-spacing:.06em;color:var(--re-ink)}.re-origin,.re-lab footer>span{font-size:12px;color:var(--vp-c-text-2)}.re-lab h3{font-size:23px;line-height:1.5;margin:12px 0 20px}.re-lab p{font-size:14px;line-height:1.9;margin:16px 0}.re-lab label{display:block;font-size:14px;font-weight:600;min-width:0}.re-lab select{display:block;width:100%;min-height:44px;margin-top:8px;padding:10px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit}.re-lab button{min-height:44px;padding:9px 14px;background:var(--vp-c-bg);color:var(--re-ink);border:1px solid var(--vp-c-divider);border-radius:3px;font:600 13px/1.4 var(--vp-font-family-base);cursor:pointer}.re-lab :is(select,button,summary,pre):focus-visible{outline:3px solid var(--re-ink);outline-offset:3px}.re-source-values{display:flex;align-items:center;gap:25px;margin:22px 0 28px}.re-source-values>div{display:flex;flex-direction:column;gap:8px}.re-source-values strong{font:600 30px/1.3 var(--vp-font-family-mono)}.re-source-values span{font-size:12px;color:var(--vp-c-text-2)}.re-source-values .re-arrow{font-size:22px}.re-result{margin:22px 0 0;padding:20px;border-left:3px solid var(--re-ink);background:var(--vp-c-bg);display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}.re-result>span{font-size:13px}.re-result>strong{font:600 32px/1.3 var(--vp-font-family-mono);color:var(--re-ink)}.re-result .re-exact{font-family:var(--vp-font-family-mono)}.re-calculation{padding:14px 20px;border-left:3px solid var(--re-ink);background:var(--vp-c-bg)}.re-calculation code{font-size:15px}.re-calculation p{margin:10px 0 0}.re-condition{border-left:2px solid var(--re-warm);padding-left:14px}.re-limit{color:var(--vp-c-text-2)}.re-controls{display:grid;grid-template-columns:1fr 1fr;gap:16px}.re-bases{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:22px 0}.re-bases>div{display:flex;flex-direction:column;gap:8px;padding:14px;background:var(--vp-c-bg);min-width:0}.re-bases strong{font-size:13px}.re-bases code{font-size:12px;white-space:nowrap;padding:0;background:transparent}.re-comparison{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:22px 0}.re-comparison>div{display:flex;flex-direction:column;gap:12px;padding:16px 12px;background:var(--vp-c-bg);border-top:2px solid var(--re-ink);min-width:0}.re-comparison span{font-size:12px}.re-comparison code{font-size:12px;background:transparent;padding:0;white-space:nowrap}.re-comparison strong{font:600 28px/1.3 var(--vp-font-family-mono);color:var(--re-ink)}.re-comparison .re-printed{border-top-color:var(--re-warm)}.re-printed strong{color:var(--re-warm)}.re-lab .re-source{font-size:12px}.re-lab footer{border-top:1px solid var(--vp-c-divider);padding-top:18px;margin-top:24px}.re-record{margin-top:14px}.re-record summary{font-size:13px;min-height:44px;line-height:1.8;padding:10px 0;cursor:pointer}.re-record pre{max-height:320px;overflow:auto;white-space:pre;background:var(--vp-c-bg);padding:16px;font-size:12px}.re-lab code{color:var(--vp-c-text-1)}
.dark .re-lab{--re-ink:#9cc9ed;--re-warm:#f1bf88}
@media(max-width:620px){.re-lab{padding:18px 14px}.re-lab h3{font-size:21px}.re-origin{width:100%}.re-controls,.re-bases{grid-template-columns:1fr}.re-result{padding:16px;gap:10px}.re-result>span:first-child{flex-basis:100%}.re-calculation{padding:14px 16px}.re-comparison{grid-template-columns:1fr}.re-comparison>div{display:grid;grid-template-columns:1fr auto;align-items:center}.re-comparison code{grid-column:1}.re-comparison strong{grid-column:2;grid-row:1/3}}
</style>
