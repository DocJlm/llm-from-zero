<script setup>
import {computed,ref,useId} from 'vue'
import {researchExample,asNumber} from '../utils/research-question.mjs'
import examples from '../data/research-question-examples.json'
const props=defineProps({mode:{type:String,default:'weights'}}),uid=useId()
const mode=computed(()=>props.mode==='states'?'states':'weights'),weighting=ref('question'),q6=ref('timeout')
const result=computed(()=>researchExample(examples.input,{weighting:mode.value==='weights'?weighting.value:'question',q6:mode.value==='states'?q6.value:'timeout'}))
const titles={weights:'换一个平均对象，每题分到的权重就变了',states:'同一个空答案，已超时和尚未运行怎样分开'}
const outcome=cell=>cell.state==='not_run'?'未运行':cell.state==='timeout'?'超时':cell.success?'成功':'未成功'
const points=x=>x===null?'未定义':(100*asNumber(x)).toFixed(1)+' 个百分点'
const percent=x=>x===null?'未定义':(100*asNumber(x)).toFixed(1)+'%'
const records=computed(()=>JSON.stringify({kind:'author-defined finite teaching example',mode:mode.value,result:result.value,sources:examples.sources},null,2))
function reset(){weighting.value='question';q6.value='timeout'}
</script>

<template>
  <section class="rq-lab" :data-research-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="rq-kicker">{{mode==='weights'?'01 / 平均对象':'02 / 结果状态'}}</span><span class="rq-origin">作者算例 · 不运行模型</span></header>
    <h3 :id="uid+'-title'">{{titles[mode]}}</h3>
    <template v-if="mode==='weights'">
      <p>八题结果保持不动。P1、P2各有两题，P3有四题。只切换平均对象，观察每题权重和最后的差值。</p>
      <label :for="uid+'-weight'">平均对象<select :id="uid+'-weight'" v-model="weighting"><option value="question">八道题各占同样权重</option><option value="parent">三份父材料各占同样权重</option></select></label>
      <div class="rq-parent-weights" aria-label="每份父材料分到的总权重">
        <div v-for="p in result.parents" :key="p.id"><div class="rq-parent-label"><strong>{{p.id}} · {{p.questions}}题</strong><span>总权重 {{p.total_weight}}</span></div><div class="rq-track" aria-hidden="true"><span :style="{width:(asNumber(p.total_weight)*100).toFixed(3)+'%'}"></span></div></div>
      </div>
      <div class="rq-table" tabindex="0" role="region" aria-label="八题结果、权重与加权差，窄屏可横向滚动">
        <table><caption>同一份作者题表；任务失败的计数规则保持不变</caption><thead><tr><th scope="col">题 / 材料</th><th scope="col">A</th><th scope="col">B</th><th scope="col">B − A</th><th scope="col">题权重</th><th scope="col">加权差</th></tr></thead><tbody><tr v-for="r in result.rows" :key="r.question_id" :class="{'rq-p3':r.parent_id==='P3'}"><th scope="row">{{r.question_id}} / {{r.parent_id}}</th><td>{{outcome(r.A)}}</td><td>{{outcome(r.B)}}</td><td>{{r.difference}}</td><td class="rq-number">{{r.weight}}</td><td class="rq-number">{{r.contribution}}</td></tr></tbody></table>
      </div>
      <div class="rq-result" aria-live="polite"><span>{{weighting==='question'?'按题目等权的差':'按父材料等权的差'}}</span><strong>{{result.difference}}</strong><span>{{points(result.difference)}}</span></div>
      <p class="rq-explanation">{{weighting==='question'?'P3有四题，因此合计占一半权重。':'每份材料合计占三分之一；P3的每题权重随之降为1/12。'}} 改变的是要平均的对象，不是模型表现；材料等权也不自动消除同源题的相关性。</p>
    </template>
    <template v-else>
      <p>A仍成功3/8。B的另外七题已有六个成功、一个未成功；只改变Q6的作者设定，其他位置不变。</p>
      <label :for="uid+'-state'">Q6的B处于什么状态<select :id="uid+'-state'" v-model="q6"><option value="timeout">已经超时，没有答案</option><option value="not_run">尚未运行，没有结果</option><option value="success">假设完成，并且成功</option><option value="failure">假设完成，但未成功</option></select></label>
      <ol class="rq-cells" aria-label="B的八个计划位置"><li v-for="r in result.rows" :key="r.question_id" :class="{'rq-selected':r.question_id==='Q6','rq-pending':r.B.state==='not_run'}"><span>{{r.question_id}}</span><strong>{{outcome(r.B)}}</strong></li></ol>
      <p class="rq-explanation" v-if="q6==='timeout'">Q6没有答案质量判断，原始success仍是null；本例预先定义的端到端失败政策使它在任务指标中贡献0。</p>
      <p class="rq-explanation" v-else-if="q6==='not_run'">Q6仍可能成功或失败，不能当成已经观察到的0。下面给出未决结果的范围，不是置信区间。</p>
      <p class="rq-explanation" v-else>这是作者设定的一种可能结局，用来检查它是否落在原先的未决范围内；没有新增真实模型结果。</p>
      <dl class="rq-metrics"><div><dt>B完成 / 全部计划</dt><dd>{{result.conditions.B.complete}} / 8 <small>（{{percent(result.conditions.B.completion_fraction)}}）</small></dd></div><div><dt>B成功 / 已完成</dt><dd>{{result.conditions.B.success}} / {{result.conditions.B.complete}} <small>（{{percent(result.conditions.B.success_given_complete)}}）</small></dd></div><div><dt>B成功 / 全部计划</dt><dd v-if="result.conditions.B.task_success!==null">{{result.conditions.B.success}} / 8 <small>（{{percent(result.conditions.B.task_success)}}）</small></dd><dd v-else>{{result.conditions.B.task_success_bounds.join(' 至 ')}} <small>未决范围</small></dd></div></dl>
      <div class="rq-result" aria-live="polite"><span>按题目等权，B − A</span><template v-if="result.difference!==null"><strong>{{result.difference}}</strong><span>{{points(result.difference)}}</span></template><template v-else><strong class="rq-range">{{result.bounds.join(' 至 ')}}</strong><span>最终点估计未定义</span></template></div>
      <p>完成比例与完成后的成功比例分别保留。不能删去没有答案的位置，再用条件比例冒充全部计划问题上的结果。</p>
    </template>
    <footer><span>仅改变本页算例，不保存研究结果</span><button type="button" @click="reset">复位本例</button></footer>
    <details class="rq-record"><summary>查看算例输入、结果与来源身份</summary><pre tabindex="0">{{records}}</pre></details>
  </section>
