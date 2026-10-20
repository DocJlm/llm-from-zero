<script setup>
import {computed,ref,useId,watch} from 'vue'
import data from '../data/research-reporting-examples.json'
import {claimView,coverageView,splitNames,metricNames,numericNames} from '../utils/research-reporting.mjs'
const props=defineProps({mode:{type:String,default:'claims'}}),uid=useId()
const denominators=computed(()=>props.mode==='denominators')
const selected=ref('C02'),revealed=ref(false),split=ref('all'),metric=ref('complete')
const claim=computed(()=>claimView(data,selected.value))
const coverage=computed(()=>coverageView(data,split.value,metric.value))
const signed=value=>(Math.abs(value)<1e-10?'0.00':(value>0?'+':'')+value.toFixed(2))
const valueText=value=>value===null?'null（没有数值）':typeof value==='boolean'?(value?'true':'false'):String(value)
const raw=computed(()=>JSON.stringify({view:denominators.value?coverage.value:claim.value,sources:data.sources},null,2))
watch(selected,()=>{revealed.value=false})
function reset(){selected.value='C02';revealed.value=false;split.value='all';metric.value='complete'}
</script>

<template>
  <section class="research-reporting" :data-reporting-mode="denominators?'denominators':'claims'" :aria-labelledby="uid+'-title'">
    <header><span class="rr-kicker">{{denominators?'02 / 同一批记录，三个分母':'01 / 逐句找到依据'}}</span><span class="rr-origin">原记录核对 · 不运行模型</span></header>
    <h3 :id="uid+'-title'">{{denominators?'“提高了多少”，究竟在数什么？':'数字相符，这句话就成立了吗？'}}</h3>
    <template v-if="!denominators">
      <p>下面13句话是作者编写的辨错题，包含故意夸大的结论。页面只比较明示数值，不理解中文推论；作者讲评另行展开。</p>
      <label :for="uid+'-claim'">选择待核句<select :id="uid+'-claim'" v-model="selected"><option v-for="r in data.claims" :key="r.id" :value="r.id">{{r.id}} · {{r.text.slice(0,25)}}…</option></select></label>
      <blockquote class="rr-claim" data-value="claim-text">{{claim.text}}</blockquote>
      <div class="rr-status" aria-live="polite"><strong data-value="numeric-status">{{numericNames[claim.numeric_status]}}</strong><span>中文结论：程序未评判</span></div>
      <ul class="rr-probes" aria-label="声明数值与固定记录比较"><li v-for="(check,i) in claim.checks" :key="check.fact">
        <span class="rr-probe-index">{{i+1}} / {{check.matched?'相符':'不符'}}</span>
        <dl><div><dt>句子声明的值</dt><dd>{{valueText(check.expected)}}</dd></div><div><dt>原记录或固定算式</dt><dd>{{valueText(check.actual)}}</dd></div></dl>
        <p class="rr-unit">单位：{{check.factDetail.unit}} · 算式：{{check.factDetail.operation}}</p>
        <details class="rr-detail"><summary>查看这一数值的来源位置</summary><div v-for="(r,j) in check.factDetail.references" :key="j" class="rr-reference"><code>{{r.source}} {{r.pointer}}</code><p>采用值：{{valueText(r.value)}}</p></div></details>
      </li></ul>
      <p v-if="!claim.checks.length" class="rr-empty">这句没有数值探针。文件摘要不替你读取或判断授权条款。</p>
      <div class="rr-actions"><button type="button" :aria-expanded="revealed" :aria-controls="uid+'-review'" @click="revealed=!revealed">{{revealed?'收起作者讲评':'展开作者讲评'}}</button><button type="button" @click="selected=selected==='C06'?'C12':'C06'">{{selected==='C06'?'换到C12：添加普遍结论':'换到C06：查看有限结论'}}</button></div>
      <article v-if="revealed" :id="uid+'-review'" class="rr-review"><h4>{{claim.author_review.label}}</h4><p>{{claim.author_review.reason}}</p><p><strong>可改写为：</strong>{{claim.author_review.rewrite}}</p><small>{{claim.author_review.origin}}</small></article>
      <p class="rr-note">10句数值相符、2句不符、1句未检查，并不等于10句结论正确。切换句子时会收起讲评，方便先自行判断。</p>
    </template>
    <template v-else>
      <p>从保存的48条政策记录重新取指定段与保留段的交集。改变分区或分母，不会改变原材料，也不会产生模型回答正确率。</p>
      <div class="rr-controls"><label :for="uid+'-split'">材料分区<select :id="uid+'-split'" v-model="split"><option v-for="(name,key) in splitNames" :key="key" :value="key">{{name}}</option></select></label><label :for="uid+'-metric'">统计口径<select :id="uid+'-metric'" v-model="metric"><option v-for="(name,key) in metricNames" :key="key" :value="key">{{name}}</option></select></label></div>
      <p class="rr-denominator" role="status">{{coverage.rows.length}}题中，{{coverage.answerable.length}}题可回答；{{coverage.unknown.length}}题原因未记录，另报限制说明，不用空集合算满分。</p>
      <dl class="rr-metrics" aria-live="polite"><div><dt>单段保留</dt><dd data-value="atomic">{{(100*coverage.totals.atomic.value).toFixed(2)}}<small>%</small></dd><span>{{coverage.totals.atomic.label}}</span></div><div><dt>相邻扩展</dt><dd data-value="adjacent">{{(100*coverage.totals.adjacent.value).toFixed(2)}}<small>%</small></dd><span>{{coverage.totals.adjacent.label}}</span></div><div><dt>绝对变化</dt><dd data-value="delta">{{signed(coverage.deltaPP)}}</dd><span>个百分点</span></div></dl>
      <p class="rr-note">相对原比例变化：{{coverage.relativePercent===null?'未定义':signed(coverage.relativePercent)+'%'}}。显示值四舍五入到两位，计算使用原计数。模型回答质量：未取得结果。</p>
      <details class="rr-detail"><summary>逐题查看：总数抵消了哪些变化？（{{coverage.answerable.length}}题）</summary><ul class="rr-pairs"><li v-for="r in coverage.answerable" :key="r.id"><strong>{{r.id}}</strong><span>单段 {{r.atomic.covered}}/{{r.atomic.required}} → 相邻 {{r.adjacent.covered}}/{{r.adjacent.required}}</span><b :class="{'rr-changed':r.atomic.covered!==r.adjacent.covered}">{{r.atomic.covered===r.adjacent.covered?'段数不变':r.adjacent.covered>r.atomic.covered?'增加指定段':'减少指定段'}}</b></li></ul></details>
      <p class="rr-note">“齐全题”按题计数；“合并段落”给指定段更多的题更大权重；“逐题平均”让每题同权。合并行是描述性汇总，不能当新的未见确认集。</p>
    </template>
    <footer><span>有限计数与作者解释分别呈现</span><button type="button" @click="reset">复位本例</button></footer>
    <details class="rr-detail"><summary>查看当前计算记录与来源身份</summary><pre tabindex="0">{{raw}}</pre></details>
  </section>
