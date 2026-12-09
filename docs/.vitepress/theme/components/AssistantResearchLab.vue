<script setup>
import {computed,ref,useId,watch} from 'vue'
import data from '../data/assistant-research-examples.json'
import {admission} from '../utils/paragraph-coverage.mjs'
import {selectionView,stateView,policyNames,statusNames,taskNames} from '../utils/assistant-research.mjs'
const props=defineProps({mode:{type:String,default:'selection'}}),uid=useId()
const isState=computed(()=>props.mode==='states')
const question=ref('P01-comparison'),policy=ref('adjacent'),step=ref(6)
const profile=ref('all'),status=ref('accepted'),job=ref(null)
const evidence=computed(()=>selectionView(data,question.value,policy.value,step.value))
const cost=computed(()=>admission(data,question.value,policy.value,step.value))
const ledger=computed(()=>stateView(data,profile.value,status.value,job.value))
const profiles=[...new Set(data.states.map(r=>r.profile))]
const roles={development:'开发',confirmation:'确认'}
const reviewNames={unreviewed:'未审核',unsupported:'无支持',supported:'有支持',unknown:'无法判断',partial:'部分支持'}
const reasonNames={process_failed_before_result:'结果登记前进程失败',model_file_missing:'作者缺权重错误控制',mechanical_only:'机械检查通过'}
const raw=computed(()=>JSON.stringify({record:isState.value?ledger.value.selected:evidence.value,sources:data.sources},null,2))
watch(question,()=>{step.value=6})
watch([profile,status],()=>{job.value=null},{flush:'sync'})
function reset(){question.value='P01-comparison';policy.value='adjacent';step.value=6;profile.value='all';status.value='accepted';job.value=null}
</script>