</template>

<style scoped>
.rq-lab{--rq-ink:#225e94;--rq-warm:#8b4f21;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--rq-ink);background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);min-width:0;border-radius:4px}
.rq-lab header,.rq-lab footer{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}.rq-kicker{font:600 12px/1.6 var(--vp-font-family-mono);letter-spacing:.06em;color:var(--rq-ink)}.rq-origin,.rq-lab footer>span{font-size:12px;color:var(--vp-c-text-2)}.rq-lab h3{font-size:23px;line-height:1.5;margin:12px 0 20px}.rq-lab p{font-size:14px;line-height:1.9;margin:16px 0}.rq-lab label{display:block;font-size:14px;font-weight:600}.rq-lab select{display:block;width:100%;min-height:44px;margin-top:8px;padding:10px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit}.rq-lab button{min-height:44px;padding:9px 14px;background:var(--vp-c-bg);color:var(--rq-ink);border:1px solid var(--vp-c-divider);border-radius:3px;font:600 13px/1.4 var(--vp-font-family-base);cursor:pointer}.rq-lab :is(select,button,summary,pre,.rq-table):focus-visible{outline:3px solid var(--rq-ink);outline-offset:3px}.rq-parent-weights{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin:24px 0}.rq-parent-label{display:flex;flex-direction:column;gap:4px;font-size:12px}.rq-track{height:9px;background:var(--vp-c-divider);margin-top:9px}.rq-track span{display:block;height:100%;background:var(--rq-ink)}.rq-table{overflow-x:auto;max-width:100%;margin:22px 0}.rq-table table{display:table;width:100%;min-width:460px;margin:0;border-collapse:collapse;font-size:calc(var(--ev-table-unit) * 13);white-space:nowrap}.rq-table caption{font-size:calc(var(--ev-table-unit) * 12);color:var(--vp-c-text-2);text-align:left;padding-bottom:10px;white-space:normal}.rq-table :is(td,th){padding:8px 10px;text-align:center;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);color:var(--vp-c-text-1)}.rq-table th{font-weight:600}.rq-table tr.rq-p3 th{border-left:3px solid var(--rq-ink)}.rq-number{font-family:var(--vp-font-family-mono)}.rq-result{border-left:3px solid var(--rq-ink);padding:20px 22px;background:var(--vp-c-bg);display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}.rq-result>span{font-size:13px}.rq-result>strong{font:600 32px/1.3 var(--vp-font-family-mono);color:var(--rq-ink)}.rq-result .rq-range{font-size:26px}.rq-explanation{border-left:2px solid var(--rq-warm);padding-left:14px}.rq-cells{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;list-style:none;padding:0;margin:24px 0}.rq-cells li{margin:0;padding:12px 8px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);text-align:center;display:flex;flex-direction:column;gap:7px}.rq-cells span{font:12px/1.4 var(--vp-font-family-mono);color:var(--vp-c-text-2)}.rq-cells strong{font-size:13px}.rq-cells .rq-selected{border:2px solid var(--rq-ink);padding:11px 7px}.rq-cells .rq-pending{border-style:dashed}.rq-metrics{margin:20px 0}.rq-metrics>div{display:grid;grid-template-columns:1fr 1fr;gap:12px;padding:12px 0;border-bottom:1px solid var(--vp-c-divider)}.rq-metrics dt{font-size:13px}.rq-metrics dd{margin:0;font:600 17px/1.5 var(--vp-font-family-mono)}.rq-metrics small{font:12px/1.5 var(--vp-font-family-base);color:var(--vp-c-text-2);display:block}.rq-lab footer{border-top:1px solid var(--vp-c-divider);padding-top:18px;margin-top:24px}.rq-record{margin-top:14px}.rq-record summary{font-size:13px;min-height:44px;line-height:1.8;padding:10px 0;cursor:pointer}.rq-record pre{max-height:320px;overflow:auto;white-space:pre;background:var(--vp-c-bg);padding:16px;font-size:12px}
.dark .rq-lab{--rq-ink:#9cc9ed;--rq-warm:#f1bf88}
@media(max-width:620px){.rq-lab{padding:18px 14px}.rq-lab h3{font-size:21px}.rq-origin{width:100%}.rq-parent-weights{gap:10px}.rq-result{padding:16px;gap:10px}.rq-result>span:first-child{flex-basis:100%}.rq-metrics>div{grid-template-columns:1fr}.rq-cells{gap:6px}.rq-cells li{padding:12px 4px}.rq-cells .rq-selected{padding:11px 3px}}
</style>