</template>

<style scoped>
.research-reporting{--rr-accent:#24615c;--rr-warn:#8e441c;min-width:0;margin:32px 0;padding:26px;background:var(--vp-c-bg-soft);border:1px solid var(--vp-c-divider);border-top:4px solid var(--rr-accent);border-radius:4px;color:var(--vp-c-text-1)}
.research-reporting header,.research-reporting footer{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}.rr-kicker{font:600 12px/1.8 var(--vp-font-family-mono);color:var(--rr-accent)}.rr-origin,.rr-note,.research-reporting footer>span{font-size:12px;color:var(--vp-c-text-2)}.research-reporting h3{font-size:23px;line-height:1.55;margin:14px 0 20px}.research-reporting h4{font-size:16px;margin:0 0 10px}.research-reporting p{font-size:14px;line-height:1.9;overflow-wrap:anywhere}.research-reporting label{display:block;font-size:13px;font-weight:600;min-width:0}.research-reporting select{display:block;width:100%;min-height:44px;margin:8px 0 0;padding:10px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit}.research-reporting button{min-height:44px;padding:10px 14px;border:1px solid var(--rr-accent);border-radius:3px;background:var(--vp-c-bg);color:var(--rr-accent);font:600 13px var(--vp-font-family-base);cursor:pointer}.research-reporting :is(button,select,summary,pre):focus-visible{outline:3px solid var(--rr-accent);outline-offset:3px}.rr-claim{margin:22px 0;padding:18px;border-left:3px solid var(--rr-accent);background:var(--vp-c-bg);font-size:16px;line-height:1.9;color:var(--vp-c-text-1)}.rr-status{display:flex;flex-wrap:wrap;gap:8px 18px;margin:18px 0;font-size:13px}.rr-status strong{color:var(--rr-accent)}.rr-status span{color:var(--vp-c-text-2)}.research-reporting .rr-probes{margin:0;padding:0;list-style:none}.rr-probes li{padding:16px 0;border-top:1px solid var(--vp-c-divider)}.rr-probe-index{font:600 12px/1.7 var(--vp-font-family-mono);color:var(--rr-accent)}.rr-probes dl,.rr-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}.rr-probes dl{margin:12px 0}.rr-probes dl>div{min-width:0}.rr-probes dt{font-size:12px;color:var(--vp-c-text-2)}.rr-probes dd{margin:5px 0;font:500 14px/1.8 var(--vp-font-family-mono);overflow-wrap:anywhere}.research-reporting .rr-unit{font-size:11px;color:var(--vp-c-text-2);margin:8px 0}.rr-detail{border-top:1px solid var(--vp-c-divider);margin-top:16px;padding-top:10px}.rr-detail summary{font-size:13px;line-height:1.8;min-height:44px;display:list-item;padding:10px 0;cursor:pointer;overflow-wrap:anywhere}.rr-reference{padding:8px 0}.rr-reference code{font-size:11px;white-space:normal;overflow-wrap:anywhere}.rr-reference p{font-size:12px;margin:4px 0}.rr-detail pre{max-height:300px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;padding:12px;background:var(--vp-c-bg);font:11px/1.8 var(--vp-font-family-mono)}.rr-actions{display:flex;flex-wrap:wrap;gap:12px;margin:20px 0}.rr-review{border-left:3px solid var(--rr-warn);padding:18px;background:var(--vp-c-bg);margin-top:20px}.rr-review h4{color:var(--rr-warn)}.rr-review small{font-size:12px;color:var(--vp-c-text-2)}.rr-review p:last-of-type{margin-bottom:12px}.rr-empty{padding:16px 0;color:var(--vp-c-text-2)}.rr-controls{margin:22px 0}.rr-denominator{border-left:3px solid var(--rr-accent);padding-left:12px}.rr-metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:24px 0}.rr-metrics>div{min-width:0}.rr-metrics dt,.rr-metrics span{font-size:12px;color:var(--vp-c-text-2)}.rr-metrics dd{margin:8px 0;font:600 27px/1.8 var(--vp-font-family-mono);color:var(--rr-accent)}.rr-metrics small{font-size:13px;margin-left:4px}.research-reporting .rr-pairs{list-style:none;margin:0;padding:0}.rr-pairs li{padding:12px 0;border-top:1px solid var(--vp-c-divider);display:grid;grid-template-columns:1fr;gap:5px;font-size:12px}.rr-pairs b{font-weight:500;color:var(--vp-c-text-2)}.rr-pairs .rr-changed{color:var(--rr-warn)}.research-reporting footer{margin-top:22px;padding-top:18px;border-top:1px solid var(--vp-c-divider)}
:global(.dark .research-reporting){--rr-accent:#8bcfc0;--rr-warn:#efb68d}
@media(max-width:640px){.research-reporting{padding:18px 14px}.research-reporting h3{font-size:20px}.rr-probes dl,.rr-controls,.rr-metrics{grid-template-columns:1fr}.rr-metrics>div{display:grid;grid-template-columns:1fr auto;align-items:baseline;gap:4px 12px;border-bottom:1px solid var(--vp-c-divider);padding-bottom:10px}.rr-metrics dd{font-size:25px;margin:3px 0}.rr-metrics span{grid-column:1/-1}.rr-claim{padding:14px;font-size:15px}.rr-origin{font-size:11px}}
</style>