<template>
  <section class="assistant-research" :data-assistant-mode="isState?'states':'selection'" :aria-labelledby="uid+'-title'">
    <header><span class="ar-kicker">{{isState?'02 / 完整任务账':'01 / 材料装入过程'}}</span><span class="ar-origin">保存证据回放 · 不运行模型</span></header>
    <h3 :id="uid+'-title'">{{isState?'只看成功文件，会漏掉多少任务？':'补上相邻段，关键数字还在吗？'}}</h3>
    <template v-if="!isState">
      <p>同一榜单，最多8段、1200文本字节。这里回放24题的实际选择记录；评估端的指定段落没有提供给检索器或模型。</p>
      <div class="ar-controls">
        <label :for="uid+'-question'">选择问题<select :id="uid+'-question'" v-model="question"><option v-for="q in data.questions" :key="q.question_id" :value="q.question_id">{{q.question_id}} · {{roles[q.policies.atomic.metric.split]}}</option></select></label>
        <label :for="uid+'-policy'">取证方式<select :id="uid+'-policy'" v-model="policy"><option v-for="(name,key) in policyNames" :key="key" :value="key">{{name}}</option></select></label>
      </div>
      <blockquote class="ar-question">{{evidence.question.query}}</blockquote>
      <label class="ar-step" :for="uid+'-step'">查看到第 {{step}} 个命中 <span>0表示尚未装入；6表示查看完榜单</span><input :id="uid+'-step'" v-model.number="step" type="range" min="0" max="6" step="1" /></label>
      <dl class="ar-metrics" aria-live="polite"><div><dt>已保留段数</dt><dd data-value="items">{{evidence.retained.length}} <small>/ 8</small></dd></div><div><dt>正文UTF-8字节</dt><dd data-value="bytes">{{evidence.bytes}} <small>/ 1200</small></dd></div><div><dt>指定证据段覆盖</dt><dd data-value="coverage">{{evidence.required.length?evidence.covered.length+' / '+evidence.required.length:'不适用'}}</dd></div></dl>
      <p class="ar-note">{{evidence.required.length?'指定段全保留：'+(evidence.allRequired?'是':'否')+'。这不是回答正确率。':'这道题的原因未由材料给出；不把空参考集合计作满分。'}} {{evidence.final?'最终完整提示 '+evidence.saved.input_tokens+' token。':'中间状态不是实际模型输入，没有对应token测量。'}}</p>
      <div v-if="cost" class="ar-cost" aria-live="polite">
        <strong>第 {{ step }} 组如果整组放入</strong>
        <div>段数 <b>{{ cost.priorCount }} + {{ cost.fresh }} = {{ cost.count }}</b>，{{ cost.overCount?'超过上限 '+cost.overCount+' 段':'段数够用' }}</div>
        <div>字节 <b>{{ cost.priorBytes }} + {{ cost.bytes }} = {{ cost.size }}</b>，{{ cost.overBytes?'超过上限 '+cost.overBytes+' 字节':'字节够用' }}</div>
        <div v-if="cost.overCount||cost.overBytes">这一组没有放入。上方仍是已保留的数量。</div>
        <div v-else-if="!cost.fresh">这些段都已经在包里，不再次占用额度。</div>
      </div>
      <div v-else class="ar-cost" aria-live="polite">{{ step?'前面已有一组超限，后续不再尝试装入。':'移动滑块，查看第一组要占多少段和字节。' }}</div>
      <div class="ar-columns">
        <article><h4>榜单到这里发生了什么</h4><ol class="ar-decisions"><li v-for="d in evidence.decisions" :key="d.rank" :class="{'ar-cut':d.status==='budget_exceeded'}"><b>第{{d.rank}}位 · {{statusNames[d.status]??d.status}}</b><span>去重后{{d.fresh.length}}段 · {{d.fresh_text_utf8}}字节</span><small v-if="d.limits.length">超过{{d.limits.map(l=>l==='max_items'?'段数':'文本字节').join('、')}}上限</small></li></ol><p v-if="!step" class="ar-empty">还没有考虑任何命中。</p></article>
        <article><h4>评估端指定证据</h4><ul class="ar-required"><li v-for="id in evidence.required" :key="id"><b :class="{'ar-missing':!evidence.retained.includes(id)}">{{evidence.retained.includes(id)?'已在包中':'未在包中'}}</b><p>{{data.paragraphs[id]}}</p></li></ul><p v-if="!evidence.required.length">材料不支持确定原因。最终包是否含限制说明：{{evidence.final?(evidence.saved.metric.limitation_present?'包含':'不包含'):'请查看最终状态'}}。</p></article>
      </div>
      <details v-if="evidence.current" class="ar-detail"><summary>展开当前候选组的原文</summary><article v-for="id in evidence.current.unit" :key="id"><small>{{id}} · {{evidence.current.fresh.includes(id)?'此次新段':'此前已保留'}}</small><p>{{data.paragraphs[id]}}</p></article></details>
      <details class="ar-detail"><summary>展开已保留的全部原文（{{evidence.retained.length}}段）</summary><article v-for="id in evidence.retained" :key="id"><small>{{id}}</small><p>{{data.paragraphs[id]}}</p></article><p v-if="!evidence.retained.length">当前包为空。</p></details>
    </template>
    <template v-else>
      <p>这是作者流程控制的完整计划。错误的“900克”由作者给定；所有候选与评审都不计为模型质量。</p>
      <dl class="ar-metrics" aria-live="polite"><div><dt>完整计划</dt><dd data-value="expected">{{ledger.expected}}</dd></div><div><dt>实际尝试的任务</dt><dd data-value="attempted">{{ledger.attempted}}</dd></div><div><dt>实际进程尝试</dt><dd data-value="launches">{{ledger.launches}}</dd></div></dl>
      <div class="ar-total-states" aria-label="完整计划各类状态"><span v-for="(name,key) in taskNames" :key="key">{{name}} <strong>{{ledger.counts[key]}}</strong></span></div>
      <div class="ar-controls"><label :for="uid+'-profile'">设备计划<select :id="uid+'-profile'" v-model="profile"><option value="all">所有设备计划</option><option v-for="p in profiles" :key="p" :value="p">{{p}}</option></select></label><label :for="uid+'-status'">显示任务状态<select :id="uid+'-status'" v-model="status"><option value="all">全部状态</option><option v-for="(name,key) in taskNames" :key="key" :value="key">{{name}}</option></select></label></div>
      <p class="ar-filter-count" role="status">当前筛选显示 {{ledger.rows.length}} 项，完整分母仍是 {{ledger.expected}}。模型质量：未取得结果。</p>
      <label :for="uid+'-job'">查看具体任务<select :id="uid+'-job'" :value="ledger.selected?.job_id??''" :disabled="!ledger.rows.length" @change="job=$event.target.value"><option v-if="!ledger.rows.length" value="">此筛选没有任务</option><option v-for="r in ledger.rows" :key="r.job_id" :value="r.job_id">{{r.question_id}} · {{r.family}} · {{r.profile}} · rank{{r.rank}} · {{r.role==='warmup'?'预热':'重复'+r.repeat}}</option></select></label>
      <article v-if="ledger.selected" class="ar-selected">
        <h4>{{taskNames[ledger.selected.state]}} · {{ledger.selected.question_id}}</h4>
        <p v-if="!ledger.selected.attempts.length">该位置没有实际尝试，也没有候选。不能用另一道成功样例替它填分。</p>
        <ol class="ar-attempts"><li v-for="a in ledger.selected.attempts" :key="a.number"><strong>尝试{{a.number}}：{{reasonNames[a.decision.reason]??a.decision.reason}}</strong><p>拥有进程墙钟{{a.elapsed_seconds?.toFixed(3)??'缺测'}}秒；退出码{{a.exit_code??'未知'}}；{{a.registered_model_run?'已登记作者run':'未登记run'}}。{{a.decision.retry?'符合重试条件，最多仍为两次。':'不因这个结果另挑一次答案。'}}</p></li></ol>
        <div v-if="ledger.selected.answer" class="ar-answer"><h4>作者候选原文</h4><p>{{ledger.selected.answer.claims[0].text}}</p><blockquote>{{ledger.selected.answer.claims[0].citations[0].quote}}</blockquote></div>
        <dl v-if="ledger.selected.selected_attempt" class="ar-review"><div><dt>初始笔记快照</dt><dd>{{ledger.selected.saved?(reviewNames[ledger.selected.initial_saved_review_state]??ledger.selected.initial_saved_review_state):'未请求保存'}}</dd></div><div><dt>当前候选的语义评审</dt><dd>{{reviewNames[ledger.selected.semantic_review]??ledger.selected.semantic_review}}</dd></div></dl>
        <p v-if="ledger.selected.assessment">整题判断：{{ledger.selected.assessment.answer_verdict==='incorrect'?'错误':ledger.selected.assessment.answer_verdict}}。{{ledger.selected.assessment.reason}}</p>
      </article>
      <p v-else class="ar-empty">当前类别是0项。没有用其他类别替代。</p>
    </template>
    <footer><span>{{isState?'作者控制不能代替模型结果':'六组作者材料 · 实际选择记录'}}</span><button type="button" @click="reset">复位本例</button></footer>
    <details class="ar-detail"><summary>查看当前原记录与来源身份</summary><pre tabindex="0">{{raw}}</pre></details>
  </section>
</template>

<style scoped>
.ar-cost{margin:12px 0 18px;padding:14px;border-left:3px solid var(--ar-accent);line-height:1.8;background:var(--vp-c-bg);color:var(--vp-c-text-1);font-size:14px;font-variant-numeric:tabular-nums}
.ar-cost b{color:var(--ar-accent)}
.assistant-research{--ar-accent:#17645b;--ar-warn:#984315;min-width:0;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:4px solid var(--ar-accent);border-radius:4px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
.assistant-research header,.assistant-research footer{display:flex;gap:12px;justify-content:space-between;align-items:center;flex-wrap:wrap}.ar-kicker{font:600 12px/1.8 var(--vp-font-family-mono);color:var(--ar-accent)}.ar-origin,footer>span,.ar-note{font-size:12px;color:var(--vp-c-text-2)}.assistant-research h3{font-size:23px;line-height:1.55;margin:14px 0 20px}.assistant-research h4{font-size:15px;line-height:1.7;margin:18px 0 12px}.assistant-research p{font-size:14px;line-height:1.9;overflow-wrap:anywhere}.ar-controls,.ar-columns,.ar-review{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}.ar-controls{margin:22px 0}.assistant-research label{display:block;min-width:0;font-size:13px;font-weight:600}.assistant-research select{display:block;width:100%;min-height:44px;margin-top:8px;padding:10px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);color:inherit;border-radius:3px;font:inherit}.assistant-research button{min-height:44px;padding:10px 14px;border:1px solid var(--ar-accent);background:var(--vp-c-bg);color:var(--ar-accent);border-radius:3px;font:600 13px var(--vp-font-family-base);cursor:pointer}.assistant-research :is(button,select,input,summary,pre):focus-visible{outline:3px solid var(--ar-accent);outline-offset:3px}.assistant-research select:disabled{opacity:.65}
.ar-question{padding:16px;margin:22px 0;border-left:3px solid var(--ar-accent);background:var(--vp-c-bg);font-size:15px;line-height:1.9;color:var(--vp-c-text-1)}.ar-step span{display:block;font-size:12px;font-weight:400;color:var(--vp-c-text-2);margin-top:5px}.ar-step input{display:block;width:100%;min-height:44px;accent-color:var(--ar-accent)}.ar-metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:22px 0}.ar-metrics>div,.ar-columns>article,.ar-review>div{min-width:0}.ar-metrics dt,.ar-review dt{font-size:12px;color:var(--vp-c-text-2)}.ar-metrics dd{font:600 27px/1.8 var(--vp-font-family-mono);margin:5px 0;color:var(--ar-accent)}.ar-metrics small{font-size:12px;color:var(--vp-c-text-2)}.ar-review dd{margin:8px 0;font-size:18px;font-weight:600;color:var(--ar-warn)}
.assistant-research .ar-decisions,.assistant-research .ar-required,.assistant-research .ar-attempts{list-style:none;margin:0;padding:0}.ar-decisions li{margin:0;padding:12px 0;border-bottom:1px solid var(--vp-c-divider)}.ar-decisions b,.ar-decisions span,.ar-decisions small{display:block;font-size:12px;line-height:1.8}.ar-decisions span,.ar-decisions small{color:var(--vp-c-text-2)}.ar-decisions .ar-cut{border-left:3px solid var(--ar-warn);padding-left:10px;color:var(--ar-warn)}.ar-required li{margin:0 0 14px;padding:12px;background:var(--vp-c-bg);border-left:2px solid var(--ar-accent)}.ar-required b{font-size:12px;color:var(--ar-accent)}.ar-required b.ar-missing{color:var(--ar-warn)}.ar-required p{margin:6px 0 0;font-size:13px}.ar-detail{margin-top:18px;border-top:1px solid var(--vp-c-divider);padding-top:12px}.ar-detail summary{font-size:13px;line-height:1.8;cursor:pointer;min-height:32px}.ar-detail article{padding:10px 0;border-bottom:1px solid var(--vp-c-divider)}.ar-detail small{font:11px/1.8 var(--vp-font-family-mono);color:var(--vp-c-text-2);overflow-wrap:anywhere}.ar-detail p{margin:6px 0}.ar-detail pre{max-height:300px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;background:var(--vp-c-bg);padding:12px;font:11px/1.8 var(--vp-font-family-mono)}.ar-total-states{display:flex;gap:10px;flex-wrap:wrap;border-block:1px solid var(--vp-c-divider);padding:14px 0}.ar-total-states span{font-size:13px;margin-right:12px}.ar-total-states strong{color:var(--ar-accent);font-family:var(--vp-font-family-mono);margin-left:6px}.ar-filter-count{border-left:3px solid var(--ar-accent);padding-left:12px}.ar-attempts li{border-bottom:1px solid var(--vp-c-divider);padding:12px 0}.ar-attempts strong{font-size:13px}.ar-attempts p{font-size:12px;margin-bottom:0}.ar-answer{padding:14px;background:var(--vp-c-bg);margin:18px 0}.ar-answer>p{color:var(--ar-warn);font-weight:600}.ar-answer blockquote{font-size:13px;line-height:1.8}.ar-empty{padding:20px 0;color:var(--vp-c-text-2)}.assistant-research footer{margin-top:22px;padding-top:16px;border-top:1px solid var(--vp-c-divider)}
:global(.dark .assistant-research){--ar-accent:#80c8bb;--ar-warn:#efb68d}
@media(max-width:640px){.assistant-research{padding:18px 14px}.assistant-research h3{font-size:20px}.ar-controls,.ar-columns,.ar-review{grid-template-columns:1fr}.ar-metrics{gap:10px;grid-template-columns:1fr}.ar-metrics>div{display:flex;align-items:baseline;justify-content:space-between;border-bottom:1px solid var(--vp-c-divider)}.ar-metrics dd{font-size:24px}.ar-origin{font-size:11px}}
</style>
